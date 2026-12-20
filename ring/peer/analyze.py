import sys,json,zipfile
from pathlib import Path
from ring.peer.run import Archive,choose,verify_ops,sha,sha_bytes,parse,require,save
from ring.results.analyze import table

def check(bundle,path,output):
    a=Archive(bundle)
    z=zipfile.ZipFile(path)
    read=lambda k:json.loads(z.read(k))
    for p,h in read('inputs.json').items():require(sha(bundle if p.endswith('.zip') else p)==h,'identity')
    rows=read('summary.json')
    require([r['seed'] for r in rows]==a.cfg['lineages'],'sample')
    for x,r in zip(rows,[r for r in a.rows if r['stage']==1],strict=True):
        s=r['seed'];d=str(s)+'/'
        receipt=read(d+'done.json')
        require(receipt['row']==x and x['parent']==r['prefix'][0],'data')
        require((x['peer'],x['cells'],x['peer_cells'])==choose(a,s,x['parent']),'assignment')
        for name,h in receipt['files'].items():
            if d+name in z.NameToInfo:require(sha_bytes(z.read(d+name))==h,'receipt mismatch')
        require(read(d+'parent/initial.json')['image']==read(d+'peer/initial.json')['image'],'program')
        reference,_=a.trace(f'p{s}/g1/search/fork/fixed_on')
        for k,metric in [('parent/on','inherited'),('peer/off','software'),('peer/mapped','peer_cycles')]:
            events,m=parse(z.read(d+k+'.out').decode())
            require(m[0]==x[metric] and [w[:2] for w in events]==[w[:2] for w in reference],'semantic change')
        require(x['peer_uses']==verify_ops(z.read(d+'peer/mapped.ops'),x['peer'])==m[5] and
            x['inherited']==r['cycles_on'] and x['software']==r['software'] and
            x['delta']==x['software']-x['peer_cycles'],'timing or operations')
    tot=lambda k:sum(x[k] for x in rows)
    stats=dict(n=len(rows),exact=sum(x['cells']==x['peer_cells'] for x in rows),
        max_difference=max(abs(x['cells']-x['peer_cells']) for x in rows),peer_uses=tot('peer_uses'),
        parent_uses=tot('parent_uses'),faster_than_software=sum(x['delta']>0 for x in rows),
        faster_than_parent=sum(x['peer_cycles']<x['inherited'] for x in rows),
        software=tot('software'),inherited=tot('inherited'),peer=tot('peer_cycles'),
        reduction=tot('delta')/tot('software'),distinct=len(set(x['peer'] for x in rows)))
    print(stats)
    table(Path(output)/'peer.csv',rows)
    save(Path(output)/'peer.json',stats)
if __name__=='__main__':check(*sys.argv[1:])
