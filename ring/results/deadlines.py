"""Post hoc sensitivity. Integrate success counts to check capped cycle differences."""
import csv
import json
from itertools import accumulate
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'tables'


def load(name):
    with (ROOT / name).open(newline='') as f:
        return list(csv.DictReader(f))


def check(condition):
    if not condition:
        raise ValueError('inconsistent deadline sensitivity data')


def analyze():
    primary = [r for r in load('pairs.csv') if r['stage'] == '1']
    check(len(primary) == len({r['seed'] for r in primary}) == 96)
    check({r['eligible'] for r in primary} == {'True', 'False'})
    times = [(int(r['cycles_on']), int(r['cycles_off']), int(r['bank']))
             for r in primary if r['eligible'] == 'True']
    check(len(times) == 91)
    cuts = load('budget.csv')
    points = sorted({0, *(t for row in times for t in row),
                     *(int(r['budget']) for r in cuts)})
    # An emission at cycle t first qualifies for integer deadline t.
    # Integrate at left endpoints, before adding the events at each next point.
    area = 0
    curve = {}
    last = gap = 0
    for b in points:
        area += (b - last) * gap
        on, off, bank = [sum(row[k] <= b for row in times) for k in range(3)]
        check(area == sum(min(b, y) - min(b, x) for x, y, _ in times))
        gap = on - off
        curve[b] = (on, off, bank, gap, area)
        last = b
    check(gap == 0 and on == off == bank == len(times))
    for row in cuts:
        b = int(row['budget'])
        on, off, bank, _, partial = curve[b]
        check([on, off, bank] == [int(row[k]) for k in ('on', 'off', 'fixed')])
        check(abs(partial / len(primary) / b - float(row['fraction'])) < 1e-12)
    peak = max(c[3] for c in curve.values())
    spans = []
    for a, b in zip(points, points[1:]):
        if curve[a][3] == peak:
            if spans and spans[-1][1] == a - 1:
                spans[-1][1] = b - 1
            else:
                spans.append([a, b - 1])
    # Independent dense difference array checks inclusivity and all maximizers.
    delta = [0] * (points[-1] + 1)
    for x, y, _ in times:
        delta[x] += 1
        delta[y] -= 1
    dense = list(accumulate(delta))
    check(max(dense) == peak and sum(dense) == area)
    check(sum(dense[:500000]) == curve[500000][4])
    check([i for i, d in enumerate(dense) if d == peak] ==
          [i for a, b in spans for i in range(a, b + 1)])
    return dict(strict_bank_then_enabled_then_software=sum(z < x < y for x, y, z in times),
                checked_grid_points=len(cuts), admitted=len(times), assignments=len(primary),
                max_success_difference=peak, maximizing_deadlines_inclusive=spans,
                min_success_difference=min(c[3] for c in curve.values()),
                difference_at_500k=curve[500000][3], cycle_area_to_500k=curve[500000][4],
                cycle_area_all=area, all_complete_at=max(max(t) for t in times),
                bank_never_behind_on=all(c[2] >= c[0] for c in curve.values()))


if __name__ == '__main__':
    print(json.dumps(analyze(), indent=2))
