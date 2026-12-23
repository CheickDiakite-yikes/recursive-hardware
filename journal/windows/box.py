"""Sufficient first-action margins for continuous ranges of build times. See BOX.md."""
from copy import copy
from fractions import Fraction
from itertools import combinations, product
import json
from math import floor
from typing import NamedTuple

from journal.returns import FEE, Panel, model
from tools.record import require

SECOND = 1_000_000_000


class Scenario(NamedTuple):
    queues: tuple
    seconds: tuple       # One common interval, or one interval per stage.
    min_overlap: Fraction


COMMON = Scenario((50_000, 100_000, 100_000), ((5, 32),), Fraction(199, 200))
INDEPENDENT = Scenario((50_000, 70_000, 130_000), ((6, 18), (7, 10), (15, 32)),
                       Fraction(19, 20))


class Row(NamedTuple):
    build_now: bool
    used: int
    fixed: int
    coefficients: tuple  # (number of builds, sum of new/old service times) per interval
    error: int


def _rows(panel, scenario):
    queues, prices, threshold = scenario
    require(len(prices) in (1, 3) and len(queues) == 3, 'three breaks required')
    require(all(type(n) is int and n >= 0 for n in queues), 'invalid queue')
    require(all(type(a) is type(b) is int and 0 < a <= b for a, b in prices), 'build range')
    require(isinstance(threshold, Fraction) and 0 <= threshold <= 1, 'overlap range')
    paths = {'P'+a+b+c for a,b,c in product('P1','P12','P123')
             if b in (a, 'P', '2') and c in (b, 'P', '3')}
    require(set(panel.base) == paths, 'missing or unexpected schedule')
    for path, cost in panel.base.items():
        options = [g for g in (2, 3) if path[g] == str(g) and path[g-1] != 'P']
        for used in range(len(options)+1):
            for returns in combinations(options, used):
                fixed, error = cost + used*FEE, 0
                coeff = [(0, Fraction(0)) for _ in prices]
                for g, n in enumerate(queues, 1):
                    old, new = path[g-1:g+1]
                    u = panel.r[g, 'P' if g in returns else old]
                    v = panel.r[g, new]
                    require(type(u) is type(v) is int and min(u,v) > 0, 'batch rates')
                    if new != str(g):
                        fixed += n*min(u,v)
                        continue
                    i = 0 if len(prices) == 1 else g-1
                    require(u >= v and n*u >= prices[i][1]*SECOND, 'unsaturated or slower')
                    fixed += n*v - panel.b[g]
                    count, ratio = coeff[i]
                    coeff[i] = count+1, ratio+Fraction(v,u)
                    error += u  # Conservative upper bound on integer split penalty.
                yield Row(path[1] == '1', used, fixed, tuple(coeff), error)


def _gap(rival, target, scenario):
    """Lower bound on rival minus target. Each price and overlap is shared across plans."""
    value = rival.fixed - target.fixed - target.error
    for (m,f), (n,g), (lo,hi) in zip(rival.coefficients, target.coefficients,
                                       scenario.seconds, strict=True):
        slope = m-n-max(f-g, scenario.min_overlap*(f-g))
        value += SECOND*min(lo*slope, hi*slope)
    return value


def bounds(panel, scenario=COMMON):
    """Return conservative ns advantages for build, wait, build with 0, 1, 2 returns.

    Uses current panel.r in ns, even on a panel with newly measured batch times.
    A nonpositive bound does not by itself refute the proposed first action.
    """
    rows = list(_rows(panel, scenario))
    limits = []
    for budget, build in enumerate((True, False, True)):
        eligible = [r for r in rows if r.used <= budget]
        targets = [r for r in eligible if r.build_now == build]
        rivals = [r for r in eligible if r.build_now != build]
        # Each contrary plan may have its own witness. A positive minimum rules
        # out every contrary plan at every point in the price range.
        limits.append(floor(min(max(_gap(r,a,scenario) for a in targets) for r in rivals)))
    return tuple(limits)


def adverse(panel):
    """Exact wait-minus-build margins at 32, 5, 5 s and full overlap."""
    p = copy(panel)
    p.b = {g:t*SECOND for g,t in enumerate((32,5,5),1)}
    p.base = {path:cost+sum(p.b[g]-panel.b[g] for g in (1,2,3) if path[g] == str(g))
              for path,cost in panel.base.items()}
    return tuple(p.race(COMMON.queues, k)['margin_ns'] for k in range(3))


def verify():
    shifts = model.changes()
    panels = [Panel(key,changes) for key in model.CASES
              for changes in (dict.fromkeys(shifts,0),shifts)]
    require(len(panels) == 20, 'expected 20 cost tables')
    for p in panels:
        for g,(lo,hi) in enumerate(INDEPENDENT.seconds,1):
            require(lo*SECOND <= p.b[g] <= hi*SECOND, 'recorded price outside box')
    def minimum(scenario):
        return tuple(map(min,zip(*(bounds(p,scenario) for p in panels),strict=True)))
    common, independent = minimum(COMMON), minimum(INDEPENDENT)
    require(min(common+independent) > 0, 'missing strict margin')
    failures = [adverse(p) for p in panels]
    require(all(a < 0 and b < 0 < c for a,b,c in failures), 'adverse witness')
    return dict(tables=len(panels), common_ns=common, independent_ns=independent,
                adverse_wait_minus_build_ns=[(min(col),max(col)) for col in zip(*failures)])


if __name__ == '__main__':
    print(json.dumps(verify(),indent=2))
