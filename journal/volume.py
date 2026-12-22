"""Certify thresholds over all distributions of a fixed number of EXTRA batches.

All values are integer ns at 25 MHz and 10 MB/s. The proof verifier uses
only inequalities and saved witnesses. Enumeration is for finding them.
"""
from fractions import Fraction
from itertools import combinations,product
import json
from math import ceil,floor
from pathlib import Path
import sys
from tools.record import require, save, sha
from .compare import HERE, OUT, NEW, NANO, early, paths

CERT = HERE/'bounds.json'
P = 'PPPP'
O = '0000'


def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))


def minus(a,b):
    return tuple(x-y for x,y in zip(a,b,strict=True))


def charges(row):
    def ns(x):
        y = round(x*NANO)
        require(abs(x*NANO-y)<.0001,'non-integer ns')
        return y
    # Conversion restores exact integer prices. 40 ns ticks, 100 ns per byte.
    return {p:(ns(v['total_s']),tuple(ns(k/1e6) for k in v['extra_us']))
            for p,v in row['costs'].items()}


def winners(data,x):
    require(len(x)==3 and all(type(k) is int and k>=0 for k in x),'invalid workload')
    cost = {p:a+dot(x,b) for p,(a,b) in data.items()}
    return sorted(k for k,v in cost.items() if v==min(cost.values()))


def limits(data):
    a,b = data[P]
    rows = {p:(minus(b,d),c-a) for p,(c,d) in data.items() if early(p)}
    for g in range(3):
        rows[f'nonnegative{g+1}'] = (tuple(-int(k==g) for k in range(3)),0)
    return rows


def lower(data):
    # Every early build must match both no-build alternatives. Its advantage
    # per extra batch is bounded by the most favorable single gap.
    result = {}
    for p,(a,b) in data.items():
        if early(p):
            cut = 0
            for other in (P,O):
                c,d = data[other]
                best = max(minus(d,b))
                require(best>0,'new comparison direction')
                cut = max(cut,ceil(Fraction(a-c,best)))
            result[p] = cut
    return min(result.values())


def other_fixed(data):
    # Within the group without early builds, only P can lead at high
    # volume. Bound the others by comparing each one against P.
    a,b = data[P]
    cap = 0
    for p,(c,d) in data.items():
        if not early(p) and p!=P:
            delta = min(minus(d,b))
            require(delta>=0,'rate domination')
            if c<=a:
                require(delta>0,'unbounded third alternative')
                cap = max(cap,(a-c)//delta)
    return cap


def verify(data,cert):
    require(sorted(data)==paths() and cert['opposites']==[[0,100000,0],[0,0,100000]],
            'different choices or workload')
    # Falsifiable lower bound and matching witness.
    lo = lower(data)
    require(lo==cert['least'] and sum(cert['favorable'])==lo and
            any(early(p) for p in winners(data,cert['favorable'])),'lower bound')
    # Nonnegative combinations of inequalities valid whenever P wins.
    rows = limits(data)
    mix = {k:Fraction(v) for k,v in cert['multipliers'].items()}
    require(all(v>=0 for v in mix.values()),'negative multiplier')
    for i in range(3):
        require(sum(rows[k][0][i]*v for k,v in mix.items())==1,'dual coefficient')
    ceiling = floor(sum(rows[k][1]*v for k,v in mix.items()))
    require(cert['upper']==ceiling and other_fixed(data)<=ceiling,'upper bound')
    require(P in winners(data,cert['resistant']) and sum(cert['resistant'])==cert['last_known']
            and cert['last_known']<=ceiling,'upper witness')
    for x in cert['opposites']:
        require(sum(x)==100000,'different demand')
    w1,w2 = (winners(data,x) for x in cert['opposites'])
    require(all(map(early,w1)) and not any(map(early,w2)),'need strict opposite decisions')


def cross(a,b):
    x,y,z = a
    u,v,w = b
    return (y*w-z*v,z*u-x*w,x*v-y*u)


def extreme(rows):
    # Search for a basis with matching feasible real and dual prices.
    for keys in combinations(rows,3):
        a,b,c = [rows[k][0] for k in keys]
        adj = (cross(b,c),cross(c,a),cross(a,b))
        det = dot(a,adj[0])
        if not det or any(sum(v)*det<0 for v in adj):
            continue
        rhs = [rows[k][1] for k in keys]
        numer = tuple(dot(v,rhs) for v in zip(*adj))
        if det<0:
            numer = tuple(-x for x in numer)
        if not all(dot(coeff,numer)<=bound*abs(det) for coeff,bound in rows.values()):
            continue
        vertex = [Fraction(x,abs(det)) for x in numer]
        return vertex,{k:str(Fraction(sum(v),det)) for k,v in zip(keys,adj) if sum(v)}
    raise ValueError('missing maximizing basis')


def find(data):
    lo = lower(data)
    favorable = [[lo*int(i==j) for i in range(3)] for j in range(3)]
    choice = next(x for x in favorable if any(map(early,winners(data,x))))
    v,mix = extreme(limits(data))
    hi = floor(sum(v))
    # Try near the real optimum. No rounding to a fictitious integer witness.
    witness = [0,0,0]
    for i,j in product(range(-6,7),repeat=2):
        u,t = floor(v[0])+i,floor(v[1])+j
        for loss in (0,1,2,3):
            x = [u,t,hi-u-t-loss]
            if min(x)>=0 and sum(x)>sum(witness) and P in winners(data,x):
                witness = x
        if sum(witness)==hi:
            break
    require(sum(witness)>0,'no integer upper witness')
    return dict(least=lo, favorable=choice, upper=hi, multipliers=mix,
                last_known=sum(witness), resistant=witness, opposites=[[0,100000,0],[0,0,100000]])


def short(row):
    # Every path that builds early loses even if all of its guest ticks
    # and its firmware and transfer are made free, including the first load.
    cost = row['costs']
    setup = min(v['builds_s'] for p,v in cost.items() if early(p))
    fastest = min(v['total_s'] for p,v in cost.items() if not early(p))
    require(setup>fastest==cost[O]['total_s'],'short job bound failed')
    return round((setup-fastest)*NANO)


def process(data,path=None):
    result = {'source':sha(OUT) if OUT.exists() else '', 'cases':{}}
    for case in NEW:
        certificates = []
        require(len(data['cases'][case]['scenarios']['cold'])==5,'need five blocks')
        for i,r in enumerate(data['cases'][case]['scenarios']['cold']):
            costs = charges(r)
            v = path['cases'][case][i] if path else find(costs)
            verify(costs,v)
            base = v['opposites']
            cert = dict(v,short_margin_ns=short(r), winners=[winners(costs,x) for x in base])
            print(case,i+1,v['least'],v['last_known'],v['upper'],cert['winners'])
            certificates.append(cert)
        result['cases'][case] = certificates
    return result


if __name__=='__main__':
    data = json.loads(OUT.read_bytes())
    if sys.argv[1:]==['--write']:
        save(CERT,process(data))
    else:
        saved = json.loads(CERT.read_bytes())
        require(len(sys.argv)==1 and process(data,saved)==saved,'certificate drift')
