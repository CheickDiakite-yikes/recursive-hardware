"""Fixed primary analysis. Uses one record per assigned parent, including failures."""
import json,random,sys
from statistics import mean
from pathlib import Path
from ring.measure import require

def interval(pairs,draws,seed):
    # Sample clusters with replacement and weight observations, not clusters, equally.
    rng=random.Random(seed)
    values=[]
    groups=list(pairs.values())
    for _ in range(draws):
        sample=rng.choices(groups,k=len(groups))
        values.append(sum(v for v,n in sample)/sum(n for v,n in sample))
    values.sort()
    return [values[draws//40-1],values[draws*39//40-1]]

def primary(rows,cfg):
    seeds=cfg['lineages']
    idx={(r['seed'],r['stage']):r for r in rows}
    require(len(seeds)==len(set(seeds)) and len(idx)==len(rows),'duplicate')
    require(set(s for s,j in idx)==set(seeds),'assignment')
    B=cfg['budgets'][1]
    data=[]; clusters={}; diff={}
    for seed in seeds:
        g=idx[seed,0];r=idx[seed,1]
        require(r['prefix']==[g['proposal']] and r['budget']==B,'wrong pair')
        require(g['eligible']==r['prior_ok'] and r['eligible']==(r['local_ok'] and g['eligible']),'admission drift')
        require(r['latest_disabled_ops']==0 and r['issued']==11+(cfg['depths'][1]-1)*r['groups'],'attribution')
        for side in ['on','off']:
            c=r['cycles_'+side]
            hit=r['eligible'] and c<=B
            require(r['success_'+side]==hit and r['C_'+side]==(c if hit else B),'deadline')
        d=r['C_off']-r['C_on']
        require(d/B==r['effect'],'score drift')
        data.append(r)
        diff[seed]=(d,1)
        old,n=clusters.get(g['proposal'],(0,0))
        clusters[g['proposal']]=(old+d,n+1)
    def ci(group):
        return [v/B for v in interval(group,cfg['draws'],cfg['bootstrap_seed'])]
    values=[r['effect'] for r in data]
    low,high=ci(diff)
    m=mean(values)
    return dict(n=len(data),distinct_parents=len(clusters),mean=m,ci=[low,high],cluster_ci=ci(clusters),
        censored_mean_cycles={k:mean(r['C_'+k] for r in data) for k in ('on','off')},
        parent_ok=sum(r['prior_ok'] for r in data),eligible=sum(r['eligible'] for r in data),
        successes={k:sum(r[k] for r in data) for k in ('success_on','success_off','bank_success')},
        wins=sum(d>0 for d in values),losses=sum(d<0 for d in values),ties=values.count(0),
        both_fail=sum(not(r['success_on'] or r['success_off']) for r in data),
        reduction=low>0,point_meets_practical=m>=cfg['practical'],lower_exceeds_practical=low>cfg['practical'])

if __name__=='__main__':
    src=Path(sys.argv[1])
    rows=json.loads((src/'report.json').read_text())
    cfg=json.loads((src/'run.json').read_text())['cfg']
    print(json.dumps(primary(rows,cfg),indent=2,sort_keys=True))
