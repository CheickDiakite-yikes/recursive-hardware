"""Combine measured continuous runs. Costs in ns, guest rates are fractions.

A path letter is the processor used for the whole round, not the mask of
selected rules. P = programmable, digit h = the first h choices wired.
Only the current prefix can be newly wired. The initial processor can
stay in place or a cached programmable image can be loaded again.
"""
from fractions import Fraction
from itertools import groupby
import json
from math import ceil, floor
from pathlib import Path
import sys

from tools.record import require, save, sha

HERE = Path('journal')
DATA = HERE/'device/results.json'
PRICES = HERE/'prices/results.json'
OUT = HERE/'comparison.json'
WIRED = Path('edgepulse/results.json')
PROG = Path('edgepulse/comparison.json')
NANO = 10**9
LOAD = 8193
GAPS = {'uniform':(1,2,3), 'first':(1,), 'second':(2,), 'third':(3,)}
NEW = ['pen_optical','pen_semeion']


def paths():
    cur = ['0','P']
    for g in range(1,4):
        cur = [p+i for p in cur for i in sorted({p[-1],str(g),'P'})]
    return sorted(cur)


def early(p):
    return any(c in '123' for c in p)


def pieces(p):
    g = 0
    for h,run in groupby(p):
        span = len(list(run))
        key = f's-{g}-{span}' if h=='P' else f'w-{g}-{g}-{span}'
        require(h=='P' or int(h)==g,'not a current installation')
        yield h,key
        g += span


def schedules(row):
    """Identify inputs to each bill and verify all uniform increments."""
    require(not row['mismatches'],'nonconstant step, see protocol before projection')
    out = {}
    for p in paths():
        parts = list(pieces(p))
        costs = {}
        for h,k in parts:
            seq = row['runs'][k]
            require(len(seq)==3 and all(r['ticks']>LOAD for r in seq),'interval length')
            costs[h] = costs.get(h,0)+seq[0]['ticks']
        rates = [row['slopes'][f's-{g}-1' if h=='P' else f'w-{g}-{h}-1']
                 for g,h in enumerate(p) if g]
        require(len(rates)==3 and min(rates)>0,'rates')
        for n in (1,2):
            require(sum(costs.values())+n*sum(rates)==
                    sum(row['runs'][k][n]['ticks'] for _,k in parts),'wrong extrapolation')
        out[p] = dict(intervals=[k for _,k in parts], loads=''.join(h for h,k in parts),
                      ticks=costs, extra=rates)
    require(len(out)==34 and sum('P' not in p for p in out)==8,'schedule census')
    return out


def at(lines,x):
    values = {p:a+b*x for p,(a,b) in lines.items()}
    cost = min(values.values())
    return sorted(p for p,v in values.items() if v==cost)


def envelope(lines):
    """For each line, intersect its integer half-spaces against every rival.

    Report inclusive intervals. Two winners can share a boundary. A one-
    integer tie is a result. No assumption that early builds stay cheapest.
    """
    result = []
    for p,(a,b) in lines.items():
        lo,hi = 0,None
        for c,d in lines.values():
            if b==d:
                if a>c:
                    hi = -1
                    break
            elif b<d:
                lo = max(lo,ceil(Fraction(a-c,d-b)))
            else:
                cut = floor(Fraction(c-a,b-d))
                hi = min(cut,hi) if hi is not None else cut
        if hi is not None and hi<lo:
            continue
        require(p in at(lines,lo) and (lo==0 or p not in at(lines,lo-1)), 'start boundary')
        if hi is not None:
            require(p in at(lines,hi) and p not in at(lines,hi+1),'end boundary')
        else:
            require(b==min(v[1] for v in lines.values()),'infinite tail')
        result.append((lo,p,hi))
    result.sort()
    reach = -1
    for lo,p,hi in result:
        require(lo<=reach+1,'missing envelope segment')
        reach = max(reach,hi if hi is not None else float('inf'))
    require(reach==float('inf'),'missing tail')
    return [dict(first=i,last=j,path=p) for i,p,j in result]


def charge(job,firmware,prices,boards,rate,ready):
    """Return exact rational ns (host times rounded once per file to 1 ns)."""
    loads = job['loads']
    build = sum(prices[h] for h in sorted(set(loads))
                if not (ready and (h==loads[0] or (ready=='both' and h=='P'))))
    volume = sum(boards[h]['bytes'] for h in loads[int(bool(ready)):])
    transfer = 0 if rate is None else Fraction(volume*1000,rate)
    work = sum(Fraction(t*NANO,boards[h]['hz']) for h,t in job['ticks'].items())
    extra = [Fraction(t*NANO,boards[h]['hz']) for h,t in zip(job['path'][1:],job['extra'],strict=True)]
    # Break out initial RAM time once. Later launches remain inside work.
    b = boards[loads[0]]
    startup = firmware+Fraction(LOAD*NANO,b['hz'])
    if not ready:
        startup += prices[loads[0]]+(0 if rate is None else Fraction(b['bytes']*1000,rate))
    return firmware+build+transfer+work,extra,build,volume,work,transfer,startup


def tariff(costs,terminal,full):
    # Evaluate a large set of scenarios without rounding during comparisons.
    minimum = min(v[0] for v in costs.values())
    best = sorted(p for p,v in costs.items() if v[0]==minimum)
    early_min = min(v[0] for p,v in costs.items() if early(p))
    first = sorted(p for p,v in costs.items() if early(p) and v[0]==early_min)
    curves,thresholds = {},{}
    for label,gaps in GAPS.items():
        lines = {p:(v[0],sum(v[1][g-1] for g in gaps)) for p,v in costs.items()}
        env = envelope(lines)
        curves[label] = env
        thresholds[label] = next((r['first'] for r in env if early(r['path'])),None)
    keys = costs if full else sorted({'PPPP','0123','0000',*best,*first})
    ledger = {}
    for p in keys:
        total,marg,build,count,run,xfer,start = costs[p]
        ledger[p] = dict(total_s=float(total/NANO), builds_s=build/NANO, transfer_bytes=count,
                         startup_s=float(start/NANO), after_start_s=float((total-start)/NANO),
                         transfer_s=float(xfer/NANO), execution_s=float(run/NANO),
                         extra_us=[float(x/1000) for x in marg], with_final_s=float((total+terminal)/NANO))
    return dict(winner=best, best_early=first, premium_s=float((early_min-minimum)/NANO),
                final_s=float(terminal/NANO), costs=ledger, first_early=thresholds, curves=curves)


def calculate(name,row,firmware,passes,wired,programmable):
    plans = schedules(row)
    for key,value in plans.items():
        value['path'] = key
    report = dict(plans=plans,history=row['history'],scenarios={})
    if name=='zero':
        return report
    keys = {str(i):f'wired-{x:02x}' for i,x in enumerate(row['history'])}
    keys['P'] = 'serial'
    def price(block,seed=7,clock=False,rate=10,ready=False,full=False,elapsed=False):
        boards = {}
        costs = {}
        for i,key in keys.items():
            route = (programmable if i=='P' else wired[key]['routes'])[[7,19,41].index(seed)]
            require(route['seed']==seed and route['mhz']>=25 and
                    route['TRELLIS_COMB']<=2400 and route['TRELLIS_FF']<=650 and
                    route['DP16KD']<=16 and not route['MULT18X18D'] and not route['ALU54B'],
                    'invalid route')
            if seed==7 and i!='4':
                require(route['bit']==block['boards'][key]['bit'],'bitstream mismatch')
            hz = round(route['mhz']*1e6) if clock else 25000000
            size = (programmable if i=='P' else wired[key]['routes'])[0]['bytes']
            boards[i] = dict(bytes=size,hz=hz)
            # Fix the price vector across clock scenarios to isolate clock sensitivity.
            if i=='4':
                seconds = wired[key]['cost_s'][0]
            elif elapsed:
                seconds = block['boards'][key]['elapsed_s']
            else:
                seconds = block['seconds'][key]
            costs[i] = round(NANO*seconds)
        terminal = (costs['4']+Fraction(LOAD*NANO,boards['4']['hz'])+
                    (0 if rate is None else Fraction(boards['4']['bytes']*1000,rate)))
        bills = {p:charge(job,firmware,costs,boards,rate,ready) for p,job in plans.items()}
        return tariff(bills,terminal,full)
    scenarios = {'cold':{'full':True},'ready':{'ready':'both'}, 'initial':{'ready':True},
                 'elapsed':{'elapsed':True}, 'slow':{'rate':1},'fast':{'rate':100},'instant':{'rate':None}}
    for seed in (7,19,41):
        scenarios[f'clock{seed}'] = dict(seed=seed,clock=True)
    for key,settings in scenarios.items():
        if key!='cold' and name not in NEW:
            continue
        report['scenarios'][key] = [price(b,**settings) for b in passes]
    return report


def collect():
    files = (HERE/'PLAN.md',DATA,PRICES,WIRED,PROG)
    data,prices,wired,prog = [json.loads(f.read_bytes()) for f in files[1:]]
    require(set(data['cases'])=={*NEW,'zero','optical','semeion'},'cases')
    require(prices['seed']==7 and len(prices['passes'])==5,'missing build blocks')
    firmware = round(data['firmware_s']*NANO)
    results = {}
    for name,row in data['cases'].items():
        require(row['history']==wired['data'][row['case']]['history'],'rule change')
        results[name] = calculate(name,row,firmware,prices['passes'],wired['boards'],prog['serial_board'])
    return dict(sources={str(f):sha(f) for f in files},firmware_ns=firmware,cases=results)


def show(results):
    for name in NEW:
        print(name)
        for key,rows in results['cases'][name]['scenarios'].items():
            print(key, ' '.join(r['winner'][0] for r in rows),
                  [r['first_early']['uniform'] for r in rows])
        for r in results['cases'][name]['scenarios']['cold']:
            print([round(r['costs'][p]['total_s'],5) for p in ('0000','PPPP','0123',r['best_early'][0])],
                  r['best_early'],r['first_early'],[i['path'] for i in r['curves']['uniform']])


if __name__=='__main__':
    output = collect()
    if sys.argv[1:]==['--write']:
        save(OUT,output)
    else:
        require(len(sys.argv)==1 and json.loads(OUT.read_bytes())==output,'reprice mismatch')
    show(output)
