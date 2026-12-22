"""Enumerate all 9,426 optimum boxes of the single residual-distance-six case."""
from collections import Counter
from itertools import combinations
from pathlib import Path
import json
import sys

from bridge.check import candidates, cost_fn
from bridge.maps import dump
from .optimum import route
from .reprice import HERE, need
from .ties import inputs


def extreme():
    key = ['mem_ctrl',32,8,61]
    block = next(block for case,block in inputs() if case==key)
    counts = Counter(block)
    shared = [s for s in candidates(block) if sum(s in w for w in counts)>=2]
    need(Counter(counts.values())=={2:2,1:28} and len(shared)==12,'inventory')
    price = cost_fn(block)
    minimum, targets = 129,set()
    for j in range(9):
        for subset in combinations(shared,j):
            p = frozenset(subset)
            ranks = sorted(((price(p)-price(p|{w}),w) for w in counts),reverse=True)
            value = price(p)-sum(x for x,w in ranks[:8-j])
            if value>minimum:
                continue
            if value<minimum:
                minimum=value
                targets=set()
            threshold = ranks[7-j][0] if j<8 else 193
            fixed = p | {w for x,w in ranks if x>threshold}
            pool = [w for x,w in ranks if x==threshold]
            for tie in combinations(pool,8-len(fixed)):
                targets.add(fixed.union(tie))
    forced = {w for w,c in counts.items() if c==2}
    free = set(counts)-forced
    histogram, traces = Counter(),[]
    for goal in sorted(targets,key=lambda g:sorted(g)):
        need(len(goal)==8 and price(goal)==minimum,'reprice')
        distance = 8-len(forced & goal)-min(6,len(free & goal))
        histogram[str(distance)]+=1
        if distance<6:
            continue
        steps = route(block,8,goal,0) or route(block,8,goal,1)
        need(steps,'no route')
        last = None
        for bill,pieces in steps:
            ds = frozenset(bytes.fromhex(w) for w in pieces.split())
            if last is not None:
                need(max(len(ds-last),len(last-ds))==1,'bad edge')
            need(price(ds)==bill<=steps[0][0] and len(ds)<=9,'wrong price')
            last = ds
        need(last==goal,'wrong destination')
        traces.append(steps)
    need(len(traces)==2 and len(targets)==9426,'wrong extreme count')
    return dict(key=key,price=minimum,targets=len(targets),distance=dict(histogram),traces=traces)


if __name__=='__main__':
    obj=extreme()
    print(obj['key'],obj['distance'], [[x[0] for x in trace] for trace in obj['traces']])
    if len(sys.argv)>1:
        dump(Path(sys.argv[1]),obj)
    else:
        need(obj==json.loads((HERE/'edge.json').read_bytes()),'extreme trace changed')
