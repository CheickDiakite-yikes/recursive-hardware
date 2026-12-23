"""Worst first-action margin with partial overlap. All times in integer ns.

Run python3 -B -m journal.windows.partial from the repository root.
PARTIAL.md gives the proof. Only the 20 original tables are used.
"""
from fractions import Fraction
import json

from journal.returns import FEE, X, Panel, credit, model, service
from tools.record import require

N = 850_000


def panels():
    shift = model.changes()
    for name, changes in [('original', dict.fromkeys(shift, 0)), ('longer', shift)]:
        for key in model.CASES:
            yield name+'_'+key, Panel(key, changes)


def rates(p, g):
    return (p.r[g, 'P'], p.r[g, str(g-1)], p.r[g, str(g)])


def delta(p, g, available):
    u, w, v = rates(p, g)
    return credit(u, v, available)-credit(w, v, available)


def _events(lo, hi, u, w, v):
    # Between consecutive events the difference of credits is affine.
    yield lo
    yield hi
    for t in (u, w):
        for k in range(lo//t, hi//t+2):
            for a in (k*t-v, k*t):
                if lo < a < hi:
                    yield a


def peak(p, g):
    """Largest possible lost credit and one attaining window."""
    u, w, v = rates(p, g)
    b = p.b[g]
    require(w > u > v > 0, 'unexpected rate order')
    events = _events(max(0, b-u), b, u, w, v)
    return max((delta(p, g, a), a) for a in events)


def _offset(p, budget, h, d2, d3):
    require(type(budget) is int and budget in (0, 1, 2), 'return budget')
    require(type(h) is int and h >= 0, 'extra charge')
    fee = FEE+h
    penalty = (d2, min(d2, max(fee, d3)), min(d2, fee))[budget]
    return min(p.a, p.c-penalty)


def minimum(p, x, windows, budget, h=0):
    """Minimum of best wait cost minus best immediate-build cost over y,z."""
    require(type(x) is int and x >= 0, 'first queue')
    require(len(windows) == 3 and all(type(a) is int and 0 <= a <= p.b[g]
            for g, a in enumerate(windows, 1)), 'available windows')
    a1, a2, a3 = windows
    u, v = p.r[1, 'P'], p.r[1, '1']
    d = x*u-p.b[1]-service(x, u, v, a1)
    return d+_offset(p, budget, h, delta(p, 2, a2), delta(p, 3, a3))


def first_window(p, x, budget, h=0):
    """Smallest integer A1 guaranteeing a strict win for all A2,A3,y,z.

    Return None if even the complete first build is too short.
    """
    require(type(x) is int and x >= 0, 'first queue')
    d2, _ = peak(p, 2)
    d3, _ = peak(p, 3)
    u, v = p.r[1, 'P'], p.r[1, '1']
    m = p.b[1]-x*(u-v)-_offset(p, budget, h, d2, d3)+1
    if m <= 0:
        return 0
    a = m+((m+v-1)//v)*(u-v)
    return a if a <= p.b[1] and m <= x*v else None


def _witness_slack(p):
    """Compare the winners with no overlap to rivals with free full overlap."""
    for g in (2, 3):
        require(N*p.r[g, 'P'] > p.b[g], 'insufficient demand')
    slack = []
    for wait, build in [('PPPP', 'P1PP'), ('PP23', 'P123')]:
        for win in (wait, build):
            for path in p.base:
                if path[1] != win[1] or path == win:
                    continue
                gap = p.base[path]-p.base[win]
                if win[2:] == 'PP':
                    require(gap > 0, 'empty-queue witness')
                else:
                    for g in (2, 3):
                        # Service on a rival with no build may use either endpoint.
                        v = min(p.r[g, path[g-1]], p.r[g, path[g]])
                        gap += N*(v-p.r[g, win[g]])
                        if path[g] == str(g):
                            gap -= p.b[g]
                    slack.append(gap)
    require(min(slack) > 0, 'busy-queue witness')
    return min(slack)


def _last_window(p):
    """First final-build window where one return loses the strict guarantee.

    A1 and A2 are full, x=50,000 and h=0. Locate the first crossing by a
    piecewise-linear scan, without assuming monotonicity of delta.
    """
    b = p.b[3]
    u, w, v = rates(p, 3)
    def margin(t):
        return minimum(p, X, (p.b[1], p.b[2], t), 1)

    # Both slopes from the split rounding bound in MECHANISM.md are
    # rational. Outside this interval the sign follows without a scan.
    target = p.ends(X)[0]-p.a+p.c
    require(FEE < target < p.delta and p.ends(X)[0] > 0, 'no interior switch')
    slope = Fraction(v, u)-Fraction(v, w)
    low = int((target-Fraction(v*(w-v), w))/slope)
    high = int((target+Fraction(v*(u-v), u))/slope)+1
    require(0 <= low < high <= b, 'switch out of range')
    points = sorted(set(_events(low, high, u, w, v)))
    loss = [delta(p, 3, a)-target for a in points]
    require(loss[0] < 0 < loss[-1], 'window envelope')
    for i in range(1, len(points)):
        if loss[i] >= 0:
            t = points[i-1]-loss[i-1]
            require(margin(t-1) == 1 and margin(t) == 0, 'first tie')
            return t, margin(t+1) < 0 and all(
                e > 0 for a, e in zip(points, loss) if a > t)
    raise ValueError('missing crossing')


def verify():
    tables = dict(panels())
    require(len(tables) == 20, 'coverage')
    slack, first, last, peak_bonus = [], [], [], []
    for name, p in tables.items():
        p.check_suffixes()
        slack.append(_witness_slack(p))
        require(p.c-p.a-FEE in (26_520, 27_040), 'fixed offsets')
        d2, a2 = peak(p, 2)
        d3, a3 = peak(p, 3)
        peak_bonus.append(d2-p.delta)
        require(d3 >= d2, 'last window cannot cover prior loss')
        a1 = first_window(p, X, 2)
        require(a1 is not None and a1 > 0, 'first threshold missing')
        for a in (a1-1, a1):
            require(minimum(p, X, (a, a2, a3), 2) == a-a1+1, 'first tie')
        first.append((Fraction(a1, p.b[1]), name, a1, p.b[1]))
        t, unique = _last_window(p)
        last.append((Fraction(t, p.b[3]), name, t, p.b[3], unique))

    a, first_name, first_ns, first_bill = max(first)
    b, last_name, last_ns, last_bill, unique = min(last)
    require(unique, 'last-build guarantee could reappear')
    results = dict(tables=len(tables), witness_each=N, witness_slack_ns=min(slack),
                   first_table=first_name, first_required_ns=first_ns,
                   first_cost_ns=first_bill, first_fraction=str(a),
                   last_table=last_name, last_tie_ns=last_ns,
                   last_cost_ns=last_bill, last_fraction=str(b),
                   tables_with_larger_partial_loss=sum(d > 0 for d in peak_bonus),
                   largest_rounding_change_ns=max(peak_bonus))
    for percent in (10, 12):
        results[f'worst_at_{percent}_percent_ns'] = min(
            minimum(p, X, (p.b[1], p.b[2], p.b[3]*percent//100), 1)
            for p in tables.values())
    return results


if __name__ == '__main__':
    print(json.dumps(verify(), indent=2, sort_keys=True))
