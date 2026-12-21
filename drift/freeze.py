"""Write one new protocol receipt. Never replace an existing freeze."""
import json,sys
from .study import inputs,load,batches,manifest
from .sweep import Path,select,ALL,D,sha,save,require,fits
from .frontier import training_costs,policy
from .chisel import realize
from .units import Run,tree
from .count import audit
from .compact import compressor

def qualify_extra(base,hw):
    folder=base/'rewrite'
    for k in range(1,8):
        tag=f'{k:03b}'
        p=folder/tag
        doc=load(p/'done.json')
        require(doc['source']==sha(p/'extension.v') and (p/'extension.v').read_text()==realize(tag),'variant drift')
        rows=doc['routes']
        if len(rows)!=3 or not fits(rows):continue
        # Verify all input words and the decoder independently before admitting an area improvement.
        stamp=p/'proof.json'
        if not stamp.exists():
            r=Run(p/('proof%d'%len(list(p.glob('proof*')))))
            design=Path('drift/proof.v').read_text().replace('@MASK@','255').replace('@DELAY@','0')
            # Sequential harness is also used for purely combinational candidates.
            # Cut the independent arithmetic proof at the 32 mismatch bits.
            cert=audit(realize(tag)) if tag[-1]=='1' else None
            if cert:
                logic=compressor().replace('v[','different[')
                design=design.replace('wire [5:0] expected=@SUM@;',logic+'\nwire [5:0] expected=cost;')
            (r.d/'contract.v').write_text(design.replace('@SUM@',tree(list(range(32))).replace('v[','different[')))
            spec=r.d/'job.sby'
            spec.write_text(f"""[options]
mode bmc
depth 16
[engines]
smtbmc bitwuzla
[script]
read -formal extension.v contract.v
prep -top contract
[files]
{p}/extension.v
{r.d}/contract.v
""")
            out=r.call('bmc','sby','-d',r.d/'check',spec,timeout=60)
            require('DONE (PASS, rc=0)' in out,'no proof')
            save(stamp,dict(bdd=cert,path=r.d.name,design=doc['source'],log=sha(r.d/'bmc.out')))
        proof=load(stamp)
        require(proof['design']==doc['source'] and proof['log']==sha(p/proof['path']/'bmc.out'),'variant receipt')
        cells=max(e['TRELLIS_COMB'] for e in rows)
        mhz=min(e['mhz'] for e in rows)
        if (cells,-mhz)<(hw['u']['cells'],-hw['u']['mhz']):
            hw['u']=dict(mapping='rewrite/'+tag,cells=cells,mhz=mhz)

def development(base):
    ordered=[]
    for s in range(71,77):
        for j in range(12):
            folder=base/'dev01'/f's{s}-{j:02}'
            doc=load(folder/'done.json')
            p=doc['attempt']+'/outcome.json'
            require(sha(folder/p)==doc['files'][p],'pilot drift')
            ordered.append(load(folder/p))
    return ordered

def freeze(base,tag):
    base=Path(base)
    protocol=Path('drift/protocol')
    cfgfile=protocol/(tag+'.json')
    lock=protocol/(tag+'-lock.json')
    require(not (lock.exists() or cfgfile.exists()),'refuse to replace freeze')
    hw=select(base)
    qualify_extra(base,hw)
    totals=training_costs(development(base),list(hw))
    cfg=dict(purpose='confirmation',seeds=list(range(52001,52033)),digits='heldout',
             early=True,cores=list(hw),all_banks=[k for k in hw if k not in D],
             hardware=hw,training=totals,capacity=2260)
    cfg.update(policy(hw,totals,cfg['capacity']))
    tasks=manifest(cfg,base/'optdigits.zip')
    prev={h for folder in ('dev01','dry01') for pair in load(base/folder/'run.json')['tasks'].values() for h in pair}
    require(len(tasks)==420 and not prev.intersection(h for pair in tasks.values() for h in pair),'split overlap')
    save(cfgfile,cfg)
    docs=[str(cfgfile),'drift/protocol/confirmatory.md','drift/protocol/frontier.md']
    save(lock,dict(study=dict(cfg=cfg,inputs=inputs(),tasks=tasks),additional={f:sha(f) for f in docs}))
    print('FROZEN',sha(lock),'static',cfg['start'],'eligible banks',cfg['banks'],'zero-wait',hw['u'])

if __name__=='__main__':freeze(*sys.argv[1:])
