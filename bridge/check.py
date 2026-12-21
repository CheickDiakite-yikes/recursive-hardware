"""Independent certificate checker. Uses every substring, including private ones."""
from collections import Counter, deque
from functools import lru_cache
from itertools import combinations
import json
from math import comb
import sys
import zlib

from .maps import HERE, designs, dump
from .study import variants


def candidates(words):
    return sorted({w[a:b] for w in words for a in range(3) for b in range(a+2,5)})


def cost_fn(block):
    # Enumerate all eight ways to insert boundaries in a four-byte word.
    catalog = []
    for w, count in Counter(block).items():
        cuts = []
        for m in range(8):
            splits = [0] + [i for i in range(1,4) if m & (1 << (i-1))] + [4]
            need = frozenset(w[a:b] for a,b in zip(splits,splits[1:]) if b-a > 1)
            cuts.append((len(splits)-1, need))
        catalog.append((count, sorted(cuts, key=lambda x:x[0])))
    @lru_cache(maxsize=100000)
    def price(ds):
        return sum(n*next(k for k,need in cuts if need <= ds) for n,cuts in catalog)
    return price


def initial(block, slots=4):
    counts = Counter(block)
    return frozenset(sorted(counts, key=lambda w:(-counts[w],w))[:slots])


def replay(block, trace, slots=4):
    price = cost_fn(block)
    start = initial(block,slots)
    legal = set(candidates(block))
    previous = None
    for announced, row in trace:
        ds = frozenset(bytes.fromhex(x) for x in row)
        if len(ds) != slots or not ds <= legal or price(ds) != announced:
            raise ValueError("illegal trace")
        if (ds != start if previous is None else len(ds-previous) != 1):
            raise ValueError("discontinuous trace")
        previous = ds
    if not trace or trace[0][0] <= trace[-1][0]:
        raise ValueError("did not improve")


def certify(block, trace):
    """Flood ALL states reachable below claimed peak, fail at first improvement."""
    replay(block, trace)
    price = cost_fn(block)
    start = initial(block)
    ceiling = max(c for c,_ in trace)-1
    if ceiling < price(start):
        raise ValueError("expected positive loss")
    queue, seen = deque([start]), {start}
    pool = candidates(block)
    while queue:
        node = queue.popleft()
        for t in node:
            for s in pool:
                if s in node:
                    continue
                nxt = node - {t} | {s}
                if nxt in seen:
                    continue
                val = price(nxt)
                if val < price(start):
                    raise ValueError("cheaper escape")
                if val <= ceiling:
                    queue.append(nxt)
                    seen.add(nxt)
    return dict(stamps=len(pool), total=comb(len(pool),4), component=len(seen),
                distinct_prices_computed=price.cache_info().misses, start=price(start), peak=ceiling+1,
                end=trace[-1][0], support=max(Counter(p for w in set(block) for p in {w[:2],w[1:3],w[2:]}).values()))


def complete(block, k=4):
    """All feasible size-k dictionaries, split by distance, including private fragments."""
    start = initial(block,k)
    minima = [4*len(block)+1]*(k+1)
    ways = [0]*(k+1)
    price = cost_fn(block)
    for row in combinations(candidates(block),k):
        ds = frozenset(row)
        i = len(start-ds)
        val = price(ds)
        if val < minima[i]:
            minima[i], ways[i] = val, 1
        elif val == minima[i]:
            ways[i] += 1
    return {"minimum_by_distance":minima, "ties":ways,"dictionaries":price.cache_info().misses}


def check():
    streams = {n:dict(variants(c)) for n,c in designs()}
    endpoints = {}
    for n,v,i,d,s,m,b,g,r,h,t in json.loads(zlib.decompress((HERE/"blocks.zlib").read_bytes()))[1:]:
        if v=="primary" and r:
            endpoints[n,i] = (b,g)
    results = []
    for n,v,k,i,status,trace in json.loads(zlib.decompress((HERE/"paths.zlib").read_bytes())):
        if not trace:
            if status not in ("optimal","tie_or_single"):
                raise ValueError("missing trace")
            continue
        block = streams[n][v][k*i:k*(i+1)]
        if k == 16:
            replay(block,trace)
            vals = [p for p,_ in trace]
            if vals != sorted(vals, reverse=True) or (vals[0],vals[-1]) != endpoints.pop((n,i)):
                raise ValueError("not monotone to optimum")
        elif status=="barrier":
            audit = certify(block,trace)
            if (n,v,k,i)==("bar","primary",32,13):
                audit.update(complete(block))
            results.append(dict(design=n, variant=v, length=k, block=i, **audit))
        else:
            replay(block,trace)
    if endpoints or len(results)!=len(json.loads((HERE/"extensions.json").read_bytes())["witnesses"]):
        raise ValueError("missing certificates")
    return results


if __name__ == "__main__":
    from pathlib import Path
    results = check()
    dump(Path(sys.argv[1]), results)
    print(len(results), "certificates verified", results[0])
