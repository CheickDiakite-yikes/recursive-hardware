"""Bundle the sizing/tuning observations separately from the locked study."""
import json,sys
from pathlib import Path
from statistics import mean,stdev
from ring.measure import save,require
from ring.packed.study import load

def bundle(root,output):
    root=Path(root)
    table={}
    for key in ('size01/report','tune01/tuning','dry01/report'):
        table[key]=load(root/(key+'.json'))
    data=table['tune01/tuning']
    totals={m:{k:sum(r[k] for r in data if r['policy']==m) for k in ('off','on','bank')} for m in sorted({r['policy'] for r in data})}
    h=table['size01/report']
    eligible={r['seed'] for r in h if r['stage']==1 and r['qualifies']}
    rows=[r for r in data if r['policy']=='swar-screen']
    B=500000
    d=[(min(B,r['off'])-min(B,r['on']))/B if r['seed'] in eligible else 0.0 for r in rows]
    pilot=dict(d=d,mean=mean(d),sd=stdev(d))
    dry=table['dry01/report']
    require(len(data)==40 and len([r for r in dry if r['stage']==1])==8,'incomplete development')
    dry_effect=[r['effect'] for r in dry if r['stage']==1]
    table['summary']=dict(totals=totals,sizing_proxy=pilot,dry_mean=mean(dry_effect),dry_sd=stdev(dry_effect))
    print(table['summary'])
    save(Path(output),table)
if __name__=='__main__':bundle(*sys.argv[1:])
