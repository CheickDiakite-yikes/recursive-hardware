import json,sys,zipfile
from pathlib import Path
from ring.results.archive import Archive,sha_bytes,require,sha,parse
from ring.results.analyze import table,save
from ring.sensitivity.run import OPTIONS

def check(source,path,dest):
    a=Archive(source)
    z=zipfile.ZipFile(path)
    read=lambda p:json.loads(z.read(p))
    dev=read('dev.json')
    extra=read('reuse.json')
    identity=read('identity.json')
    require(identity['ring/evidence/study.zip']==sha(source),'study mismatch')
    for k,h in identity.items():
        if k.startswith('ring/') and not k.endswith('.zip'):require(sha(k)==h,'drift')
    combined=dev['rows']+extra
    keys=set()
    for r in combined:
        seed=r['seed'];folder=r['setting']+'-'+str(seed)+'/'
        require(folder not in keys,'duplicate')
        keys.add(folder)
        stamp=read(folder+'done.json')
        require(stamp['row']==r,'row')
        for n,h in stamp['files'].items():
            if folder+n in z.NameToInfo:require(sha_bytes(z.read(folder+n))==h,'hash')
        decisions=[]
        for side in ('on','off','bank'):
            events,m=parse(z.read(folder+side+'.out').decode())
            stats=read(folder+side+'.json')
            require(len(events)==258 and m[0]==stats['cycles']==r[side] and stats['complete'],'trace')
            require((m[5]==0)==(side=='off'),'mode')
            decisions.append([v[:2] for v in events])
        require(decisions[0]==decisions[1]==decisions[2],'decisions')
        if r['phase']=='confirmatory':
            gold,_=a.trace(f'p{seed}/g1/search/fork/fixed_off')
            require(decisions[0]==[v[:2] for v in gold],'original scores')
    def summarize(rows):
        return {k:sum(r[k] for r in rows) for k in ('off','on','bank','bytes')}
    scores={k:summarize([r for r in dev['rows'] if r['setting']==k]) for k in OPTIONS}
    best=min(OPTIONS,key=lambda k:(scores[k]['off'],scores[k]['bytes'],k))
    require(len(dev['rows'])==48 and len(extra)==96 and best==dev['selected'] and
        all(x['setting']==best for x in extra) and [x['seed'] for x in extra]==a.cfg['lineages'],'selection')
    measured=summarize(extra)
    old=[x for x in a.rows if x['stage']==1]
    result=dict(selected=best,development=scores,measured=measured,
       sw_reduction=1-measured['off']/sum(r['cycles_off'] for r in old),
       inherited_reduction=1-measured['on']/measured['off'],bank_reduction=1-measured['bank']/measured['on'],
       wins=sum(r['on']<r['off'] for r in extra),bank_wins=sum(r['bank']<r['on'] for r in extra),
       cross_compiler=1-sum(x['cycles_on'] for x in old)/measured['off'])
    print(result)
    save(Path(dest)/'compiler.json',result)
    table(Path(dest)/'compiler.csv',combined)
if __name__=='__main__':check(*sys.argv[1:])
