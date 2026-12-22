"""Controls for schedule assembly, tie handling, certificates and overlap."""
import json
from fractions import Fraction
from random import Random
import unittest

from . import compare as c
from . import volume as v
from .decision import two_gaps
from .overlap import hide


class Comparison(unittest.TestCase):
    def test_census(self):
        plans = c.paths()
        self.assertEqual(len(set(plans)), 34)
        self.assertEqual([p for p in plans if not c.early(p)],
                         ['0000', '000P', '00PP', '0PPP', 'PPPP'])
        self.assertEqual(list(c.pieces('PP2P')),
                         [('P', 's-0-2'), ('2', 'w-2-2-1'), ('P', 's-3-1')])
        with self.assertRaises(ValueError):
            list(c.pieces('0021'))  # cannot newly install a stale prefix

    def test_reload_even_when_cached(self):
        prices = {'P': 1100, '2': 2300}
        boards = {h: dict(hz=25_000_000, bytes=n) for h, n in [('P', 150), ('2', 73)]}
        job = dict(path='PP2P', loads='P2P', ticks={'P': 20000, '2': 9000}, extra=[1, 2, 3])
        for ready, fee, volume in [(False, 3400, 373), (True, 2300, 223)]:
            a, b, built, size, work, xfer, _ = c.charge(job, 19, prices, boards, 10, ready)
            self.assertEqual((built, size, work, xfer), (fee, volume, 29000*40, volume*100))
            self.assertEqual((a, b), (19+fee+volume*100+29000*40, [40, 80, 120]))

    def test_bad_increment(self):
        row = json.loads(c.DATA.read_bytes())['cases']['pen_optical']
        row['runs']['w-0-0-4'][2]['ticks'] += 1
        with self.assertRaisesRegex(ValueError, 'wrong extrapolation'):
            c.schedules(row)

    def test_envelope_against_grid(self):
        rng = Random(123)
        for _ in range(100):
            # All nonparallel lines intersect by 40, even with half-unit slopes.
            lines = {i: (rng.randrange(21), Fraction(rng.randrange(9), 2)) for i in range(8)}
            lines[8] = lines[0]
            env = c.envelope(lines)
            for n in range(43):
                actual = [e['path'] for e in env if e['first'] <= n and
                          (e['last'] is None or n <= e['last'])]
                self.assertEqual(sorted(actual), c.at(lines, n))

    def test_joint_tie(self):
        env = c.envelope({'x': (0, 4), 'y': (2, 3), 'z': (4, 2)})
        self.assertIn({'path': 'y', 'first': 2, 'last': 2}, env)

    def test_corrupt_proof(self):
        r = json.loads(c.OUT.read_bytes())['cases']['pen_semeion']['scenarios']['cold'][3]
        data = v.charges(r)
        cert = json.loads(v.CERT.read_bytes())['cases']['pen_semeion'][3]
        v.verify(data, cert)
        for field in ('upper', 'least'):
            with self.assertRaises(ValueError):
                v.verify(data, {**cert, field: cert[field]+1})
        with self.assertRaisesRegex(ValueError, 'dual coefficient'):
            v.verify(data, {**cert, 'multipliers': {}})

    def test_reject_invalid_work(self):
        for q in [(0, 0), (0, -1, 0), (True, 1, 0), (1.1, 0, 0)]:
            with self.assertRaises(ValueError):
                v.winners({'x': (0, [0, 1, 0])}, q)

    def test_overlap_all_small_splits(self):
        for duration in range(18):
            for old in range(1, 7):
                for new in range(1, 7):
                    for n in range(12):
                        time, count = min((max(duration, m*old)+(n-m)*new, m)
                                          for m in range(n+1))
                        self.assertEqual(hide(duration, old, new, n),
                                         (duration+n*new-time, count))

    def test_mixture_and_false_unique_winner(self):
        data = {'0022': (0, [1, 1, 4]), 'PPPP': (0, [1, 2, 1])}
        r = two_gaps(data)
        self.assertEqual((r['p0'], r['regret_ns']), ('1/4', '75000'))
        with self.assertRaisesRegex(ValueError, 'tied winner'):
            two_gaps({**data, '0123': data['0022']})

class Concurrent(unittest.TestCase):
    def test_bounds_and_broken_premises(self):
        from . import robust as r
        for n in range(101):
            a = Fraction(n, 100)
            lo, hi = r.band(a)
            self.assertGreaterEqual(hi-lo, 1000)
            self.assertGreater(min(r.guarantee(a)), 30_000_000)
        data = {'P': 18550, '0': 53000, '1': 40800, '2': 17350}
        r.validate_rates(data, 2)
        for k, x in [('P', 18200), ('1', 18549), ('2', 17401), ('2', 17299)]:
            with self.assertRaises(ValueError):
                r.validate_rates({**data, k: x}, 2)
        m = json.loads(c.OUT.read_bytes())['cases']['pen_optical']['scenarios']['ready'][0]
        table = v.charges(m)
        a, b = table['0000']
        with self.assertRaisesRegex(ValueError, 'premium'):
            r.validate_prices({**table, '0000': (table['PPPP'][0], b)}, 9_000_000_000, 18_000_000_000)

    def test_batchwise_bound_against_integer_splits(self):
        # Exhaust small jobs with heterogeneous batch rates. A deliberately
        # slower old processor must never beat this relaxed savings bound.
        from itertools import product
        times = [(740, 46), (850, 50), (790, 48)]
        for items in product(times, repeat=4):
            for overlap in (0, 740, 780, 1650, 4000):
                gross = max(min(overlap, sum(u for u,_ in items[:m])) +
                            sum(d for _,d in items[m:]) for m in range(5))
                self.assertLessEqual(gross, 4*50+overlap*(1-Fraction(50,850)))
