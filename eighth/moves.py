"""Exact shortest paths to a first saving, conditional on the spare budget.

Use the endpoint lower bound and saved safe paths wherever they match.
Search only gaps. With a full start and finish, using a spare requires
at least one move that removes nothing and one that adds nothing.
"""
from collections import Counter
import json
import sys
import zlib

from bridge.check import candidates, cost_fn, initial
from .reprice import HERE, need, verify
from .ties import inputs


def rule_out_shorter(block, start, length):
    """Every reachable box before length, with zero spares and no projections."""
    pool = frozenset(candidates(block))
    price = cost_fn(block)
    base = price(start)
    seen = frontier = {start}
    widths = [1]
    for depth in range(1, length):
        fresh = set()
        for box in frontier:
            for drop in [None, *box]:
                rest = box - {drop}
                for add in [None, *(pool - box)]:
                    nxt = rest if add is None else rest | {add}
                    if len(nxt) > len(start) or nxt in seen or price(nxt) > base:
                        continue
                    need(price(nxt) == base, f'earlier saving at depth {depth}')
                    fresh.add(nxt)
        seen = seen | fresh
        frontier = fresh
        widths.append(len(fresh))
    return widths


def shortcut(block, start, row):
    """A two-entry difference can always be crossed in three moves with a spare."""
    # Keep the exact endpoint of the archived path, even if the search
    # returned a different witness for minimum endpoint distance.
    end = frozenset(bytes.fromhex(x) for x in row['trace'][-1][1].split())
    a, b = sorted(end - start)
    x, y = sorted(start - end)
    path = [start, start | {a}, end | {y}, end]
    price = cost_fn(block)
    need(price(end) < price(start) and max(map(price, path)) == price(start), 'shortcut bill')
    return {'add': a.hex(), 'swap': [x.hex(), b.hex()], 'drop': y.hex(),
            'bills': list(map(price, path))}


def measure():
    rows = json.loads(zlib.decompress((HERE/'blocks.zlib').read_bytes()))
    counts = Counter()
    detours = []
    for (key, block), data in zip(inputs(), rows, strict=True):
        need(data[:4] == key, 'mismatched block')
        row = data[-1]
        if row['status'] == 'optimal':
            continue  # separately certified by eighth.reprice
        verify(block, key[2], row)  # endpoint minimum, path legality, zero-spare cuts
        q = int(row['status'] == 'one')
        r = row['radius']
        steps = len(row['trace']) - 1
        need(steps >= r+q, 'impossible path')
        one = steps
        if steps > r+q:
            need((q, r, steps) == (0, 2, 4), 'unproved gap')
            start = initial(block, key[2])
            widths = rule_out_shorter(block, start, steps)
            detours.append(dict(case=key, reached_by_depth=widths,
                                with_one=shortcut(block, start, row)))
            one = 3  # two moves with a spare would have to be two swaps
        counts[r, q, steps, one] += 1
    return dict(columns=['endpoint_distance', 'minimum_spares', 'moves_at_minimum',
                         'moves_with_one_available', 'cases'],
                rows=[[*key, n] for key, n in sorted(counts.items())],
                detours=detours)


if __name__ == '__main__':
    report = json.dumps(measure(), indent=2) + '\n'
    if sys.argv[1:] != ['--print']:
        need(report == (HERE/'moves.json').read_text(), 'stale moves table')
    print(report, end='')
