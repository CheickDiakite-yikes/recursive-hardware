"""Attack the archive, work comparison and affine cost certificate separately."""

from fractions import Fraction
from pathlib import Path
import json
from unittest import TestCase
from zipfile import ZipFile

from compound import prices as p


class PriceAudit(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.summary = p.collect()

    def test_all_archived_results(self):
        v = self.summary
        self.assertEqual(v, json.loads(p.OUT.read_bytes()))
        self.assertEqual(
            [
                v[k]['n']
                for k in (
                    'full_search',
                    'full_hold',
                    'stop_at_rejection_search',
                    'qualified_hold',
                    'chains_search',
                    'chains_hold',
                )
            ],
            [288, 288, 283, 275, 264, 264],
        )
        self.assertEqual(v['hardware']['active_unique'], 175)
        self.assertEqual(v['hardware']['fit'], 286)
        q = v['shared_qualification']
        self.assertEqual(
            (
                q['chains_validation_ticks'],
                q['full_validation_ticks'],
                q['stop_validation_ticks'],
            ),
            (337935012, 393233026, 374117844),
        )
        self.assertEqual((q['chains_distinct_cores'], q['stop_distinct_cores']), (264, 283))
        self.assertEqual(v['chain_deadlines'], {'staged': 81, 'bank': 85})
        self.assertEqual(v['chains_search']['min_ticks'], [27926, 10058, 2])
        self.assertEqual(v['chains_hold']['min_ticks'], [50286, 10012, 2])
        self.assertEqual(sum(r['search_ticks'] for r in v['chains']), 25_929_127)
        self.assertEqual(sum(r['hold_ticks'] for r in v['chains']), 24_847_652)

    def test_worst_chain(self):
        v = self.summary
        self.assertEqual(v['min_one_pass']['stress_ns'], dict(seed=10038, margin_ns=1441654760))
        (row,) = [r for r in v['chains'] if r['seed'] == 10038]
        self.assertEqual(row['search_ticks'], 297345)
        self.assertEqual(row['stress_ns'], 1429760960)
        self.assertEqual(row['build_ns'], 8095771670)
        self.assertEqual(v['min_one_pass']['one_ns'], dict(seed=10050, margin_ns=3189007759))
        self.assertEqual(v['min_one_pass']['build_ns'], dict(seed=10038, margin_ns=8107665470))

    def test_delay_bound_and_counterexample(self):
        for key, cut in [('full_search', 10), ('full_hold', 7)]:
            frac = Fraction(self.summary[key]['min_per_op'][0])
            self.assertLess(cut, frac)
            self.assertLess(frac, cut + 1)
            self.assertGreater(Fraction(self.summary[key]['min_ratio'][0]), 1)

    def test_give_specialists_free_setup(self):
        v = self.summary
        ceiling = v['hardware']['bank']['build_hi']
        floor = v['hardware']['bank']['build_lo']
        for row in v['chains']:
            n = row['repeats']
            rate = row['search_ticks'] * p.TICK
            self.assertLess((n - 1) * rate, floor)
            self.assertGreater(n * rate, ceiling)
        for label, rate, n in [
            ('search', 25_929_127, 10),
            ('with_hold', 50_776_779, 5),
            ('stop_search', 28_131_780, 9),
            ('stop_with_hold', 54_152_246, 5),
        ]:
            self.assertEqual(v['strict_rounds_for_bank_vs_free_fleet'][label], n)
            self.assertLess((n - 1) * rate * p.TICK, floor)
            self.assertGreater(n * rate * p.TICK, ceiling)

    def test_corruption_in_an_intermediate_decision(self):
        # Keep the answer, cycles and all receipts unchanged. Alter one score.
        with ZipFile(p.ARCHIVE) as z:

            class Wrong:
                def read(self, name):
                    data = z.read(name)
                    if name == 'p10012/g1/search/bank/full.out':
                        return data.replace(b' 9109960 ', b' 9109961 ', 1)
                    return data

            with self.assertRaisesRegex(ValueError, 'unequal work'):
                p.pair(
                    Wrong(),
                    'p10012/g1/search',
                    ('fork/fixed_on', 'bank/full'),
                    ('216', 'all'),
                    [216],
                    p.read_cores(z),
                    104,
                    168,
                    (444302, 357016),
                    (1, 3),
                )

    def test_silent_readmission(self):
        # The held-out timing may be favorable even though the design was too large.
        with ZipFile(p.ARCHIVE) as z:
            base = 'p10018/g2'
            r = json.loads(z.read(base + '/admission.json'))
            self.assertEqual(r['reasons'], ['capacity'])
            r.update(local_ok=True, reasons=[])
            ids = r['prefix'] + [r['proposal']]
            with self.assertRaisesRegex(ValueError, 'incorrect qualification'):
                p.qualify(z, base, p.core(ids), p.core(r['prefix']), ids, r, p.read_cores(z))

    def test_bad_archive_and_missing_clock(self):
        with self.assertRaisesRegex(ValueError, 'archive digest'):
            p.collect(Path(__file__))
        with self.assertRaisesRegex(ValueError, 'missing placements'):
            p.route_bounds([{'seed': 7}])
        rows = [dict(seed=i, mhz=25, **p.LIMITS) for i in p.PLACE]
        rows[-1]['TRELLIS_COMB'] += 1
        with self.assertRaisesRegex(ValueError, 'hardware cap'):
            p.route_bounds(rows)

    def test_artificial_rival_tie_or_bad_price(self):
        with self.assertRaisesRegex(ValueError, 'cycle dominance'):
            p.comparison(1, 1, (2, 2), 1, {}, {})
        with self.assertRaisesRegex(ValueError, 'adverse placement'):
            p.comparison(1, 1, (3, 2), 1, dict(hi=Fraction(99)), dict(lo=Fraction(25)))
        with self.assertRaisesRegex(ValueError, 'hardware commands'):
            p.price_bounds([], 0, 0)
        v = dict(build_lo=2, one_lo=1, routes_lo=2)
        with self.assertRaisesRegex(ValueError, 'setup advantage lost'):
            p.charge([v, v], dict(build_hi=4, step_hi=5, one_hi=1), 2)
