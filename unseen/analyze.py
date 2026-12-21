"""Out-of-sample predictions and paired effects. The unit of inference is a complete lineage."""
import csv,io,json,random,sys
from pathlib import Path
from math import prod
from statistics import mean
from tools.record import require
from .study import ROOT,lock,seed
from .tasks import create,reference,IDENTITY
from .inspect import STRATEGIES


def decompose(row,trials,v,g,cfg):
    c=[row['masks'][str(i)]['emit'] for i in range(1<<g)]
    a,b=cfg['scalar_pair' if v==0 else 'vector_pair']
    errors=[]
    pair=lost=0
    for mask in range(1,1<<g):
        pred=0
        for obs in trials:
            p,q=obs>>21,(obs>>18)&7
            if p and q and mask>>(p-1)&1 and mask>>(q-1)&1:
                n=min(12,1+(obs&255))
                local=a+b*n
                pred+=local
                if mask==len(c)-1:
                    pair+=1
                    if obs&255!=12:lost+=local
        excess=c[0]-c[mask]-sum(c[0]-c[1<<i] for i in range(g) if mask>>i&1)
        errors.append(excess-pred)
    newest=c[(1<<(g-1))-1]
    return dict(latest=(newest-c[-1])/newest,first_only=(c[1]-c[-1])/c[1],all_off=(c[0]-c[-1])/c[0],
        additive=excess/c[0],product=prod(c[1<<i]/c[0] for i in range(g))-c[-1]/c[0],
        residual=errors[-1]/c[0],pairs=pair,interaction=excess,losers=lost,checks=len(errors),
        misses=sum(x!=0 for x in errors),max_error=max(map(abs,errors)),off=c[0],on=c[-1],
        parent=g in (row['winner']>>5,(row['winner']>>2)&7))


def sample(unit,vectors,cfg):
    # One shared set of bootstrap indices for every endpoint within this panel.
    n=len(unit)
    rng=random.Random(cfg['bootstrap'])
    samples=[rng.choices(range(n),k=n) for _ in range(cfg['draws'])]
    for key,values in vectors.items():
        require(len(values)==n,'unmatched pairs')
        if min(values)==max(values):lo=hi=values[0]
        else:
            draws=sorted(sum(values[i] for i in ids)/n for ids in samples)
            lo,hi=draws[249],draws[9749]
        yield key,[mean(values),lo,hi]


def summarize(panel,entries,cfg):
    vectors={}
    totals=[sum(x['cost'][i] for x in entries) for i in range(12)]
    winner=cfg['winners']['resident']
    fixed=cfg['sets']['fixed']
    post=min(fixed,key=totals.__getitem__)
    economic={}
    for name,index in [('selected',cfg['winners']['fixed']),('post',post),('oracle',None),
                       ('programmable',cfg['winners']['programmable']),('scratch',10),('home',11)]:
        pairs=[(x['cost'][winner],x['cost'][index] if index!=None else min(x['cost'][i] for i in fixed)) for x in entries]
        vectors[name]=[(b-a)/b for a,b in pairs]
        economic[name]=dict(v=index,wins=sum(b>a for a,b in pairs),ties=sum(a==b for a,b in pairs),
            losses=sum(a>b for a,b in pairs),mean_cycles=mean(b-a for a,b in pairs),
            range=[min(b-a for a,b in pairs),max(b-a for a,b in pairs)])
    mech={}
    for v in (0,6):
        stats={}
        for g in (1,2,3):
            items=[x['mech'][v,g] for x in entries]
            for key in ['latest','first_only','all_off','additive','product','residual']:
                vectors[f'{v}/{g+1}/{key}']=[r[key] for r in items]
            row={k:sum(x[k] for x in items) for k in ['checks','misses','pairs','interaction','losers','parent']}
            row['max_error']=max(r['max_error'] for r in items)
            row['latest_faster']=sum(r['latest']>0 for r in items)
            stats[g+1]=row
        mech[v]=stats
    return dict(panel=panel,n=len(entries),totals=totals,comparisons=economic,mechanisms=mech,
                estimates=dict(sample(entries,vectors,cfg)),trials=sum(sum(r['tried']) for r in entries),
                chains=sum(all(r['mech'][0,g]['parent'] for g in (1,2,3)) for r in entries),
                regenerated=sum(r['regenerated'] for r in entries))


def calculations(read):
    cfg=lock()
    outcomes={}
    rows=[]
    for panel,n in cfg['panels'].items():
        entries=[]
        for i in range(n):
            name=f'{panel}-{i:02d}'
            task=create(seed(),panel,i,cfg['tests'])
            ss=read(name)['strategies']
            require(all(x['verdict']==0 and len(x['rows'])==4 for x in ss.values()),'incomplete lineage, withhold')
            costs=[ss[str(v)]['charged'] for v in range(len(STRATEGIES))]
            item=dict(cost=costs,mech={},tried=[],regenerated=0)
            row=dict(name=name,**dict(zip(STRATEGIES,costs)))
            past=[IDENTITY]
            for g,job in enumerate(task['jobs']):
                ref=reference(job,past)
                item['regenerated']+=job['regenerated']
                past.append(job['reference'])
                item['tried'].append(len(ref['trial']))
                row[f'g{g+1}_tried']=len(ref['trial'])
                row[f'g{g+1}_id']=ref['k']
                for v in (0,6):
                    if not g:continue
                    detail=decompose(ss[str(v)]['rows'][g],ref['trial'],v,g,cfg)
                    item['mech'][v,g]=detail
                    row.update({f'{STRATEGIES[v]}{g+1}_{k}':val for k,val in detail.items()})
            entries.append(item)
            rows.append(row)
        outcomes[panel]=summarize(panel,entries,cfg)
    data=io.StringIO()
    w=csv.DictWriter(data,fieldnames=rows[0].keys(),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    return {'results.json':json.dumps(outcomes,sort_keys=True,indent=2)+'\n','lineages.csv':data.getvalue()}


if __name__=='__main__':
    source=Path(sys.argv[1])
    for filename,data in calculations(lambda name:json.loads((source/name/'complete.json').read_text())).items():
        dest=ROOT/filename
        if '--check' in sys.argv:require(dest.read_text()==data,filename)
        else:dest.write_text(data)
        print(filename,len(data))
