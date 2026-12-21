"""Small counterexamples and finite tests for the proofs in PROOF.md and LENGTH.md."""
from collections import Counter
from itertools import combinations
from pathlib import Path
import sys

from turning.boxes import boxes, cost_sum
from .maps import dump


def grouped(spec):
    return {w:n for n,words in spec for w in words.split()}


EXAMPLES = {
    "four": (2, 2, grouped([(7,"ABCD ABCE"),(5,"FGHI FGHJ")])),
    "five": (2, 2, grouped([(7,"ABCDE ABCDF"),(4,"GHIJK GHIJL")])),
    "six": (6, 6, grouped([(9,"ABCABC GHIGHI"),(11,"ABCDEF DEFGHI JKLMNO MNOPQR"),
                           (8,"JKLJKL PQRPQR")])),
    "seven": (2, 2, grouped([(6,"ABCDEFG ABCDEFH"),(2,"IJKLMNO IJKLMNP")])),
    "disjoint": (3, 3, grouped([(7,"ABCD ABCE ABCF"),(2,"GHIJ GHIK GHIL MNOP MNOQ MNOR")])),
    "equal": (5, 5, grouped([(1,"AABB BBAA AACC CCAA BBCC DEFG HIJK")])),
}


def support(words):
    return max(Counter(p for w in words for p in {w[i:i+2] for i in range(len(w)-1)}).values())


def forward(rows,k,long):
    pool = sorted({w[i:j] for w in rows for i in range(len(w)) for j in range(i+2,len(w)+1)})
    picks = []
    for _ in range(k):
        def key(t):
            return cost_sum(rows, set(picks+[t])), (-1 if long else 1)*len(t), t
        picks.append(min((p for p in pool if p not in picks),key=key))
    return [cost_sum(rows,set(picks)),picks]


def require(condition):
    if not condition:
        raise ValueError("mathematical check failed")


def cubic(n, edges):
    """Use explicit words and shortest parsing for every shared subset."""
    rows = {}
    for j,(a,b) in enumerate(edges,n):
        rows[a,a,j,j] = rows[b,b,j,j] = rows[j,j,j,j] = 12
    rows[next(iter(rows))] = 11
    k = len(rows)
    for j in range(2*n):
        rows[tuple(range(4*j+10*n,4*j+10*n+4))] = 9
    require(support(rows)==3 and 2*k==9*n)
    vertices = list(range(n+len(edges)))
    winners = []
    best = [-10**6]*(n+1)
    for mask in range(1<<len(vertices)):
        active = {i for i in vertices if (mask>>i)&1}
        stamps = {(i,i) for i in active}
        gains = []
        # Direct token placements for the shared double letters.
        for w,wt in rows.items():
            npressed = 4-int(w[:2] in stamps)-int(w[2:] in stamps)
            gains.append(((npressed-1)*wt,w))
        stamps.update(w for _,w in sorted(gains,reverse=True)[:k-len(active)])
        measured = sum(wt*(1 if w in stamps else 4-int(w[:2] in stamps)-int(w[2:] in stamps))
                       for w,wt in rows.items())
        if n<=4:
            require(measured==cost_sum(rows,stamps))
        c = sum((v in active)!=(j in active) for j,edge in enumerate(edges,n) for v in edge)
        x = sum(i<n for i in active)
        gain = 126*n-1-measured
        require(gain<=2-3*c)
        best[x]=max(best[x],gain)
        if gain>0:
            winners.append((mask,gain))
    require(winners==[((1<<len(vertices))-1,1)])
    return dict(n=n,k=k,edges=edges,selections=1<<len(vertices),max_gain_by_x=best)


def main():
    require(18**144 < 2**45*17**136 and 322**32<2*321**32 and 642<2**10)
    result={}
    for key,(k,radius,rows) in EXAMPLES.items():
        record=boxes(rows,k)
        d=support(rows)
        require(d=={"equal":4,"disjoint":3}.get(key,2))
        curve=[x["presses"] for x in record["by_swaps"]]
        require(next(i for i,v in enumerate(curve) if v<curve[0])==radius)
        result[key]=dict(rows=rows,private=list(sorted(rows,key=rows.get,reverse=True)[:k]),
                         support=d,k=k,greedy_short=forward(rows,k,False),greedy_long=forward(rows,k,True),
                         **record)
        print(key,curve,record["boxes"],flush=True)
    result["graphs"]=[cubic(4,list(combinations(range(4),2))),
                      cubic(4,[(0,1),(1,2),(2,3),(3,0),(0,1),(2,3)]),
                      cubic(6,[(a,b) for a in range(3) for b in range(3,6)])]
    return result


if __name__=="__main__":
    dump(Path(sys.argv[1]),main())
