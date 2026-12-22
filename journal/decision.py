"""Value of knowing WHEN work arrives. Fixed 100,000 extra batches.

A controller must choose the first board before the gap is disclosed,
then learns the entire future for free. The hidden workload is fixed
before a private coin toss. Both scenarios use the same volume. For the
12-batch robustness panel, even the replay images are held fixed.
"""
from fractions import Fraction
import json
import sys
from .compare import HERE,OUT,DATA,NEW,paths,NANO
from .volume import charges
from tools.record import require,sha,save

RESULT = HERE/'decision.json'
DIVERSE = HERE/'diverse/results.json'
STALE = HERE/'stale/results.json'
COUNT = 100000


def conditional(data,g):
    totals = {p:a+COUNT*b[g-1] for p,(a,b) in data.items()}
    p,q = sorted(totals,key=totals.get)[:2]
    require(totals[p]<totals[q],'tied winner')
    other = min((k for k in totals if k[0]!=p[0]),key=totals.get)
    return dict(path=p,runner=q,cost_ns=totals[p],gap_ns=totals[q]-totals[p],
                wrong_start=other,regret_ns=totals[other]-totals[p])


def two_gaps(data):
    a,b = (conditional(data,i) for i in (2,3))
    require([a['path'],b['path']]==['0022','PPPP'],'different decision')
    x,y = a['regret_ns'],b['regret_ns']
    # p is probability of starting with 0; worst expected losses are
    # (1-p)x for gap two and py for gap three, equal at p=x/(x+y).
    prob = Fraction(x,x+y)
    require((1-prob)*x==prob*y,'mixed action')
    return dict(second=a,third=b,p0=str(prob),regret_ns=str(prob*y))


def loads(diverse,stale,case,g,i):
    cell = lambda src: src['cases'][case][str(g)]['batches'][i]
    a,b = cell(diverse),cell(stale)
    require(a['P']-a['W']==a['P_minus_W'],'batch mismatch')
    return {'P':a['P'],'0':a['W0'],str(g):a['W'],
            **{str(h):b[f'W{h}'] for h in range(1,g)}}


def robustness(scenarios):
    # Make no unique-winner assumption for the other prices and clocks.
    counts = {}
    for ref,rows in scenarios.items():
        for b in rows:
            costs = b['costs']
            require(sorted(costs)==paths(),'need all schedules')
            key=[]
            for g in (2,3):
                times = {p:v['total_s']+COUNT*v['extra_us'][g-1]/1e6 for p,v in costs.items()}
                p,q = sorted(times,key=times.get)[:2]
                require(times[q]-times[p]>.00000001,'tie requires exact arithmetic')
                key.append(p)
            label = ' '.join(key)
            tally = counts.setdefault(ref,{})
            tally[label] = tally.get(label,0)+1
    return counts


def compute():
    inputs = [OUT,DATA,DIVERSE,STALE]
    model,runs,diverse,stale = (json.loads(f.read_bytes()) for f in inputs)
    result = {}
    gains = {}
    for name,c in runs['cases'].items():
        gains[name] = [c['runs'][f'w-{g}-{g-1}-1'][0]['rounds'][0]['search']-
                       c['runs'][f'w-{g}-{g}-1'][0]['rounds'][0]['search'] for g in (1,2,3)]
        require(gains[name]==[66662]*3,'paired search result')
    for name in NEW:
        scenarios = model['cases'][name]['scenarios']
        base = [charges(r) for r in scenarios['cold']]
        study = []
        for i in range(12):
            x,y = (loads(diverse,stale,name,g,i) for g in (2,3))
            study.append([two_gaps({p:(a,(b[0],40*x[p[2]],40*y[p[3]]))
                                    for p,(a,b) in c.items()}) for c in base])
        result[name] = dict(original=[two_gaps(c) for c in base],matched=study,
                            sensitivity=robustness(scenarios))
    return dict(cases=result,sources={str(f):sha(f) for f in inputs},savings=gains)


if __name__=='__main__':
    obj = compute()
    if sys.argv[1:]==['--write']:
        save(RESULT,obj)
    else:
        require(len(sys.argv)==1 and json.loads(RESULT.read_bytes())==obj,'wrong regret')
    for name,r in obj['cases'].items():
        for group in [r['original'],sum(r['matched'],[])]:
            print(name,len(group),[min(x[g]['gap_ns'] for x in group) for g in ('second','third')],
                  float(min(Fraction(x['regret_ns']) for x in group))/NANO)
        print(r['sensitivity'])
