"""No test-based layout selection. Development estimates anchored by actual guest replay."""
from .metrics import service,sequence,mean,summarize,extract,cost,dispatch
from .units import require
from .sweep import D

def predict(anchor,k):
    d=service(k)
    return anchor['cycles']-anchor['waits']+8*sum(d)+88*sum(d[i] for i in anchor['race'])

def training_costs(runs,keys):
    totals={k:0 for k in keys}
    for run in runs:
        data=extract(run)
        ref=dict(**run['runs']['s2']['3'],race=data['race'])
        for k in keys:
            if k in D:
                amount=data['cost'][k]
            else:
                amount=predict(ref,k)
                require(amount==data['cost'].get(k,amount),'development prediction error')
            totals[k]+=amount
    return totals

def policy(hardware,totals,limit):
    legal=sorted(k for k,x in hardware.items() if x['cells']<=limit)
    if not legal:return None
    start=min(legal,key=lambda k:(totals[k],k))
    banks=[k for k in legal if k not in D]
    # Online policy acts only once a time-shared bank exists. Otherwise keep the static design.
    if start not in banks:banks=[start]
    return dict(start=start,banks=banks,legal=legal)

def intervals(cfg):
    start=None
    for b in range(2000,2401):
        p=policy(cfg['hardware'],cfg['training'],b)
        if b==2000 or p!=prev:
            if start is not None:yield start,b-1,prev
            start=b;prev=p
    yield start,2400,prev

def sweep(rows,cfg):
    out=[]
    tasks=[[rows[f's{s}-{i:02}'] for i in range(12)] for s in cfg['seeds']]
    for a,b,p in intervals(cfg):
        row=dict(low=a,high=b)
        if p is None:
            out.append(dict(**row,start='none'))
            continue
        decisions=[sequence(xs,p['banks'],p['start']) for xs in tasks]
        # Include every measured fixed alternative within budget in the oracle.
        offline=[min(sum(x['cost'][k] for x in xs) for k in p['legal']) for xs in tasks]
        fixed=sum(d['static'] for d in decisions)
        adaptive=sum(d['adaptive'] for d in decisions)
        n=sum(d['switches'] for d in decisions)
        out.append(dict(**row,start=p['start'],choices=len(p['banks']),fixed=fixed,adaptive=adaptive,
                        hindsight=sum(offline),switches=n,mean=mean(d['fraction'] for d in decisions),
                        budget_cycles=(fixed-adaptive)/n if n else None))
    return out
