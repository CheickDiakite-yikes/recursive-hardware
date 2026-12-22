"""A strict seven-change witness. Construct paths, then try to beat them with any stamp."""
from collections import Counter, deque
from itertools import combinations
from pathlib import Path
import json
import sys

from bridge.check import cost_fn, candidates
from bridge.maps import dump
from tools.record import require

HERE = Path(__file__).parent


def moves(ds, pool, cap):
    for a in sorted(ds):
        face = ds - {a}
        yield face
        for b in pool:
            if b not in ds:
                yield face | {b}
    if len(ds) < cap:
        for b in pool:
            if b not in ds:
                yield ds | {b}


def label(ds):
    return " ".join(sorted(x.decode() for x in ds))


def pocket(words, start, ceiling, q):
    # Every legal substring. No projection, direction restriction or compression.
    pool = candidates(words)
    cost = cost_fn(words)
    reached = {start}
    queue = deque([start])
    tested = {start}
    boundary = 10**9
    while queue:
        for nxt in moves(queue.popleft(), pool, len(start)+q):
            if nxt in tested:
                continue
            tested.add(nxt)
            value = cost(nxt)
            if value > ceiling:
                boundary = min(value, boundary)
                continue
            require(len(nxt)>len(start) or value >= cost(start), "cheaper route")
            reached.add(nxt)
            queue.append(nxt)
    return dict(ceiling=ceiling, boundary=boundary, tested=len(tested),
                size_histogram=dict(Counter(map(len,reached))),
                component=sorted(map(label,reached)))


def find(start, goal, cost, q):
    # Only an upper bound is needed here. Add q target stamps and then use swaps.
    from heapq import heappop, heappush
    todo = [(cost(start),label(start),start)]
    dist = {start:cost(start)}
    prev = {start:None}
    while todo:
        peak,_,ds = heappop(todo)
        if peak!=dist[ds]:
            continue
        if ds==goal:
            path=[]
            while ds is not None:
                path.append([cost(ds),label(ds)])
                ds=prev[ds]
            return peak,path[::-1]
        choices = sorted(ds-goal) if len(ds)==len(start)+q or not goal-ds else [None]
        for drop in choices:
            for add in sorted(goal-ds) or [None]:
                nxt=(ds-{drop}) | ({add} if add else set())
                d=max(peak,cost(nxt))
                if d < dist.get(nxt,10**9):
                    dist[nxt]=d
                    prev[nxt]=ds
                    heappush(todo,(d,label(nxt),nxt))
    raise ValueError("no path")


def build():
    doc=json.loads((HERE/"instance.json").read_bytes())
    spec=doc["old"] | doc["other"]
    words=[w.encode() for w,n in spec.items() for _ in range(n)]
    start=frozenset(w.encode() for w in doc["old"])
    target=frozenset(w.encode() for w in doc["destination"])
    cost=cost_fn(words)
    require(len(candidates(words))==115 and cost(start)==2082 and cost(target)==2081,"case")
    cases=[]
    for q in range(3):
        peak,trace=find(start,target,cost,q)
        r=dict(extra=q,peak=peak,path=trace)
        if peak>cost(start):
            r["closed"]=pocket(words,start,peak-1,q)
        cases.append(r)
        print("extra",q,"peak",peak,"pocket",len(r.get("closed",{}).get("component",[])),
              "trace",[v for v,ds in trace],flush=True)
    return cases


if __name__=="__main__":
    dump(Path(sys.argv[1]),build())
