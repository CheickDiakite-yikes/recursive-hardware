"""Offline proof, per-transaction and scientific audit from public files only."""
import zipfile,json,struct,sys,collections
from .study import Path,load,inputs,sha,require,modes,rng
from .execute import digest,check,ram_image,config
from .sweep import fits,ALL,source
from .chisel import realize
from .count import audit as verify_counter
from .metrics import extract,ideal_cost,mean
from .frontier import training_costs,predict
from .data import oracle
ROOT=Path('drift/evidence')
LOCK='c1c9b118b179a51d8fb23083315d91d63cc1990cddab4db5b91e2fa2afb32e86'

class Bundle:
    def __init__(self,p):
        self.z=zipfile.ZipFile(p)
        self.extra=None
        if Path(p).name=='trials.zip' and Path(p).with_name('bank-ops.zip').exists():
            self.extra=zipfile.ZipFile(Path(p).with_name('bank-ops.zip'))
            require(len(self.extra.namelist())==len(self.extra.NameToInfo)
                    and not self.z.NameToInfo.keys() & self.extra.NameToInfo.keys(),'bad second volume')
        require(len(self.z.namelist())==len(self.z.NameToInfo),'duplicate name')
    def raw(self,n):
        if self.extra and n in self.extra.NameToInfo:return self.extra.read(n)
        require(n in self.z.NameToInfo,'missing '+n)
        return self.z.read(n)
    def get(self,n):return json.loads(self.raw(n))
    def events(self,n):return [json.loads(x) for x in self.raw(n).splitlines()]
    def close(self):
        self.z.close()
        if self.extra:self.extra.close()

def frozen():
    p='drift/protocol/confirm-lock.json'
    require(sha(p)==LOCK,'wrong lock')
    doc=load(p)
    for f,h in doc['additional'].items():require(sha(f)==h,'protocol '+f)
    require(inputs()==doc['study']['inputs'],'study code')
    return doc['study']

def hardware(h,cfg):
    require(h.get('choices.json')==cfg['hardware'] and set(ALL)==set(cfg['cores']),'inventory')
    dev=load('drift/evidence/dev.json')['records']
    for x in dev:
        require(h.get('dev01/'+x['key']+'/try0/outcome.json')==x,'calibration evidence')
    require(training_costs(dev,ALL)==cfg['training'] and len(dev)==72,'training')
    routes=[]
    for k,choice in cfg['hardware'].items():
        if choice['mapping'].startswith('rewrite/'):
            base=choice['mapping']+'/'
            spec=h.get(base+'done.json')
            tag=base.split('/')[1]
            text=realize(tag)
            cert=h.get(base+'proof.json')
            require(cert['bdd']==verify_counter(text) and cert['design']==digest(text.encode()),'counter proof')
            proof=base+cert['path']+'/'
        else:
            d=choice['mapping']+'/'+k+'/'
            spec=h.get(d+'done.json')
            base=d+spec['attempt']+'/'
            text=source(k)
            proof=None
            for area in ('cores','qualified'):
                q=area+'/'+k+'/'
                if q+'done.json' in h.z.NameToInfo:
                    data=h.get(q+'done.json')
                    if data['fits']:proof=q+data['attempt']+'/'
            require(proof is not None and h.raw(proof+'extension.v')==text.encode(),'wrong simulator RTL')
        require(h.raw(base+'extension.v')==text.encode(),'routing mismatch')
        require(b'DONE (PASS, rc=0)' in h.raw(proof+'bmc.out'),'proof unresolved')
        require(fits(spec['routes']) and [r['seed'] for r in spec['routes']]==[7,19,41],'cap')
        for r in spec['routes']:
            raw=h.get(base+f"route{r['seed']}.json")
            f,=raw['fmax'].values()
            require(r['mhz']==f['achieved'] and all(v==raw['utilization'][n]['used']
                     for n,v in r.items() if n not in ['seed','mhz']),'physical report')
            routes.append(dict(kind=k,**r))
        require(choice['mhz']==min(r['mhz'] for r in spec['routes']) and
                choice['cells']==max(r['TRELLIS_COMB'] for r in spec['routes']),'resource drift')
    return routes

def scalar(rows):
    # Use indexed votes, no rotate primitives or compiler expression.
    loss=[0]*8
    for x,y in rows:
        bits=[(x>>j)&1 for j in range(32)]
        for i in range(8):
            s=2*i+1
            prediction=sum((bits[(j-s)%32]+bits[j]+bits[(j+s)%32]>=2)<<j for j in range(32))
            loss[i]+=(prediction^y).bit_count()
    return loss

def quality(obs,held):
    g=oracle(obs)
    short=scalar(obs[:8]);full=scalar(obs);test=scalar(held)
    require(short==g['short'] and full==g['scores'],'independent oracle')
    i,j=sorted(range(8),key=short.__getitem__)[:2]
    z=min([i,j],key=lambda k:(full[k],k))
    require(z==g['choice'],'finalist')
    best=full.index(min(full))
    raw=sum((x^y).bit_count() for x,y in held)
    return dict(first=i,second=j,choice=z,opt=best,regret=full[z]-full[best],
                train=full[z],raw=raw,race_loss=test[z],short_loss=test[i],full_loss=test[best],
                bypass_loss=test[z] if full[z]<g['raw'] else raw,
                switched=i!=z,miss=full[z]>full[best],worse=test[z]>raw)

def quick_check(out,ops,obs,g,rec):
    lines=out.splitlines()
    i=g['race'][0]
    require(len(lines)==11 and [tuple(map(int,l.split()[1:3])) for l in lines[:-1]]==
            g['trace'][:9]+[(7,(i<<24)+g['short'][i])],'quick log')
    c,a,b,ret,n,m,rd,wr,f,w=map(int,lines[-1].split()[1:])
    require(n==m==64 and c==b-a==int(lines[-2].split()[3])==rec['cycles'] and w==0 and
            rec['choice']==i and rec['ops']==digest(ops) and len(ops)==28*64,'quick counters')
    t=0
    for j,(start,end,pc,op,x,y,z) in enumerate(struct.iter_unpack('<7I',ops)):
        require(t<start<end<c and (x,y)==obs[j%8] and op>>25==j//8 and
                op&0x707f==43 and z==scalar([(x,y)])[j//8],'quick operation')
        t=end

def analyze(loc=ROOT):
    lock=frozen()
    cfg=lock['cfg']
    h=Bundle(loc/'hardware.zip')
    routes=hardware(h,cfg)
    a=Bundle(loc/'trials.zip')
    require(a.get('run.json')==lock,'trial manifest')
    progress=a.events('progress.jsonl')
    require(len(progress)==len(lock['tasks'])==420 and [p['batch'] for p in progress]==
            [f's{s}-{i:02}' for s in cfg['seeds'] for i in range(12)]+[f'uci{i:02}' for i in range(36)],'missing batch')
    images={w:h.raw(f'fw/u{w}/try0/guest.bin') for w in [4,8]}
    images[0]=h.raw('fast/try0/guest.bin')
    data={};ops=0;sim=0;peak=0;pcpu=0
    for item in progress:
        key=item['batch']
        d=key+'/'
        require(digest(a.raw(d+'done.json'))==item['receipt'],'batch receipt')
        receipt=a.get(d+'done.json')
        def raw(k):
            x=a.raw(d+k)
            require(digest(x)==receipt['files'][receipt['attempt']+'/'+k],'modified '+k)
            return x
        train=raw('pairs.bin');held=a.raw(d+'held.bin')
        require([digest(train),digest(held)]==lock['tasks'][key] and len(train)==len(held)==768,'input drift')
        obs=list(struct.iter_unpack('<II',train))
        g=oracle(obs)
        doc=json.loads(raw('outcome.json'))
        require(doc['choice']==g['choice'] and doc['race']==g['race'] and doc['key']==key,'decision')
        seq=cfg['cores']+['early','software']
        rng('execution',key).shuffle(seq)
        require(doc['sequence']==seq and set(doc['runs'])==set(seq),'arms')
        ref=doc['runs']['s2']['3']
        for k in seq:
            f=k+'/'
            meta=doc['runs'][k]
            base='s2' if k=='software' else 'u' if k=='early' else k
            mask=config(base)[0]&255
            code=images[4 if k=='software' else 0 if k=='early' else 8]
            require(meta['firmware']==digest(code) and meta['image']==digest(ram_image(code,obs,mask)),'boot image')
            if key.endswith('-00') or key=='uci00':require(meta['checkpoint']==digest(raw(f+'checkpoint')),'checkpoint')
            events=[json.loads(line) for line in raw(f+'events.jsonl').splitlines()]
            arms=[0] if k=='software' else modes(k)
            require(sorted(e['stage'] for e in events)==sorted(['boot']+['m'+str(m) for m in arms])
                    and all(e['exit']==0 for e in events),'host status')
            peak=max(peak,max(e['peak_rss_bytes'] for e in events))
            pcpu+=sum(e['wall_s'] for e in events)
            for m in arms:
                label=f+'m'+str(m)
                out=raw(label+'.out');blob=raw(label+'.ops')
                require(digest(out)==next(e['stdout_sha'] for e in events if e['stage']=='m'+str(m)),'stdout')
                if k=='early':quick_check(out.decode(),blob,obs,g,meta)
                else:
                    result=check(out.decode(),blob,obs,g,base,m,mask)
                    require(result==meta[str(m)],'reconstructed metrics')
                    if m==3:
                        require(result['cycles']==predict(dict(**ref,race=g['race']),k),'delay model')
                        require(result['retired']==ref['retired'],'instruction count')
                ops+=len(blob)//28
                sim+=1
        row=extract(doc)
        row.update(quality(obs,list(struct.iter_unpack('<II',held))))
        row.update(early=doc['runs']['early']['cycles'],sw8=doc['runs']['s2']['0']['cycles'])
        ideal_cost(row,[f'd{j}' for j in range(8)])
        data[key]=row
    h.close();a.close()
    return data,routes,dict(simulations=sim,custom=ops,run_bytes=sum(p['disk'] for p in progress),
                             batch_wall=sum(p['wall'] for p in progress),child_wall=pcpu,child_peak=peak)
