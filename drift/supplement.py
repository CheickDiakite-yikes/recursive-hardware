"""Portable control data and a separate check of the shortened guest and fixed covers."""
from .audit import Bundle,ROOT,Path,require,frozen,struct,json,oracle
from .short_control import short_check
from .sweep import D,read,sha,save,fits
from .export import zipfile,clean,add,sys,digest
from .report import table
from .metrics import extract,ideal_cost

def pack(base,target):
    with zipfile.ZipFile(target,'x') as z:
        for series in ('controls','short'):
            for p in sorted((base/series).rglob('*')):
                if not p.is_file() or any(par.name in ('obj','check') for par in p.parents):continue
                if p.name not in ('contract.v','extension.v','system.v','sim.cpp','bmc.out','check.sby',
                    'events.jsonl','done.json','result.json','route7.json','route19.json','route41.json',
                    'ops','m2.ops','m2.out','search.out'):continue
                add(z,str(p.relative_to(base)),clean(p))

def analyze():
    z=Bundle(ROOT/'controls.zip')
    a=Bundle(ROOT/'trials.zip')
    keys=frozen()['tasks']
    cases=[]
    for key in keys:
        obs=list(struct.iter_unpack('<II',a.raw(key+'/pairs.bin')))
        g=oracle(obs)
        row=dict(key=key,first=g['race'][0],full=g['choice'])
        for k in D:
            root=f'short/{k}/{key}/'
            doc=z.get(root+'done.json')
            records={}
            for f in ['ops','search.out']:
                records[f]=z.raw(root+'try0/'+f)
                require(digest(records[f])==doc['files']['try0/'+f],'short receipt')
            cycles=short_check(records['search.out'].decode(),records['ops'],obs,g,k)
            require(cycles==doc['cycles'] and doc['choice']==row['first'],'short timing')
            row[k]=cycles
        require(len(set(row[k] for k in D[1:]))==1 and row['d']-row['d7']==320,'not symmetric')
        cases.append(row)
    dev=read(ROOT/'dev.json')['records']
    controls=[]
    for k in ['d17','d017','d01','s1']:
        base='controls/'+k+'/'
        doc=z.get(base+'done.json')
        require(fits(doc['routes']) and len(doc['routes'])==3,'routes')
        for r in doc['routes']:
            raw=z.get(base+f"trial/route{r['seed']}.json")
            require(raw['utilization']['TRELLIS_COMB']['used']==r['TRELLIS_COMB'],'area')
        n=0
        if k.startswith('d'):
            require(b'DONE (PASS, rc=0)' in z.raw(base+'trial/bmc.out'),'proof')
            for job in dev:
                q=base+job['key']+'/'
                v=z.get(q+'result.json')
                cost=ideal_cost(extract(job),['d'+x for x in k[1:]])
                out=z.raw(q+'m2.out').decode().splitlines()
                require(int(out[-1].split()[1])==v['expected']==v['measured']==cost,'cover mismatch')
                require(digest(z.raw(q+'m2.ops'))==v['result']['2']['ops'],'cover operations')
                n+=1
        controls.append(dict(kind=k,cells=max(r['TRELLIS_COMB'] for r in doc['routes']),
                             proof=doc['proof'],replays=n,matched=n))
    table(Path('drift/tables/early.csv'),cases)
    table(Path('drift/tables/controls.csv'),controls)
    summary={}
    for label,prefix in [('synthetic','s'),('uci','uci')]:
        part=[r for r in cases if r['key'].startswith(prefix)]
        summary[label]=dict(n=len(part),changed=sum(r['first']!=r['full'] for r in part),
            fixed=sum(r['d7'] for r in part),fallback=sum(r['d'] for r in part),
            online=sum((r['d'] if r['key'].endswith('-00') else r['d7']) for r in part))
    # A single initial calibration-only search for the continuous UCI sequence.
    summary['uci']['online']+=320
    save(Path('drift/tables/early.json'),summary)
    print(summary,controls)
    a.close();z.close()
if __name__=='__main__':
    if len(sys.argv)>1:pack(Path(sys.argv[1]),ROOT/'controls.zip')
    analyze()
