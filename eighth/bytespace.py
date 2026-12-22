"""Minimum peak payload for the specified eight-stamp example.

Charge exactly one byte per letter. No slot cap, padding, index, headers or
address costs. Atomic add/drop/swap as in the original study. No projections.
"""
import json
import sys

from bridge.check import candidates, cost_fn
from .reprice import HERE, need
from .witness import expand


def payload(box):
    return sum(map(len,box))


def report():
    job = json.loads((HERE/'examples.json').read_bytes())[-1]
    block = [w for w,f in job['words'].items() for _ in range(f)]
    pool = frozenset(candidates(block))
    price = cost_fn(block)
    start = frozenset(job['old'])
    goal = frozenset(job['target'])
    ceiling = price(start)
    state = start
    route = [[ceiling,payload(state)]]
    for step in job['paths'][2]['steps'].split():
        drop,add = map(expand,step.split('/'))
        need(drop is None or drop in state, 'drop')
        need(add is None or add in pool-state, 'add')
        state = state - {drop}
        if add is not None:
            state |= {add}
        need(price(state)<=ceiling, 'overspend')
        route.append([price(state),payload(state)])
    need(state==goal and price(goal)<ceiling and payload(goal)<=payload(start), 'goal')
    limit = max(b for _,b in route)-1
    inside, todo, boundary = {start}, [start], set()
    bit = {p:1<<i for i,p in enumerate(sorted(pool))}
    least_exit = None
    while todo:
        box = todo.pop()
        need(box!=goal, 'smaller budget works')
        need(payload(box)>payload(start) or price(box)>=ceiling, 'another cheaper finish')
        for drop in [None,*box]:
            rest = box-{drop}
            key = sum(bit[x] for x in rest)
            room = limit-payload(rest)
            for add in [None,*(pool-box)]:
                if add is not None and len(add)>room:
                    continue
                code = key | bit.get(add,0)
                if code in boundary:
                    continue
                nxt = rest if add is None else rest|{add}
                if nxt in inside:
                    continue
                bill = price(nxt)
                if bill>ceiling:
                    boundary.add(code)
                    least_exit = min(bill,least_exit or bill)
                else:
                    inside.add(nxt)
                    todo.append(nxt)
    return dict(entries=len(pool),bill_and_bytes=route, excluded_budget=limit,
                reachable=len(inside),boundary=len(boundary),least_exit=least_exit)


if __name__ == '__main__':
    output = json.dumps(report(), indent=2, sort_keys=True)+'\n'
    if sys.argv[1:] != ['--print']:
        need(output==(HERE/'bytespace.json').read_text(),'stale payload check')
    print(output,end='')
