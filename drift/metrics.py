"""Analysis functions over independently audited per-batch cycle counts."""
from .units import require
from .execute import config
from .streams import order
import math,random,statistics

def mean(xs):return statistics.mean(xs)

def interval(xs,seed=481201):
    r=random.Random(seed)
    n=len(xs)
    boot=sorted(sum(r.choices(xs,k=n))/n for _ in range(20000))
    return [boot[499],boot[19499]]

def service(k):
    return config(k)[1][:8]

def dispatch(banks,start):
    # A static priority encoder for the *previous* winner. The guest emits the ID.
    return [min(banks,key=lambda k:(service(k)[i],sum(service(k)),k!=start,k)) for i in range(8)]

def path(rows,plan,start):
    active=start
    used=[]
    for row in rows:
        used.append(active)
        active=plan[row['choice']]
    return used

def cost(rows,schedule):
    return sum(r['cost'][k] for r,k in zip(rows,schedule,strict=True))

def best(rows,banks):
    return min(banks,key=lambda k:(cost(rows,[k]*len(rows)),k))

def sequence(rows,banks,start):
    plan=dispatch(banks,start)
    adaptive=path(rows,plan,start)
    static=cost(rows,[start]*len(rows))
    strongest=best(rows,banks)
    hindsight=cost(rows,[strongest]*len(rows))
    current=cost(rows,adaptive)
    lower=sum(min(r['cost'][k] for k in banks) for r in rows)
    changes=sum(a!=b for a,b in zip(adaptive,adaptive[1:]))
    # Exact average over (n-1)! permutations with first task fixed.
    # After the first task, each possible directed edge has prob. 1/(n-1).
    n=len(rows)
    edges=sum(b['cost'][plan[a['choice']]] for a in rows for b in rows[1:] if a['id']!=b['id'])
    expected=rows[0]['cost'][start]+edges/(n-1)
    direct=path(rows,[f'd{i}' for i in range(8)],'d')
    require(lower<=min(current,hindsight)<=static,'bound')
    return dict(static=static,adaptive=current,offline=hindsight,offline_id=strongest,
                lower=lower,switches=changes,expected=expected,
                fraction=(static-current)/static,vs_offline=(hindsight-current)/hindsight,
                order_gain=(expected-current)/static,
                direct=cost(rows,direct),fallback=sum(r['cost']['d'] for r in rows),
                previous=','.join(adaptive))

def summarize(rows,cfg):
    banks=cfg['banks']
    start=cfg['start']
    pairs=[]
    for seed in cfg['seeds']:
        seq=[rows[f's{seed}-{i:02}'] for i in range(12)]
        d=sequence(seq,banks,start)
        perm=sequence([seq[i] for i in order(seed)],banks,start)
        require(perm['static']==d['static'] and perm['expected']==d['expected'],'order control')
        pairs.append(dict(seed=seed,**d,shuffled=perm['adaptive'],shuffled_switches=perm['switches'],
                          shuffled_fraction=perm['fraction']))
    stats={key:dict(mean=mean(xs:=[r[key] for r in pairs]),ci=interval(xs))
           for key in ('fraction','vs_offline','order_gain','shuffled_fraction')}
    totals={k:sum(r[k] for r in pairs) for k in ('static','adaptive','offline','lower','direct','fallback',
                                                 'switches','expected','shuffled')}
    totals['switch_budget_cycles']=(totals['static']-totals['adaptive'])/max(1,totals['switches'])
    return pairs,dict(statistics=stats,totals=totals,plan=dispatch(banks,start),
                      wins=sum(r['fraction']>0 for r in pairs),losses=sum(r['fraction']<0 for r in pairs),
                      ties=sum(r['fraction']==0 for r in pairs))

def extract(run):
    costs={}
    for k,res in run['runs'].items():
        if k=='early':continue
        m='0' if k=='software' else '3' if k[0]!='d' else '1' if k=='d' else '2'
        costs[k]=res[m]['cycles']
    return dict(id=run['key'],choice=run['choice'],race=run['race'],cost=costs)

def resident(rows,cfg):
    keys=['d'+str(i) for i in range(8)]
    require(all(cfg['hardware'][k]['cells']<=2120 for k in keys+['d']),'capacity')
    fixed=min(keys,key=lambda k:(cfg['training'][k],k))
    pairs=[]
    for s in cfg['seeds']:
        seq=[rows[f's{s}-{j:02}'] for j in range(12)]
        used=path(seq,keys,'d')
        static=cost(seq,[fixed]*len(seq))
        current=cost(seq,used)
        offline=min(cost(seq,[k]*len(seq)) for k in keys)
        changes=sum(a!=b for a,b in zip(used,used[1:]))
        expected=seq[0]['cost']['d']+sum(b['cost'][keys[a['choice']]] for a in seq
                 for b in seq[1:] if a['id']!=b['id'])/(len(seq)-1)
        pairs.append(dict(seed=s,static=static,adaptive=current,offline=offline,
                          fraction=(static-current)/static,vs_offline=(offline-current)/offline,
                          expected=expected,order_gain=(expected-current)/static,switches=changes,
                          previous=','.join(used)))
    stats={k:dict(mean=mean(xs:=[p[k] for p in pairs]),ci=interval(xs))
           for k in ['fraction','vs_offline','order_gain']}
    totals={k:sum(p[k] for p in pairs) for k in ['static','adaptive','offline','expected','switches']}
    return pairs,dict(fixed=fixed,statistics=stats,totals=totals)

def ideal_cost(r,keys):
    sw=r['cost']['d']
    value=sw-sum(sw-r['cost'][k] for k in keys)
    require(len(keys)<8 or value==r['cost']['u'],'inconsistent all-resident bound')
    return value
