"""Count every minimum-length swap order to the 30 saved distant targets.

For each fixed target, a direct route is a permutation of the departing
entries and an independent permutation of the arrivals. Count paths through
the smaller lattice of visited sets. Keep all prefixes, including failures.
"""
from collections import Counter
from itertools import combinations
from math import comb, factorial
import json
import sys
import zlib

from bridge.check import candidates, cost_fn, initial
from .reprice import HERE, need
from .ties import inputs


def count(block, start, goal):
    gone, new = sorted(start-goal), sorted(goal-start)
    r = len(gone)
    need(r == len(new), 'different capacities')
    price = cost_fn(block)
    ceiling = price(start)
    # Each tuple contains the current bill, all paths, paths under the
    # starting ceiling, weak descents, and strict descents, respectively.
    layer = {start: (ceiling, 1, 1, 1, 1)}
    for t in range(1, r+1):
        following = {}
        for removed in combinations(gone, t):
            kept = start.difference(removed)
            for arrivals in combinations(new, t):
                box = kept.union(arrivals)
                bill = price(box)
                all_paths = safe = weak = strict = 0
                for v in arrivals:
                    before = box - {v}
                    for u in removed:
                        prev, a, b, c, d = layer[before | {u}]
                        all_paths += a
                        if bill <= ceiling:
                            safe += b
                        if bill <= prev:
                            weak += c
                        if bill < prev:
                            strict += d
                following[box] = (bill, all_paths, safe, weak, strict)
        need(len(following) == comb(r,t)**2, 'incomplete layer')
        layer = following
    end, total, safe, weak, strict = layer[goal]
    need(0 <= strict <= weak <= safe <= total == factorial(r)**2, 'order counts')
    return dict(start=ceiling, end=end, distance=r, total=total, safe=safe,
                nonincreasing=weak, strict=strict)


def by_hand(block):
    """Verify the paper's supporting arithmetic without assuming the optimum."""
    pair = bytes(2)
    need(len(set(block)) == len(block) == 32, 'frequency')
    stock = initial(block, 8)
    legal = [p for p in candidates(block) if len(p)==4 or sum(p in w for w in block)>1]
    raw, adjusted = Counter(), Counter()
    for w in block:
        loc = [j for j in range(3) if w[j:j+2]==pair]
        need(loc in ([], [0], [2]), 'zero pair must lie at one end')
        need(w not in stock or loc == [0], 'old word')
        for p in legal:
            # Count even overlapping occurrences as an upper bound. At most
            # one selected piece in a spelling can overlap this end pair.
            for j in range(5-len(p)):
                if w[j:j+len(p)] == p:
                    raw[p] += len(p)-1
                    adjusted[p] += len(p)-1-any(j<x+2 and x<j+len(p) for x in loc)
    need(raw[pair]==14 and sum(sorted((v for p,v in raw.items() if p!=pair),
                                     reverse=True)[:8])==26, 'without pair')
    winners = {p for p,v in adjusted.items() if v==3}
    need(max(adjusted.values())==3 and len(winners)==18 and
         winners=={w for w in block if pair not in w}, 'with pair')
    return dict(shared={p.hex():[raw[p],adjusted[p]] for p in legal if len(p)<4},
                targets=comb(len(winners),7), best=4*len(block)-raw[pair]-7*3)


def report():
    data = json.loads(zlib.decompress((HERE/'optima.zlib').read_bytes()))
    results, example = [], None
    for (key, block), row in zip(inputs(), data, strict=True):
        need(key == row[:4], 'case')
        r = row[-1]
        if r['distance'] < 7:
            continue
        goal = frozenset(bytes.fromhex(p) for p in r['target'].split())
        stats = count(block, initial(block, key[2]), goal)
        need(stats['distance']==r['distance'] and stats['end']==r['price'] and
             stats['strict']>0, 'saved descent')
        results.append(dict(case=key, **stats))
        if key == ['mem_ctrl',32,8,129]:
            example = by_hand(block)
            need(example['best']==stats['end'] and stats['strict']*8==stats['total']
                 ==stats['nonincreasing'], 'example predictions')
    need(len(results)==30 and example, 'wrong sample')
    return dict(example=example, paths=results)


if __name__ == '__main__':
    output = json.dumps(report(), indent=2, sort_keys=True)+'\n'
    if sys.argv[1:] == ['--print']:
        print(output, end='')
    else:
        need(output == (HERE/'orders.json').read_text(), 'stale order counts')
        print('Checked all direct swap orders to 30 saved targets and block 129 by hand.')
