"""Regenerate the tables from verified per-trial artifacts."""
import csv,statistics,json,sys
from itertools import combinations
from .audit import analyze,ROOT,Path,frozen
from .units import require,save
from .metrics import mean,interval,resident,ideal_cost,summarize
from .sweep import D,ALL
from .frontier import sweep

def table(file,rows):
    names=list(dict.fromkeys(k for r in rows for k in r))
    with file.open('w') as f:
        w=csv.DictWriter(f,names,lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def denoise(rows):
    return dict(n=len(rows),bits=len(rows)*96*32,
        **{k:sum(r[k] for r in rows) for k in ('raw','race_loss','short_loss','full_loss',
            'bypass_loss','switched','miss','worse','regret','early')},
        standard=sum(r['cost']['u'] for r in rows),
        quicker_better=sum(r['short_loss']<r['race_loss'] for r in rows),
        quick_worse=sum(r['short_loss']>r['race_loss'] for r in rows),
        faster=sum(r['early']<r['cost']['u'] for r in rows))

def steps(rows,cfg):
    events=[]
    for s in cfg['seeds']:
        xs=[rows[f's{s}-{j:02}'] for j in range(12)]
        for j,(a,b) in enumerate(zip(xs,xs[1:]),1):
            k='d'+str(a['choice'])
            active=b['cost'][k]
            ref=b['cost']['d']
            events.append(dict(seed=s,batch=j,prior=a['choice'],winner=b['choice'],
                distinct=a['choice']!=b['choice'],reaches_final=a['choice'] in b['race'],
                fallback=ref,enabled=active,saved=ref-active,retirements=96 if a['choice'] in b['race'] else 8))
    for e in events:require(e['saved']==e['retirements']*40,'wrong single-op savings')
    return events

def aggregate(events):
    return dict(n=len(events),different=len({e['seed'] for e in events}),
                on=sum(e['enabled'] for e in events),off=sum(e['fallback'] for e in events),
                finalists=sum(e['reaches_final'] for e in events),saved=sum(e['saved'] for e in events))

def alternatives(rows,cfg,pairs):
    primary=[rows[f's{s}-{j:02}'] for s in cfg['seeds'] for j in range(12)]
    d=sorted(D[1:],key=lambda k:(cfg['training'][k],k))
    output=[]
    for n in range(1,9):
        keyed=d[:n]
        chosen=sum(ideal_cost(r,keyed) for r in primary)
        best=0
        for seed in cfg['seeds']:
            scores=[rows[f's{seed}-{j:02}'] for j in range(12)]
            total=sum(r['cost']['d'] for r in scores)
            gain=sorted((total-sum(r['cost'][k] for r in scores) for k in d),reverse=True)
            best+=total-sum(gain[:n])
        output.append(dict(slots=n,keys=','.join(keyed),fixed=chosen,hindsight=best,
                           adaptive=sum(p['adaptive'] for p in pairs)))
    return output

def compute(data,routes,ledger,cfg,dest):
    dest.mkdir(parents=True,exist_ok=True)
    syn=[v for k,v in data.items() if k.startswith('s')]
    uci=[v for k,v in data.items() if k.startswith('uci')]
    require(len(syn)==384 and len(uci)==36,'study populations')
    primary,stat=summarize(data,cfg)
    pairs,res=resident(data,cfg)
    events=steps(data,cfg)
    covers=alternatives(data,cfg,pairs)
    hardware=cfg['hardware']
    scores=[]
    for k in cfg['cores']:
        scores.append(dict(kind=k,**hardware[k],total=sum(x['cost'][k] for x in syn),
            dev=cfg['training'][k],routed_us=sum(x['cost'][k]/hardware[k]['mhz'] for x in syn)))
    for p in pairs:
        schedule=p['previous'].split(',')
        ratio=lambda j,k:data[f"s{p['seed']}-{j:02}"]['cost'][k]/hardware[k]['mhz']
        p['frequency_us']=sum(ratio(j,k) for j,k in enumerate(schedule))
        p['fixed_us']=sum(ratio(j,res['fixed']) for j in range(12))
        p['cold_cost']=data[f"s{p['seed']}-00"]['cost']['d']
    changed=[e for e in events if e['distinct']]
    repeated=[e for e in events if not e['distinct']]
    frontier=sweep(data,cfg)
    stats=dict(primary=stat,resident=res,distinct=aggregate(changed),repeated=aggregate(repeated),
               synthetic=denoise(syn),uci=denoise(uci),ledger=ledger,
               frequency_us=sum(p['frequency_us'] for p in pairs),fixed_us=sum(p['fixed_us'] for p in pairs),
               software4=sum(r['cost']['software'] for r in syn),software8=sum(r['sw8'] for r in syn),
               single_wins=sum(p['fraction']>0 for p in pairs),
               single_losses=sum(p['fraction']<0 for p in pairs),
               single_ties=sum(p['fraction']==0 for p in pairs))
    total=res['totals']
    stats['delay_cycles']=(total['static']-total['adaptive'])/total['switches']
    stats['delay_us']=stats['delay_cycles']/25
    stats['net_cycles']={str(us):total['static']-total['adaptive']-us*25*total['switches'] for us in (0,1,10,100,1000,10000)}
    for name,items in [('work',scores),('primary',primary),('resident',pairs),('transitions',events),
                       ('covers',covers),('capacity',frontier),('placement',routes)]:
        table(dest/(name+'.csv'),items)
    records=[]
    for v in data.values():
        row=v.copy()
        row.update(row.pop('cost'))
        row['race']=','.join(map(str,row['race']))
        records.append(row)
    table(dest/'trials.csv',records)
    save(dest/'results.json',stats)
    return stats

if __name__=='__main__':
    data,routes,ledger=analyze()
    result=compute(data,routes,ledger,frozen()['cfg'],Path('drift/tables'))
    print(result['primary']['statistics']['fraction'],result['resident']['statistics']['fraction'],ledger)
