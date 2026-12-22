"""Which effects require a more expensive third build? Exploratory analysis."""
from fractions import Fraction as F
from itertools import product
import json
from statistics import median
import sys

from tools.record import save, require, sha
from .compare import PRICES, HERE, NANO
from .lookahead import check as model

OUTPUT = HERE/'mechanism.json'
BOUNDS = (5*NANO,32*NANO)


def segment(k,p,q,prices,delta,overlap):
    """Bound all split costs by the continuous optimum plus rounding.

    Every busy gap lasts long enough to cover the largest allowed build.
    Price includes file transfer and launch, also for a return to P.
    """
    base = model.BASE[k][p]+40*delta[k[0],p]
    slack = 0
    for g,n in enumerate(q,1):
        v = model.RATE[k[0],g,p[g]]
        base += n*v
        if p[g]!=str(g):
            continue
        cost = prices[g-1]
        base += cost-model.BUILD[k,p[g]]
        if n:
            u = model.RATE[k[0],g,p[g-1]]
            require(u >= v and n*u>=max(BOUNDS), 'split outside proof')
            base -= F(overlap*cost*v,u)
            # The better rounding costs at most v(1-v/u) relative to
            # the relaxed minimum, independently in every busy gap.
            slack += F(v*(u-v),u)
    return base, base+slack


def certificate(q,target,delta):
    # Each difference is separately affine in overlap and each price.
    # This includes shared prices when rival and target buy the same file.
    action, all_paths = [], []
    for k in ('A1','B1'):
        for prices in product(BOUNDS, repeat=3):
            for a in (F(199,200),F(1)):
                costs = {p:segment(k,p,q,prices,delta,a) for p in model.BASE[k]}
                if a==1:
                    for p,(lo,hi) in costs.items():
                        exact = model.score(k,p,q,prices=prices,shift=delta)[0]
                        require(lo<=exact<=hi, 'rounding envelope')
                for p,(lo,_) in costs.items():
                    if p!=target:
                        gap = lo-costs[target][1]
                        all_paths.append(gap)
                        if p[1]!=target[1]:
                            action.append(gap)
    require(min(all_paths)>0 and min(action)>100_000_000, 'price stress')
    return dict(all_ns=min(all_paths)//1, first_action_ns=min(action)//1)


def collect():
    later = model.changes()
    zero = dict.fromkeys(later,0)
    stress = {p:[certificate(q,p,shift) for shift in (zero,later)] for q,p in model.TESTS}
    # Change one build price at a time. Keep all other components fixed.
    controls = {}
    for mode,n in [('serial',250000),('overlap',17000)]:
        for tag,expected in [('observed',['PP2P','PPPP']),('both_low',['PP2P','PPP3']),
                             ('both_high',['PPPP','PPPP'])]:
            leads = []
            for k in model.CASES:
                b,c,d = [model.BUILD[k,h] for h in '123']
                prices = {'observed':(b,c,d), 'both_low':(b,c,c), 'both_high':(b,d,d)}[tag]
                for shift in (zero,later):
                    for q,win in zip([(0,n,0),(0,0,n)],expected,strict=True):
                        rank = model.rank(k,q,mode,prices=prices,shift=shift)
                        require(rank[0][1]==win and rank[0][0]<rank[1][0],'control changed')
                        leads.append(rank[1][0]-rank[0][0])
            controls[mode+'_'+tag] = dict(winners=expected,min_ns=min(leads))
    prices = json.loads(PRICES.read_bytes())
    builds = {}
    for h in prices['passes'][0]['seconds']:
        times = [b['seconds'][h] for b in prices['passes']]
        synthesis = [b['boards'][h]['stages_s']['synth'] for b in prices['passes']]
        archived = prices['archived_routes'][h]
        require([a['seed'] for a in archived]==[7,19,41],'placement seeds')
        builds[h] = dict(low=min(times),high=max(times),median=median(times),
                         synth_median=median(synthesis),old=[a['seconds'] for a in archived])
    for x,y in [('wired-06','wired-07'),('wired-09','wired-29')]:
        require(max(builds[x]['old'])<10 and min(builds[y]['old'])>15.5, 'archive price reversal')
    return dict(builds=builds, controls=controls, stress=stress, sources={str(f):sha(f) for f in
                [PRICES,HERE/'longer/results.json',model.SOURCE,HERE/'lookahead/check.py']})


if __name__=='__main__':
    report = collect()
    if sys.argv[1:]==['--write']:
        save(OUTPUT,report)
    else:
        require(len(sys.argv)==1 and json.loads(OUTPUT.read_bytes())==report,'price control drift')
    print(report['stress'],report['controls'])
