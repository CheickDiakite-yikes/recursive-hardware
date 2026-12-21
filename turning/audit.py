"""Reconcile every paired trace, source, image, step and independent static plan."""
import hashlib, json, struct, sys, zipfile
from pathlib import Path
from bootstrap.experiment import fit
from bootstrap.isa import BASES, image, read_guest
from bootstrap.units import evaluate, rtl
from shared.export import clean, include
from shared.audit import read_arm
from shared.feedback import patch, unroll
from shared.solver import coverage, value
from shared.chip import WORDS
from shared.loop import packed
from tools.record import require,save,sha
from .study import disjoint,original,reference

ARCHIVE=Path('turning/evidence.zip')
OUT=Path('turning/results.json')


def export(root):
    with zipfile.ZipFile(ARCHIVE,'x') as z:
        for p in sorted(root.rglob('*')):
            if not p.is_file() or not (include(p) or p.name=='fault.out'):continue
            name=str(p.relative_to(root))
            data=p.read_bytes()
            if p.name!='state' and p.suffix!='.bin':data=clean(data)
            require(not any(x in data for x in [b'/Users/',b'/var/folders/',b'/private/',b'ghp_',b'github_pat_']), name)
            z.writestr(zipfile.ZipInfo(name),data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    ARCHIVE.with_suffix('.sha256').write_text(sha(ARCHIVE)+'  evidence.zip\n')


def check(root=None):
    if root is None:
        require(sha(ARCHIVE)==ARCHIVE.with_suffix('.sha256').read_text().split()[0],'archive digest')
        z=zipfile.ZipFile(ARCHIVE)
        read=z.read
    else:
        read=lambda f:(root/f).read_bytes()
    get=lambda f:json.loads(read(f))
    result={'pilot':{},'steps':[]}
    p=get('pilot/complete.json')
    for file,digest in p['sources'].items():require(sha(file)==digest,'source '+file)
    codes=p['codes']
    prefix='pilot/'+p['attempt']+'/'
    for key,code in list(codes.items())+[('scan',p['scan'])]:
        path=prefix+('c'+key if key!='scan' else key)
        require(read_guest(read(path+'/guest.bin'))==code,'guest')
    def verify(prefix,rec,ws,units,paths,logging=False):
        img=read(prefix+'image.bin')
        require(img==image(paths,*packed(ws)) and rec['image']==hashlib.sha256(img).hexdigest(),'image')
        require(rec['checkpoint']==hashlib.sha256(read(prefix+'state')).hexdigest(),'checkpoint')
        want=reference(ws)
        alt=coverage(ws,3)
        require(alt['score']==want['best'] and list(alt['plan'])==list(want['plan']),'unrestricted optimum')
        info=[]
        for i,arm in enumerate(rec['arms']):
            raw=read(prefix+f'arm{i}.out')
            ops=read(prefix+f'ops{i}.bin')
            a=read_arm(raw,ops)
            for k in ('cycles','events','retired','custom'):require(a[k]==arm[k],prefix+k)
            scores=want['ordered'][:want['stop'] if i else None] if logging else []
            require(a['events']==[[2,0]]+[[4,s] for s in scores]+want['tail'],'prefix or choice')
            traces=list(struct.iter_unpack('<7I',ops))
            hits=[0]*len(units)
            before=[0]*len(units)
            for start,end,pc,op,x,y,v in traces:
                idx=op>>25
                j=(pc-BASES[i])//4
                require(start<end<a['cycles'] and 0<=j<len(paths[i]) and pc%4==0 and
                        paths[i][j]==op and op&127==43 and evaluate(units[idx]['expr'],x,y,units)==v,'retirement')
                hits[idx]+=1
                before[idx]+=int(end<a['first'])
            prof={int(r[1]):int(r[2]) for l in raw.decode().splitlines() if (r:=l.split())[0]=='P'}
            require(hits==arm['hits'] and arm['profile']==[prof.get(BASES[i]+4*j,0) for j in range(len(paths[i]))],'profile')
            info.append(dict(cycles=a['cycles'],hits=hits,before=before,issued=a['first']))
        return info
    units,old=original()
    require(read(prefix+'extension.v').decode()==rtl(units),'pilot hardware')
    for label,ws in [('old',old),('overlap',{(1,2,3):20,(4,5,6):1,(4,5,7):1})]:
        result[label]=reference(ws)
        for log in [0,1]:
            name=label+str(log)
            info=verify(prefix+name+'/',p['rows'][name],ws,units,[codes['0'+str(log)],codes['1'+str(log)]],log)
            require(not any(sum(x['hits']) for x in info),'software only')
            result['pilot'][name]=[a['cycles'] for a in info]
    paths=[codes['10']]
    units=[]
    for i in range(4):
        folder=f'g{i}/'
        g=get(folder+'complete.json')
        path=folder+g['attempt']+'/'
        require(g['units']==units and read(path+'extension.v').decode()==rtl(units),'core')
        require(b'SUCCESS' in read(path+'proof.out'),'proof')
        if units:require(b'FAIL' in read(path+'fault.out') and get(path+'witness.json')['signal'],'fault missed')
        require(g['eligible'] and fit(g['routes']) and [r['seed'] for r in g['routes']]==[7,19,41],'routes')
        for r in g['routes']:
            report=get(path+f"route{r['seed']}.json")
            require(next(iter(report['fmax'].values()))['achieved']==r['mhz'],'clock')
            require(all(r[k]==v['used'] for k,v in report['utilization'].items()),'area')
        sw,cur=paths[0],paths[-1]
        prev=paths[-2] if i else cur
        row=dict(logic=g['routes'][0]['TRELLIS_COMB'],mhz=min(r['mhz'] for r in g['routes']))
        for label,ws in [('strict',WORDS),('mirror',{w[::-1]:n for w,n in WORDS.items()})]:
            rec=g[label]
            pair=verify(path+label+'/',rec,ws,units,[prev,cur])
            row[label]=[a['cycles'] for a in pair]
            if i:
                require(row[label][0]==result['steps'][-1][label][1],'chain')
                a,b=rec['arms']
                require(a['hits']==b['hits'][:-1]+[0] and a['retired']-b['retired']==
                        b['hits'][-1]*(len(units[-1]['words'])-1),'attribution')
            if label=='strict':row['deploy_hits']=pair[1]['hits']
        row['passes']=i>0 and all(row[k][1]*100<=row[k][0]*99 for k in ['strict','mirror'])
        if i==3:
            verify(path+'total/',g['total'],WORDS,units,[sw,cur])
        else:
            words,types=unroll(cur,g['strict']['arms'][1]['profile'],i)
            require(dict((tuple(t),n) for t,n in g['words'])==words and disjoint(words),'scan assumption')
            rec=g['search']
            pair=verify(path+'search/',rec,words,units,[prev,cur])
            row['search']=[a['cycles'] for a in pair]
            row['before']=pair[1]['before']
            row['hits']=pair[1]['hits']
            if i:
                require(pair[0]['hits']==pair[1]['hits'][:-1]+[0] and pair[1]['before'][-1]>0,'switch')
                total=verify(path+'total/',g['total'],words,units,[sw,cur])
                require(total[1]==pair[1] and not any(total[0]['hits']),'total')
            direct=verify(path+'direct/',g['direct'],words,units,[sw,p['scan']])
            row['software'],row['direct']=[a['cycles'] for a in direct]
            want=reference(words)
            ranked=sorted(want['plan'],key=lambda t:-value(words,{t}))
            group=types[ranked[0]]
            require(group==g['chosen'] and g['next']==patch(cur,group,i),'selection')
            if not i:initial=[types[t][0]['expr'] for t in ranked]
            row.update(stop=want['stop'],plans=len(want['ordered']),expr=group[0]['expr'])
            units.append(group[0])
            paths.append(g['next'])
        result['steps'].append(row)
    fixed=get('fixed.json')
    require(initial==[u['expr'] for u in units]==[u['expr'] for u in fixed['units']] and
            fixed['identical'] and fixed['code']==paths[-1],'fixed')
    result['staged']=sum(s.get('search',[0,0])[1] for s in result['steps'])
    result['all_software']=sum(s.get('software',0) for s in result['steps'])
    if root is None:z.close()
    return json.loads(json.dumps(result))


if __name__=='__main__':
    if '--export' in sys.argv:export(Path(sys.argv[2]))
    data=check(Path(sys.argv[2]) if '--compare' in sys.argv else None)
    if '--write' in sys.argv:save(OUT,data)
    require(data==json.loads(OUT.read_text()),'summary drift')
    print('Three installs, two marginal forks, one fixed image. Staged cycles',data['staged'])
