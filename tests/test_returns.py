"""Adversarial and independent checks for the two extremal futures."""
from fractions import Fraction
from itertools import product
import json
from random import Random
from unittest import TestCase

from journal import returns as s
from journal import return_check


class ReturnTests(TestCase):
    def test_independent_ledgers(self):
        independent = return_check.verify()
        all_data = s.collect()
        self.assertEqual(all_data, json.loads(s.OUT.read_bytes()))
        summary = all_data['summary']
        self.assertEqual(len(all_data['records']), independent['panels'])
        self.assertEqual(summary['guaranteed_build_from']['without'], independent['no_return_batches'])
        self.assertEqual(summary['guaranteed_build_from']['each_gap'], independent['repeated_return_batches'])
        self.assertEqual(summary['guaranteed_build_from']['shared'], independent['shared_batches'])
        self.assertEqual(summary['shared_slack_ns'], independent['shared_slack_ns'])
        self.assertEqual(summary['fee_interval_ns'], [independent['window_lower_ns'],
                                                     independent['window_upper_ns']])
        for key, other in [('ordinary_return_ns','ordinary_return_ns'),
                           ('surcharge_tie_ns','temporary_surcharge_ns'),
                           ('split_wait_ns','one_return_split_ns'),
                           ('burst_build_ns','one_return_burst_ns')]:
            self.assertEqual(summary[key], independent[other])
        for r in all_data['records'].values():
            p = Fraction(r['build_probability'])
            u, v = r['without_ns']
            self.assertEqual(p*(-v), (1-p)*u)
            self.assertEqual(p*(-v), Fraction(r['regret_ns']))

    def test_integer_split_including_ties(self):
        for u in range(1,9):
            for v,n,b in product(range(1,u+1),range(10),range(42)):
                brute = min(max(0,m*u-b)+(n-m)*v for m in range(n+1))
                self.assertEqual(s.service(n,u,v,b), brute)
        with self.assertRaises(ValueError):
            s.credit(2,3,4)

    def test_adversarial_queues(self):
        rng = Random(44279)
        changes = s.model.changes()
        for shift,key in product((changes,dict.fromkeys(changes,0)),s.model.CASES):
            panel = s.Panel(key,shift)
            y0 = panel.b[2]//panel.r[2,'P']
            for y in [0,1,y0-1,y0,y0+1,s.TAIL,10**11]+[rng.randrange(800000) for _ in range(15)]:
                x,z = rng.randrange(150000),rng.choice([0,1,10**9,rng.randrange(500000)])
                for h in (None,0,33400,panel.delta-s.FEE-1,panel.delta-s.FEE,10**11):
                    lo,hi = sorted(panel.ends(x,h))
                    v = panel.race((x,y,z), 0 if h is None else 2, h or 0)['margin_ns']
                    self.assertLessEqual(lo,v)
                    self.assertLessEqual(v,hi)
                    if h is not None:
                        l1,h1 = panel.shared_ends(x,h)
                        middle = panel.race((x,y,z),1,h)['margin_ns']
                        self.assertLessEqual(l1,middle)
                        self.assertLessEqual(middle,h1)
                        values = [panel.race((x,t,s.TAIL-t),1,h)['margin_ns']
                                  for t in (0,s.TAIL//2,s.TAIL)]
                        self.assertEqual((l1,h1),(min(values),max(values)))

    def test_one_budget_is_different(self):
        panel = s.Panel('A3',s.model.changes())
        charges = [panel.race((50000,100000,100000),i) for i in range(3)]
        self.assertLess(charges[1]['margin_ns'],0)
        self.assertGreater(charges[2]['margin_ns'],0)
        self.assertGreater(panel.race((50000,200000,0),1)['margin_ns'],0)

    def test_exact_price_endpoints(self):
        changes = s.model.changes()
        for shift,x,tie in ((dict.fromkeys(changes,0),13292,26238),(changes,13293,38198)):
            panel = s.Panel('B1',shift)
            for step in (-1,0,1):
                r = panel.race((x,s.TAIL,0),2,tie+step)
                self.assertEqual(r['margin_ns'],-step)
                self.assertEqual(len(r['winners']),1+(step==0))

    def test_modified_suffix_disqualifies_certificate(self):
        p = s.Panel('A3',s.model.changes())
        p.base['PP23'] += 1
        with self.assertRaisesRegex(ValueError, 'third decision interaction'):
            p.check_suffixes()
        p = s.Panel('B1',s.model.changes())
        p.r[2,'1'] = p.r[2,'P']-1
        with self.assertRaisesRegex(ValueError, 'stale ordering'):
            p.check_suffixes()
