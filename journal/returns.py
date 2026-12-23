"""Exact first-action ranges. See RETURN.md for the proof and scope.

Costs are integer nanoseconds. Only the initial commitment is made blind.
A positive margin means starting the first build now is faster.
"""
from fractions import Fraction
from itertools import combinations, product
from pathlib import Path
import json
import sys

from .lookahead import check as model
from tools.record import require, save, sha

OUT = Path('journal/returns.json')
TAIL, X = 1_000_000, 50_000
INFINITE = None  # no temporary switches at all
FEE = 172164*100 + 8193*40
PER_GAP = 2  # P starts installed. Only gaps 2 and 3 can benefit.
DEVICES = Path('journal/device/results.json')


def credit(old, new, build):
    """Maximum service time hidden by a build, in units of new-device time."""
    require(old >= new > 0 and build >= 0, 'invalid rates')
    count, rem = divmod(build, old)
    return count*new + max(0, new + rem - old)


def service(n, old, new, build):
    require(n >= 0, 'negative queue')
    if not build:
        return n*min(old, new)
    return max(0, n*new - credit(old, new, build))


def first_positive(f):
    lo, hi = 0, 1
    require(f(0) < 0, 'expected negative starting margin')
    while f(hi) <= 0:
        hi *= 2
        require(hi < 1 << 50, 'no crossing')
    while hi > lo + 1:
        mid = (lo+hi)//2
        if f(mid) > 0:
            hi = mid
        else:
            lo = mid
    require(f(lo) <= 0 < f(hi), 'threshold')
    return hi


class Panel:
    def __init__(self, key, changes):
        self.key = key
        self.r = {(g,h):v for (reader,g,h),v in model.RATE.items() if reader == key[0]}
        self.b = {g:model.BUILD[key,str(g)] for g in (1,2,3)}
        self.base = {p:cost + 40*changes[key[0],p] for p,cost in model.BASE[key].items()
                     if p.startswith('P')}
        require(len(self.base)==13 and model.SIZE[key,'P']==172164, 'scope')
        self.check_suffixes()

    def check_suffixes(self):
        r, f = self.r, self.base
        # Exclude production prices for these inequalities. Switching
        # from stale wiring to P is already paid in the fixed part.
        fixed = {p:c-sum(self.b[g] for g in (1,2,3) if p[g]==str(g))
                 for p,c in f.items()}
        for g in (1,2,3):
            require(r[g,'P'] > r[g,str(g)] > 0, 'new circuit is slower')
            for i in range(g):
                require(r[g,str(i)] > r[g,'P'], 'stale ordering')
        for p,q in [('P111','P1PP'),('P11P','P1PP'),('P113','P1P3'),
                    ('PP22','PP2P'),('P122','P12P'),
                    ('PP2P','PPPP'),('PP23','PPP3')]:
            require(fixed[p] > fixed[q], 'fixed cost ordering '+p)
        offsets = {}
        for d in 'P2':
            values = {fixed['PP'+d+s]-fixed['P1'+d+s] for s in 'P3'}
            require(len(values)==1, 'third decision interaction')
            offsets[d] = values.pop()
        self.a, self.c = offsets['P'], offsets['2']
        self.delta = credit(r[2,'P'],r[2,'2'],self.b[2])-credit(r[2,'1'],r[2,'2'],self.b[2])
        require(self.delta > FEE > 0, 'no useful temporary return')

    def direct(self, path, q, budget, h=0):
        """Enumerate the legal subsets of temporary returns, charging each."""
        require(len(q)==3 and all(type(n) is int and n>=0 for n in q), 'demand')
        require(budget in (0,1,2) and h>=0 and path in self.base, 'scope')
        total = self.base[path]
        options = []
        for g,n in enumerate(q,1):
            old, new = path[g-1:g+1]
            build = self.b[g] if new == str(g) else 0
            v = self.r[g,new]
            # Existing two-integer split solver, separate from credit().
            inc = model.extra(n,self.r[g,old],v,build,'overlap')[0]
            total += inc
            if build and old != 'P':
                staged = model.extra(n,self.r[g,'P'],v,build,'overlap')[0]
                options.append(staged + FEE + h - inc)
        return total + min(sum(sub) for i in range(budget+1)
                           for sub in combinations(options,i))

    def race(self, q, budget, h=0):
        costs = {p:self.direct(p,q,budget,h) for p in self.base}
        (w,wait),(b,buy) = [min((v,p) for p,v in costs.items() if p[1]==act) for act in 'P1']
        return dict(margin_ns=w-b, wait=wait, build=buy,
                    winners=sorted(p for p,v in costs.items() if v==min(w,b)))

    def ends(self, x, h=0):
        """Exact attainable endpoints. Order is all later work late, then early."""
        require(h is INFINITE or h>=0, 'negative price')
        u,v = self.r[1,'P'], self.r[1,'1']
        d = x*u - self.b[1] - service(x,u,v,self.b[1])
        penalty = self.delta if h is INFINITE else min(self.delta,FEE+h)
        return d+self.a, d+self.c-penalty

    def shared_ends(self, x, h=0):
        """At most one temporary return over the entire schedule."""
        late, early = self.ends(x, h)
        split = self.ends(x, INFINITE)[1]
        return min(late, split), max(late, early)

    def shared_certificate(self):
        q = X, TAIL//2, TAIL//2
        gaps = {}
        for g in (2, 3):
            u, w, v = (self.r[g,k] for k in ('P',str(g-1),str(g)))
            require(q[g-1]*u > self.b[g], 'insufficient work for full credit')
            gaps[g] = credit(u,v,self.b[g])-credit(w,v,self.b[g])
        require(gaps[3] > gaps[2] == self.delta, 'third gap must be more valuable')
        # Compare the winner with NO temporary service to each rival with
        # the cheapest possible return. The margin survives any surcharge.
        slack = min(self.direct(p,q,1)-self.direct(w,q,0)
                    for w in ('PP23','P123') for p in self.base
                    if p[1]==w[1] and p!=w)
        require(slack>0, 'split witness changes path')
        for h in (0, 33_400, self.delta-FEE, gaps[3]-FEE, gaps[3]):
            row = self.race(q,1,h)
            require(row['margin_ns']==self.ends(X,INFINITE)[1], 'split endpoint')
        return dict(delta3_ns=gaps[3], slack_ns=slack)

    def report(self):
        late, early = self.ends(X)
        # At y=0 the second build cannot beat P for either starting action.
        # At y=TAIL,z=0 verify all 13 paths even with the most expensive
        # return (disabled). Both classes end on P, avoiding any third charge.
        for budget,h in [(0,INFINITE),(PER_GAP,0),(PER_GAP,self.delta-FEE)]:
            for q,pair,val in zip([(X,0,TAIL),(X,TAIL,0)],
                    [('PPP3','P1P3'),('PP2P','P12P')],self.ends(X,h),strict=True):
                row = self.race(q,budget,h or 0)
                require((row['wait'],row['build'])==pair and row['margin_ns']==val, 'tail')
        require(TAIL*self.r[2,'P'] > self.b[2], 'short witness')
        k = first_positive(lambda x:self.ends(x)[0])
        require(self.ends(k-1)[0]<0, 'integer tie on late workload')
        below, above = self.ends(k-1)[1], self.ends(k)[1]
        require(above < self.delta-FEE and 0 < early < self.delta-FEE, 'fee limit')
        limits = {}
        for label,h in [('without',INFINITE),('each_gap',0),('proxy',33_400)]:
            x = first_positive(lambda n:min(self.ends(n,h)))
            limits[label] = dict(first=x, before_ns=min(self.ends(x-1,h)),
                                 after_ns=min(self.ends(x,h)))
        k1 = first_positive(lambda n:self.shared_ends(n)[0])
        require(k1==limits['without']['first'], 'shared threshold')
        limits['shared'] = dict(first=k1, before_ns=self.shared_ends(k1-1)[0],
                                after_ns=self.shared_ends(k1)[0])
        budget = [self.race((X,y,200_000-y),1) for y in (200_000,100_000)]
        require([s['winners'] for s in budget]==[['P12P'],['PP23']], 'one return per job')
        # Exact minimax loss with first action randomized before later queues
        # are known and the optimal continuation free to use that information.
        lo, hi = sorted(self.ends(X,INFINITE))
        require(lo < 0 < hi, 'no conflict in no-return witness')
        return dict(shared=self.shared_certificate(),a=self.a,c=self.c,delta_ns=self.delta,late_ns=late,early_ns=early,
                    without_ns=[hi,lo], first_late=k, fee_interval_ns=[below,above],
                    cutoffs=limits, limited=budget, regret_ns=str(Fraction(-lo*hi,hi-lo)),
                    build_probability=str(Fraction(hi,hi-lo)))


def price_challenge(changes):
    """Chosen tiny perturbations, no claim about the distribution of prices."""
    cases = []
    for x, offset, ticks, expected in [
        (13292, -412, dict.fromkeys(changes,0), [130,-130]),
        (13293, 11288, changes, [-130,130]),
    ]:
        p = Panel('B1',ticks)
        # Every plan that builds now pays this production charge once.
        # Preserve its transfer and RAM charges and reoptimize the split.
        p.b[1] += offset
        for route in p.base:
            if route[1]=='1':
                p.base[route] += offset
        pair = [p.race(q,PER_GAP,26780)['margin_ns']
                for q in [(x,0,TAIL),(x,TAIL,0)]]
        require(pair==expected, 'perturbed price')
        cases.append(dict(batches=x, offset_ns=offset, margins_ns=pair))
    return cases


def collect():
    device = json.loads(DEVICES.read_bytes())['cases']
    # A proxy from a NORMAL launch. No timing of a temporary controller.
    offsets = {row['rounds'][0]['begin']-8193 for name in ('pen_optical','pen_semeion')
               for g in (1,2,3) for row in device[name]['runs'][f's-{g}-1']}
    require(offsets=={835}, 'ordinary launch cost')
    programs = model.changes()
    records = {}
    for label,changes in [('original',dict.fromkeys(programs,0)), ('longer',programs)]:
        for key in model.CASES:
            records[label+'_'+key] = Panel(key,changes).report()
    rows = list(records.values())
    low = max(r['fee_interval_ns'][0] for r in rows)
    high = min(r['fee_interval_ns'][1] for r in rows)
    require(low < 33400 < high, 'proxy outside no-reversal range')
    totals = {k:max(r['cutoffs'][k]['first'] for r in rows)
              for k in ['without','shared','each_gap','proxy']}
    loss = [Fraction(r['regret_ns']) for r in rows]
    summary = dict(guaranteed_build_from=totals,
                   shared_slack_ns=min(r['shared']['slack_ns'] for r in rows), fee_interval_ns=[low,high],
                   ordinary_return_ns=min(r['late_ns'] for r in rows),
                   surcharge_tie_ns=min(r['early_ns'] for r in rows),
                   split_wait_ns=min(-r['limited'][1]['margin_ns'] for r in rows),
                   burst_build_ns=min(r['limited'][0]['margin_ns'] for r in rows),
                   without_regret_ns=[str(min(loss)),str(max(loss))])
    sources = [DEVICES, model.SOURCE, Path('journal/longer/results.json'),
               Path('journal/lookahead/check.py')]
    return dict(summary=summary, records=records, challenge=price_challenge(programs), sources={str(p):sha(p) for p in sources})


if __name__=='__main__':
    data = collect()
    if sys.argv[1:]==['--write']:
        save(OUT,data)
    else:
        require(len(sys.argv)==1 and json.loads(OUT.read_bytes())==data,'return evidence drift')
    print(json.dumps(data['summary'],indent=2))
