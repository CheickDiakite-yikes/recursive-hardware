"""Exploratory competitor checks suggested during the adversarial review."""
from collections import Counter
from functools import lru_cache
from itertools import combinations
import json
from pathlib import Path
import sys
import zlib

from .maps import designs, HERE, dump, atomic
from .longer import setup
from .study import variants
from .storage import bits_to_bytes


def greedy(block, prefer_long):
    counts, words, shared, cost = setup(block)
    if len(words) <= 4:
        return len(block),len(block)
    pool = sorted(words+shared,key=lambda w:((-1 if prefer_long else 1)*len(w),w))
    ds = frozenset()
    for _ in range(4):
        ds = min((ds|{x} for x in pool if x not in ds),key=cost)
    cold = cost(ds)
    while True:
        move = min(((ds-{t})|{x} for t in sorted(ds) for x in pool if x not in ds),key=cost)
        if cost(move)>=cost(ds):
            return cold,cost(ds)
        ds = move


def portfolios():
    # Exact 20 choose 2 alternatives. Charge two 5-bit per-design identifiers.
    rows=json.loads(zlib.decompress((HERE/"storage.zlib").read_bytes()))
    lengths={}
    for name,label,j,c,bits,h in rows:
        arr=lengths.setdefault(name,{}).setdefault(label,[])
        if len(arr)!=j:
            raise ValueError(name)
        arr.append(bits)
    reports={}
    for name,record in json.loads((HERE/"storage.json").read_bytes())["designs"].items():
        orders=lengths[name]
        if len(orders)!=20:
            raise ValueError("order count")
        def amount(pair):
            a,b=pair
            return bits_to_bytes(10+32*record["tail"]+sum(1+min(x,y) for x,y in
                                 zip(orders[a],orders[b],strict=True)))
        size,pair=min((amount(pair),pair) for pair in combinations(sorted(orders),2))
        reports[name]=dict(pair=pair, bytes=size, fixed_free=record["best"],
                           fixed_charged=min(bits_to_bytes(5+32*record["tail"]+sum(ls)) for ls in orders.values()))
    return reports


def main(out):
    targets={}
    for n,v,i,d,s,m,start,opt,r,b,t in json.loads(zlib.decompress((HERE/"blocks.zlib").read_bytes()))[1:]:
        if v=="primary":
            targets[n,16,i]=(start,opt,r or 0)
    for n,label,i,opt,bits,h in json.loads(zlib.decompress((HERE/"storage.zlib").read_bytes())):
        if label=="01234":
            targets[n,32,i]=(None,opt,None)
    summary={16:Counter(),32:Counter()}
    records=[]
    barriers=[]
    for name,cells in designs():
        seq=next(variants(cells))[1]
        for k,totals in summary.items():
            for i in range(len(seq)//k):
                block=seq[i*k:i*k+k]
                start,opt,r=targets.pop((name,k,i))
                if start is None:
                    start=4*k-3*sum(x[1] for x in Counter(block).most_common(4))
                a,b=greedy(block,False)
                c,d=greedy(block,True)
                totals["blocks"]+=1
                totals["improvable"]+=int(start>opt)
                totals["optimum"]+=opt
                totals["private"]+=start
                for label,cost in (("short",a),("polish_short",b),("long",c),("polish_long",d)):
                    if cost<opt:
                        raise ValueError((name,k,i,cost,opt))
                    totals[label+"_cost"]+=cost
                    totals[label+"_optimal"]+=int(cost==opt)
                    totals[label+"_worse_start"]+=int(cost>start)
                    if r and r>1:
                        totals[label+"_nonlocal_solved"]+=int(cost==opt)
                records.append([name,k,i,start,opt,a,b,c,d])
        print(name,flush=True)
    if targets:
        raise ValueError("incomplete")
    allcells=dict(designs())
    for record in json.loads((HERE/"certificates.json").read_bytes()):
        name,k,i,v=[record[x] for x in ("design","length","block","variant")]
        seq=dict(variants(allcells[name]))[v]
        block=seq[k*i:k*i+k]
        a,b=greedy(block,False)
        c,d=greedy(block,True)
        barriers.append([name,k,i,v,record["start"],a,b,c,d])
    pairs=portfolios()
    totals={k:sum(r[k] for r in pairs.values()) for k in ("bytes","fixed_free","fixed_charged")}
    dump(out/"rivals.json",dict(greedy=summary,barriers=barriers,portfolio=pairs,totals=totals))
    atomic(out/"greedy.zlib",zlib.compress(json.dumps(records,separators=(",",":")).encode(),9))
    print(summary,totals)


if __name__=="__main__":
    main(Path(sys.argv[1]))
