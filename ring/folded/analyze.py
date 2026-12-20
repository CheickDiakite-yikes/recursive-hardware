"""Check the archive of fixed multi-cycle cores and compare identical workloads."""
from pathlib import Path
from zipfile import ZipFile
import json,sys
from ring.results.archive import Archive,require,sha,sha_bytes,LIMITS
from ring.folded.build import WIDTHS
from ring.results.analyze import table

def check(path,folded,dest):
    a=Archive(path)
    z=ZipFile(folded)
    load=lambda k:json.loads(z.read(k))
    sources=load('sources.json')
    require(all(sha(k)==v for k,v in sources.items()),'revision')
    require(load('replay.json')==dict(archive=sha(path),script=sha('ring/folded/run.py'),hardware=sha_bytes(z.read('sources.json'))),'run version')
    records=load('results.json')
    index={(r['width'],r['seed'],r['stage']):r for r in records}
    require(len(index)==len(records)==len(WIDTHS)*len(a.rows),'grid')
    allowed={r['seed'] for r in a.rows if r['stage']==2 and r['eligible']}
    out=[]
    for w in (32,*WIDTHS):
        pref=f'w{w}/'
        c=a.cores['all'] if w==32 else load(pref+'build.json')
        if w<32:
            require(b'DONE (PASS, rc=0)' in z.read(pref+'bmc.out'),'proof')
            require(c['rtl']==sha_bytes(z.read(pref+'extension.v')) and c['system']==sha_bytes(z.read(pref+'system.v')),'HDL')
            require([r['seed'] for r in c['routes']]==[7,19,41],'placements')
            for r in c['routes']:
                p=load(pref+'route'+str(r['seed'])+'.json')
                f,=p['fmax'].values()
                require(f['achieved']==r['mhz'] and all(r[k]==v['used'] for k,v in p['utilization'].items()),'report')
        fits=all(r['mhz']>=25 and all(r[k]<=cap for k,cap in LIMITS.items()) for r in c['routes'])
        require(fits==c['fits'],'limits')
        result=[]
        for v in a.rows:
            s=v['seed'];j=v['stage']
            d=f'p{s}/g{j}/search/bank/full'
            raw=a.get(d+'.json')
            t=raw['cycles']
            if w<32:
                m=index[w,s,j]
                folder=pref+f'p{s}-g{j}/'
                doc=load(folder+'done.json')
                trace=z.read(folder+'full.out')
                require(doc['obs']==m and sha_bytes(trace)==doc['files']['full.out'] and
                        m['base_digest']==raw['ops_sha'] and m['delayed_digest']==doc['files']['full.ops'],'receipts')
                events=trace.splitlines()
                ref,_=a.trace(d)
                vals=[list(map(int,r.split()[1:])) for r in events[:-2]]
                delay=32//w-1
                require(len(vals)==len(ref)==258 and vals==[[k,b,t0+delay*n,u,n] for k,b,t0,u,n in ref],'delayed event')
                t=int(events[-1].split()[1])
                require(t==vals[-1][2]==m['cycles'] and m['error']==0 and m['ops']==raw['custom'],'totals')
            result.append((s in allowed,t,v['cycles_on']))
        full=[(x,y) for ok,x,y in result if ok]
        fixed=sum(x for x,y in full)
        staged=sum(y for x,y in full)
        util={k:max(r[k] for r in c['routes']) for k in LIMITS}
        out.append(dict(width=w,delay=32//w-1,**util,minimum_mhz=min(x['mhz'] for x in c['routes']),fits=fits,
            below2300=bool(fits and util['TRELLIS_COMB']<=2300),n=len(full),fixed=fixed,staged=staged,
            reduction=1-fixed/staged,wins=sum(x<y for x,y in full),all_cycles=sum(x for ok,x,y in result),
            all_staged=sum(y for ok,x,y in result),all_wins=sum(x<y for ok,x,y in result)))
    table(Path(dest),out)
    for r in out:print(r['width'],r['TRELLIS_COMB'],r['fixed'],r['reduction'],r['wins'])
if __name__=='__main__':check(*sys.argv[1:])
