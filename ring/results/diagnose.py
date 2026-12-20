"""Post hoc checks. No retuning of the locked endpoint."""
import sys,collections,statistics
from pathlib import Path
from ring.results.archive import Archive,load,require,schedules
from ring.packed.study import save
from ring.results.analyze import table

def diagnose(path,folder):
    folder=Path(folder)
    a=Archive(path)
    seq=schedules(a.cfg)
    classes=load('ring/evidence/suffix.json')['collisions']
    rows=[r for r in a.rows if r['stage']==1]
    diagnostics=[]
    for r in rows:
        s=r['seed'];f,g=seq[s][:2]
        equivalents=next((block for block in classes[str(f)] if g in block),[g])
        o=a.get(f'p{s}/g1/search/oracle.json')
        fitted=[i for i,v in enumerate(o['scores']) if v==o['loss']]
        if r['prefix']==[f]:
            require(len({o['scores'][i] for i in equivalents})==1,'noise split an exact class')
        diagnostics.append(dict(seed=s,teacher_parent=f,parent_correct=r['prefix']==[f],teacher=g,
            fitted=r['proposal'],class_ids=' '.join(map(str,equivalents)),n_aliases=len(equivalents)-1,
            minimizers=' '.join(map(str,fitted)),same_class=fitted==equivalents,admitted=r['eligible']))
    table(folder/'alias.csv',diagnostics)
    counts=collections.Counter((r['n_aliases']>0,r['admitted']) for r in diagnostics)
    print('Ambiguous and admitted',counts,'matching class',sum(r['same_class'] for r in diagnostics))
    bins=[]
    for B in range(100000,1500001,25000):
        cost=lambda k,r:min(B,r[k]) if r['eligible'] else B
        success=lambda k:sum(r['eligible'] and r[k]<=B for r in rows)
        delta=[cost('cycles_off',r)-cost('cycles_on',r) for r in rows]
        bins.append(dict(budget=B,on=success('cycles_on'),off=success('cycles_off'),fixed=success('bank'),
                        mean_cycles=statistics.mean(delta),fraction=statistics.mean(delta)/B))
    table(folder/'budget.csv',bins)
    print('Counterfactual deadline cuts',*[r for r in bins if r['budget'] in (250000,500000,1000000)])
if __name__=='__main__':diagnose(*sys.argv[1:])
