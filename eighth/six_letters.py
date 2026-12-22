"""Check the referee's counterexample to dropping the four-letter hypothesis.

All 132 possible entries. No dominance reduction or restriction to direct paths
in the boundary search. Charge every order by all 32 cuts of each word.
"""
from collections import Counter
from itertools import combinations
import json
import sys

from .reprice import HERE, need

TRIPLES = ('ABC', 'DEF', 'GHI', 'JKL')
OLD = tuple(a+b for a,b in combinations(TRIPLES, 2))
EXTRA = ('mnopqr', 'stuvwx')
WORDS = {**dict.fromkeys(OLD,20), **dict.fromkeys(EXTRA,12), **{x+x:1 for x in TRIPLES}}
GOAL = TRIPLES + EXTRA
# Positions refer to OLD and GOAL in that order. None means no action.
ROUTES = (
    [(0,0),(1,1),(2,4),(3,2),(4,3),(5,5)],
    [(None,0),(0,1),(1,4),(2,5),(3,2),(4,3),(5,None)],
    [(None,0),(0,4),(1,5),(None,1),(2,2),(3,3),(4,None),(5,None)],
)


def catalog():
    support = Counter(p for w in WORDS for p in
                      {w[i:j] for i in range(5) for j in range(i+2,7)})
    shared = {p for p,c in support.items() if c>1}
    need(shared=={p for v in TRIPLES for p in (v,v[:2],v[1:])}, 'unexpected sharing')
    ids = {p:1<<i for i,p in enumerate(sorted(support))}
    need(len(ids)==132, 'incomplete inventory')
    prices = []
    for w,n in WORDS.items():
        options = []
        for cuts in range(32):
            stops = [0]+[i for i in range(1,6) if cuts >> (i-1) & 1]+[6]
            mask = 0
            for i,j in zip(stops,stops[1:]):
                if j-i>1:
                    mask |= ids[w[i:j]]
            options.append(((len(stops)-1)*n, mask))
        prices.append(sorted(options))
    return ids, prices


def check_path(ids, price, q, steps):
    live = set(OLD)
    bills = [price(sum(ids[p] for p in live))]
    for i,j in steps:
        if i is not None:
            need(OLD[i] in live, 'missing outgoing')
            live.remove(OLD[i])
        if j is not None:
            need(GOAL[j] not in live, 'duplicate arrival')
            live.add(GOAL[j])
        need(len(live)<=6+q, 'too many entries')
        bills.append(price(sum(ids[p] for p in live)))
    need(live==set(GOAL), 'unfinished')
    return bills


def boundary(ids, price, q, limit):
    start = sum(ids[p] for p in OLD)
    seen, queue, outside = {start}, [start], set()
    least = None
    while queue:
        box = queue.pop()
        need(box.bit_count()>6 or price(box)>=price(start), 'earlier cheaper goal')
        for u in [0]+[b for b in ids.values() if b&box]:
            rest = box ^ u
            for v in [0]+[b for b in ids.values() if not b&box]:
                nxt = rest | v
                if nxt.bit_count()>6+q or nxt in seen or nxt in outside:
                    continue
                bill = price(nxt)
                if bill<=limit:
                    seen.add(nxt)
                    queue.append(nxt)
                else:
                    outside.add(nxt)
                    least = min(least or bill, bill)
    need(least==limit+1, 'peak not tight')
    return dict(reachable=len(seen), boundary=len(outside), least_exit=least)


def report():
    ids, prices = catalog()
    def price(box):
        return sum(next(b for b,m in opts if not m & ~box) for opts in prices)
    paths = []
    for q,steps in enumerate(ROUTES):
        bills = check_path(ids, price, q, steps)
        peak = max(bills)
        need((bills[0],bills[-1],peak)==(288,272,[360,300,288][q]), 'route')
        cut = boundary(ids,price,q,peak-1) if peak>bills[0] else None
        paths.append(dict(extra=q,bills=bills,below_peak=cut))
    return dict(words=WORDS,old=OLD,goal=GOAL,entries=len(ids),paths=paths)


if __name__=='__main__':
    output = json.dumps(report(), indent=2, sort_keys=True)+'\n'
    if sys.argv[1:] != ['--print']:
        need(output==(HERE/'six_letters.json').read_text(),'stale six-letter check')
    print(output,end='')
