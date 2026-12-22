"""Second check of every tie envelope by counting optimal completions.

There is no word-level tie breaking in this verifier. Sum over population
counts, then compare both attainable overlap extremes to the C++ result.
"""
from collections import Counter
from math import comb
import json
from pathlib import Path
import sys
import zlib

from bridge.exact import fragments, residual
from bridge.maps import dump, designs
from .reprice import need, HERE


def inputs():
    for name,cells in designs():
        for n in (32,64):
            for k in (7,8):
                for i in range(len(cells)//n):
                    yield [name,n,k,i], [w for _,w in cells[i*n:i*n+n]]


def overlap(block, k, minimum):
    counts = Counter(block)
    k = min(k,len(counts))
    cutoff = sorted(counts.values(), reverse=True)[k-1]
    forced = {w for w in counts if counts[w]>cutoff}
    tied = {w for w in counts if counts[w]==cutoff}
    quota = k-len(forced)
    choices = Counter(p for w in counts for p in fragments(w))
    cap = {p:sum(v*(3-residual(w,{p})) for w,v in counts.items())
           for p,c in choices.items() if c>=2}
    ranked = sorted(cap,key=lambda p:(-cap[p],p))
    totals = Counter()
    nodes = 0

    def visit(pieces,index):
        nonlocal nodes
        nodes += 1
        free = k-len(pieces)
        prices = {w:c*residual(w,pieces) for w,c in counts.items()}
        order = sorted(prices.values(), reverse=True)
        best = len(block)+sum(order[free:])
        need(best>=minimum, 'unexpectedly cheaper')
        if best==minimum:
            if not free:
                totals[k]+=1
                return
            price = order[free-1]
            bought = {w for w,v in prices.items() if v>price}
            pool = {w for w,v in prices.items() if v==price}
            f = len(forced & pool)
            t = len(tied & pool)
            z = len(pool)-f-t
            missing = free-len(bought)
            # Count every way to draw mandatory, optional and ineligible
            # words at the last affordable prize.
            for a in range(min(f,missing)+1):
                for b in range(min(t,missing-a)+1):
                    c = missing-a-b
                    if c<=z:
                        keep = len(bought & forced)+a+min(quota,len(bought & tied)+b)
                        totals[k-keep]+=comb(f,a)*comb(t,b)*comb(z,c)
        if not free:
            return
        # Independently bound each possible number of additional pieces
        # by its largest individual savings plus remaining private prizes.
        for j in range(index,len(ranked)):
            savings = 0
            for h in range(1,min(free,len(ranked)-j)+1):
                savings += cap[ranked[j+h-1]]
                if len(block)+sum(order[free-h:])-savings<=minimum:
                    break
            else:
                break
            visit(pieces+(ranked[j],),j+1)

    visit((),0)
    need(totals, 'no optimum')
    return totals, nodes, comb(len(tied), quota)


def run(sample=False):
    goals = json.loads(zlib.decompress((HERE/'optima.zlib').read_bytes()))
    envelopes = json.loads(zlib.decompress((HERE/'ties.zlib').read_bytes()))
    detail, high, far, mass = [],Counter(),Counter(),Counter()
    starts = pairs = nodes = 0
    for (key,block),row,bounds in zip(inputs(),goals,envelopes,strict=True):
        need(key==row[:4]==bounds[:4], 'case id')
        if sample and row[-1]['distance']<7 and bounds[-1]<5:
            continue
        hist,visited,stock = overlap(block,key[2],row[-1]['price'])
        need([min(hist),max(hist)]==bounds[4:], ('ties',key,hist,bounds))
        nodes+=visited
        starts+=stock
        pairs+=stock*sum(hist.values())
        far[max(hist)]+=1
        mass.update(hist)
        if row[-1]['distance']>=7:
            high[max(hist)]+=1
        if row[-1]['distance']>=7 or max(hist)>=5:
            detail.append([*key,stock,dict(sorted(hist.items()))])
    return dict(cases=sum(far.values()),starts=starts,pairs=pairs,targets=sum(mass.values()),
                by_distance=dict(sorted(mass.items())),worst=dict(sorted(far.items())),
                high=dict(sorted(high.items())),nodes=nodes,details=detail)


if __name__=='__main__':
    sample = '--sample' in sys.argv
    out=run(sample)
    print({k:v for k,v in out.items() if k!='details'})
    if not sample:
        if len(sys.argv)>1:
            dump(Path(sys.argv[1]),out)
        else:
            need(json.loads(json.dumps(out))==json.loads((HERE/'ties.json').read_bytes()),
                 'missing or changed counts')
