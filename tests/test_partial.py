"""Try to falsify the worst-case overlap result with a second computation."""
from fractions import Fraction
from itertools import combinations, product
from random import Random
from unittest import TestCase

from journal.return_check import elapsed
from journal.windows import partial as w


def race(p, queues, windows, budget, h=0):
    """Price all 13 plans with convex integer splits and all legal returns.

    This route never uses the algebraic credits, matched suffixes or peaks.
    """
    prices = {}
    for path, cost in p.base.items():
        options = []
        for g, (n, a) in enumerate(zip(queues, windows), 1):
            old, new = path[g-1:g+1]
            b = p.b[g] if new == str(g) else 0
            v = p.r[g, new]
            t = elapsed(n, p.r[g, old], v, b, a if b else 0)
            cost += t-b
            if b and old != 'P':
                options.append(elapsed(n, p.r[g, 'P'], v, b, a)+w.FEE+h-t)
        cost += min(sum(s) for i in range(budget+1) for s in combinations(options, i))
        prices[path] = cost
    wait, build = [min(c for path, c in prices.items() if path[1] == action)
                   for action in 'P1']
    return wait-build


class TestPartial(TestCase):
    def test_results(self):
        record = w.verify()
        self.assertEqual(record['tables'], 20)
        self.assertEqual(record['witness_slack_ns'], 1_069_385_748)
        self.assertEqual(record['first_table'], 'longer_A3')
        self.assertEqual(record['last_table'], 'longer_B3')
        self.assertEqual(Fraction(record['first_fraction']), Fraction(15865917367,17145862586))
        self.assertEqual(Fraction(record['last_fraction']), Fraction(3575781900,31077260417))
        self.assertEqual(record['tables_with_larger_partial_loss'], 8)
        self.assertEqual(record['largest_rounding_change_ns'], 48_400)
        self.assertEqual(record['worst_at_10_percent_ns'], 238_275_819)
        self.assertEqual(record['worst_at_12_percent_ns'], -78_198_430)

    def test_costs_and_attainment(self):
        rng = Random(935727)
        for name, p in w.panels():
            full = tuple(p.b.values())
            mixed = tuple(rng.randrange(b+1) for b in full)
            for budget in range(3):
                for h, windows in [(0,full), (0,(0,0,0)), (33_400,mixed),
                                   (2_000_000_000,(full[0],full[1],0)),
                                   (10**12,(0,full[1],full[2]))]:
                    x = rng.randrange(250_000)
                    value = w.minimum(p, x, windows, budget, h)
                    empty = race(p, (x,0,0), windows, budget, h)
                    busy = race(p, (x,w.N,w.N), windows, budget, h)
                    self.assertEqual(value, min(empty,busy), (name, windows, budget, h))
                    for y, z in [(rng.randrange(200_000),rng.randrange(300_000)),(10**10,1)]:
                        self.assertLessEqual(value, race(p, (x,y,z), windows, budget, h))

    def test_first_inversion(self):
        for name, p in w.panels():
            a2, a3 = (w.peak(p,g)[1] for g in (2,3))
            for x, budget, h in product([0,w.X,150_000,10**7], range(3), [0,33_400,10**12]):
                a = w.first_window(p, x, budget, h)
                def win(t):
                    return w.minimum(p, x, (t,a2,a3), budget, h)>0
                if a is None:
                    self.assertFalse(win(p.b[1]), name)
                else:
                    self.assertTrue(win(a), name)
                    if a:
                        self.assertFalse(win(a-1), name)

    def test_final_boundary(self):
        p = dict(w.panels())['longer_B3']
        t = 3_575_781_900
        for a in (t-1,t,t+1):
            windows = p.b[1],p.b[2],a
            self.assertEqual(race(p,(w.X,w.N,w.N),windows,1), t-a)

    def test_peak_against_every_tiny_window(self):
        class Tiny:
            pass
        p = Tiny()
        for old, v, lag in product(range(2,7), range(1,6), range(1,6)):
            if v >= old:
                continue
            p.r = {(2,'P'):old, (2,'1'):old+lag, (2,'2'):v}
            for b in range(35):
                p.b = {2:b}
                expected = max(w.delta(p, 2, a) for a in range(b+1))
                self.assertEqual(w.peak(p, 2)[0], expected)

    def test_reject_changed_costs_and_invalid_windows(self):
        p = dict(w.panels())['longer_A3']
        for window in [(-1,0,0), (0,0,p.b[3]+1), (0,1.5,0), (0,0)]:
            with self.assertRaisesRegex(ValueError, 'available windows'):
                w.minimum(p, 1, window, 2)
        with self.assertRaisesRegex(ValueError, 'extra charge'):
            w.minimum(p, 1, (0,0,0), 2, -1)
        with self.assertRaisesRegex(ValueError, 'return budget'):
            w.minimum(p, 1, (0,0,0), 3)
        p.base['P123'] += 10**12
        with self.assertRaisesRegex(ValueError, 'busy-queue'):
            w._witness_slack(p)
