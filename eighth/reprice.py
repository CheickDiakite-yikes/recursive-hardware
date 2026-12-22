"""Check the circuit census without the search, ranking or pruning code."""
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import zlib

from bridge.check import candidates, cost_fn, initial
from bridge.maps import designs

HERE = Path(__file__).resolve().parent


def need(ok, why):
    if not ok:
        raise ValueError(why)


def closer(block, start, radius, shared):
    """Does any projected dictionary strictly inside this radius win?

    Use all shared subsets up to the distance limit. For each subset keep
    the required number of old words, then buy any other high-value words.
    Split patterns and bitmasks replace the searcher's string predicates.
    """
    k = len(start)
    if radius <= 1 or k == len(set(block)):
        return 0
    ids = {p: 1<<i for i, p in enumerate(shared)}
    old, other = [], []
    for w, count in Counter(block).items():
        options = set()
        for m in range(8):
            points = [0]+[j for j in (1, 2, 3) if m & (1 << (j-1))]+[4]
            pieces = {w[a:b] for a, b in zip(points, points[1:]) if b-a >= 2}
            if pieces <= ids.keys():
                options.add(((len(points)-2)*count, sum(ids[p] for p in pieces)))
        (old if w in start else other).append(sorted(options))
    bound = 3*sum(c for w, c in Counter(block).items() if w not in start)
    keep = k+1-radius
    tests = 0
    for n in range(1, min(radius-1, len(shared))+1):
        for picks in combinations(ids.values(), n):
            mask = sum(picks)
            def rewards(words):
                for patterns in words:
                    for price, need_mask in patterns:
                        if mask & need_mask == need_mask:
                            yield price
                            break
            leftover = sorted(rewards(old), reverse=True)[keep:]
            leftover.extend(rewards(other))
            leftover.sort(reverse=True)
            need(sum(leftover[k-n-keep:]) >= bound, 'closer improvement')
            tests += 1
    return tests


def no_exit(start, pool, price):
    """All legal moves, including deletions and private pieces."""
    seen, stack = {start}, [start]
    while stack:
        state = stack.pop()
        for u in [None, *state]:
            face = state - {u}
            for v in [None, *(pool-state)]:
                new = face if v is None else face | {v}
                if len(new) > len(start) or new in seen or price(new) > price(start):
                    continue
                need(price(new) == price(start), 'cheaper route without a spare')
                seen.add(new)
                stack.append(new)
    return len(seen)


def verify(block, k, row):
    pool = frozenset(candidates(block))
    start = initial(block, k)
    shared = [p for p in sorted(pool) if sum(p in w for w in set(block)) >= 2]
    need((row['distinct'], row['shared']) == (len(set(block)), len(shared)), 'inventory')
    counts = Counter(block)
    base = sum(c if w in start else 4*c for w, c in counts.items())
    need(row['start'] == base, 'starting bill')
    if row['status'] == 'optimal':
        need(set(row) == {'start','distinct','shared','status'}, 'unexpected optimum record')
        return closer(block, start, k+1, shared), 0
    need(row['status'] in ('one', 'zero'), 'missing decision')
    price = cost_fn(block)
    def read(s):
        parts = s.split()
        ds = frozenset(bytes.fromhex(x) for x in parts)
        need(ds <= pool and len(parts) == len(ds), 'unknown stamp')
        return ds
    target = read(row['target'])
    need(len(target) == k and price(target) == row['final'] < base, 'unverified win')
    radius = len(start-target)
    need(radius == row['radius'] > 0, 'distance')
    q = int(row['status'] == 'one')
    last = None
    for bill, text in row['trace']:
        ds = read(text)
        need(price(ds) == bill <= base and len(ds) <= k+q, 'trace price or size')
        need(ds == start if last is None else max(len(ds-last),len(last-ds)) == 1, 'move')
        last = ds
    need(last is not None and len(last) <= k and price(last) < base, 'unfinished')
    closed = no_exit(start, pool, price) if q else 0
    if q:
        need(closed >= row['closed0'], 'closed set')
    return closer(block, start, radius, shared), closed


def run():
    cfg = json.loads((HERE/'protocol.json').read_bytes())
    need(sha256((HERE.parent/cfg['source']).read_bytes()).hexdigest() == cfg['sha256'], 'input')
    rows = json.loads(zlib.decompress((HERE/'blocks.zlib').read_bytes()))
    table = {}
    subsets = checked = exits = 0
    for name, cells in designs():
        for n in (32, 64):
            for k in (7, 8):
                for i in range(len(cells)//n):
                    key = f'{n}/{k}'
                    design, size, slots, index, row = rows[checked]
                    need((design, size, slots, index) == (name,n,k,i), 'missing or misordered block')
                    tests, closed = verify([w for _,w in cells[n*i:n*(i+1)]], k, row)
                    checked += 1
                    subsets += tests
                    exits += closed
                    for tag in [name, 'total']:
                        counts = table.setdefault(key,{}).setdefault(tag,Counter())
                        counts['blocks'] += 1
                        counts[row['status']] += 1
                        if 'radius' in row:
                            counts['r'+str(row['radius'])] += 1
    need(checked == len(rows) and table == json.loads((HERE/'summary.json').read_bytes()), 'totals')
    print(checked, 'cases,', subsets, 'nonempty shared subsets,', exits, 'closed states')
    for k in sorted(table):
        print(k, dict(table[k]['total']))


if __name__ == '__main__':
    run()
