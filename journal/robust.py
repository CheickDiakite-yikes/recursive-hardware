"""Sufficient conditions for an upgrade reversal with both initial images ready.

The proof uses a continuum of concurrency fractions. No floating point
threshold or sampling of that interval is required. All costs here are ns.
"""
from fractions import Fraction as Q
import json
from math import ceil, floor
import sys

from tools.record import require, save, sha
from . import intervals
from .compare import HERE, NEW, OUT, DATA, PRICES, NANO, paths
from .volume import charges
from .decision import DIVERSE, STALE, loads

LONG = HERE/'longer/results.json'
REPORT = HERE/'robust.json'
P = 'PPPP'
FILES = (OUT, DATA, PRICES, DIVERSE, STALE, LONG)
LO, HI = 740000, 850000
SMALL, LARGE = 46000, 50000
CHEAP, EXPENSIVE = 10*NANO, 15500000000
ALLOWANCE = 80000000
IO = 100000
GUARANTEE = 30000000


def band(alpha):
    require(0 <= alpha <= 1, 'invalid overlap')
    return 230000-213500*alpha, 300000-282500*alpha


def guarantee(alpha):
    """Affine lower bounds on improvements over P (2) and by P (3).

    In gap two let P finish the first batch that fully uses the
    overlap if needed. Even with varying per-batch rates this loses at
    most alpha*B/LO + 1 batches of savings. In gap three an old device
    can hide at most min(alpha*B, m*HI) of P's work, then save at most
    (N-m)*LARGE. The relaxed maximum occurs at m=alpha*B/HI.
    """
    low, high = band(alpha)
    used = Q(alpha*CHEAP, LO)+1
    require(low >= used and high-low >= 1000, 'range too narrow')
    gain = (low-used)*SMALL - (1-alpha)*CHEAP - ALLOWANCE
    penalty = (1-alpha)*EXPENSIVE + (Q(alpha*EXPENSIVE, HI)-high)*LARGE
    require(min(gain, penalty) > GUARANTEE, 'insufficient margin')
    return [floor(gain), floor(penalty)]


def validate_prices(base, b2, b3):
    require(sorted(base)==paths() and 0 < b2 <= CHEAP and b3 >= EXPENSIVE, 'build limits')
    deltas = {p:a-base[P][0] for p,(a,_) in base.items() if p != P}
    other = min(deltas.values())
    extra2 = deltas['PP2P']-b2
    extra3 = min(v-b3 for p,v in deltas.items() if p[3]=='3')
    require(other > GUARANTEE and extra2 <= ALLOWANCE and extra3 >= 0, 'premium limits')
    return other, extra2, extra3


def validate_rates(data, g):
    require(set(data)=={'P', *map(str, range(g+1))}, 'missing rate')
    u = 40*data[P[0]]
    v = 40*data[str(g)]
    require(LO <= u <= HI-IO, 'rate or IO limit')
    require(all(40*data[str(i)] >= u for i in range(g)), 'old circuit faster than P')
    require(SMALL <= u-v <= LARGE, 'reading advantage')
    return u, u-v


def swap(table, case, fw_delta):
    result = {}
    for p,(a,rates) in table.items():
        later = case['paths'][p]
        require(tuple(x*40 for x in later['rates']) == rates, 'rate change')
        require(not any(later['increment_errors']) and not any(later['new_errors']), 'wrong increment')
        result[p] = a+40*later['base_change']+fw_delta, rates
    return result


def collect():
    model, device, prices, varied, stale, flex = [json.loads(f.read_bytes()) for f in FILES]
    shift = round(flex['firmware_s']*NANO)-model['firmware_ns']
    inputs, rates, differences, bills = [], [], [], []
    cold = {}
    for name in NEW:
        case = model['cases'][name]
        d = device['cases'][name]
        later = flex['cases'][name]
        for p,item in later['paths'].items():
            base = sum(d['runs'][k][0]['ticks'] for k in case['plans'][p]['intervals'])
            require(item['measured'][0]-base == item['base_change'], 'wrong replacement')
            differences.append(item['base_change'])
        for g in (2, 3):
            original = {h: d['slopes'][f'w-{g}-{h}-1'] for h in map(str, range(g+1))}
            original['P'] = d['slopes'][f's-{g}-1']
            rates.append(validate_rates(original, g))
            for b in range(12):
                rates.append(validate_rates(loads(varied, stale, name, g, b), g))
        for i,m in enumerate(prices['passes']):
            b2,b3 = [round(NANO*m['seconds'][f"wired-{d['history'][g]:02x}"]) for g in (2,3)]
            inputs.append((b2,b3))
            table = charges(case['scenarios']['ready'][i])
            for t in [table,swap(table, later, shift)]:
                bills.append(validate_prices(t, b2, b3))
            cold[name,i+1] = swap(charges(case['scenarios']['cold'][i]), later, shift)
    require(len(rates)==52 and len(bills)==20, 'observation coverage')
    # Independent perturbation of the serial cold thresholds using actual
    # launch times in the program that accepts unequal counts.
    intervals_by_table = {k:intervals.individual(v) for k,v in cold.items()}
    result = intervals.common(cold, intervals_by_table)
    def ext(rows):
        return [[min(c),max(c)] for c in zip(*rows,strict=True)]
    return dict(sources={str(f):sha(f) for f in FILES}, ticks=[min(differences),max(differences)],
                cold_longer=result, rate_ns=ext(rates), builds_ns=ext(inputs), premium_ns=ext(bills),
                lower_bounds_ns=[guarantee(0),guarantee(1)],
                examples=[[str(a),ceil(band(a)[0]),floor(band(a)[1])] for a in (0,Q(1,2),1)])


if __name__=='__main__':
    report = collect()
    if sys.argv[1:]==['--write']:
        save(REPORT,report)
    else:
        require(len(sys.argv)==1 and json.loads(REPORT.read_bytes())==report,'certificate drift')
    print({k:v for k,v in report.items() if k not in ('sources','cold_longer')})
    r = report['cold_longer']
    print('Longer program, new cold range', r['first'], r['last'], r['waiting']['margins_ns'])
