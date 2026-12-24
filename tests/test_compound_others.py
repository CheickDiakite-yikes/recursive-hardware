from fractions import Fraction
import json
from unittest import TestCase
from zipfile import ZipFile

from compound import others as o


class OtherBounds(TestCase):
    def test_reconstruct(self):
        r = o.collect()
        self.assertEqual(r, json.loads(o.OUT.read_bytes()))
        paper = o.OUT.with_name('OTHERS.md').read_text()
        for row in r['pulse'].values():
            gap = row['margin_ticks_by_min_wired']
            self.assertIn(f"| {row['fixed_max_ticks']:,} | {gap['1']:,} | {gap['2']:,} |", paper)
        self.assertEqual(r['clock']['minimum_necessary_wired_hz'], 88058936)
        for k, expected in [('1',394435), ('2',1103865)]:
            self.assertEqual(min(c['margin_ticks_by_min_wired'][k]
                                 for n,c in r['pulse'].items() if n!='zero'),expected)
        d = r['rewire']
        self.assertEqual(sum(sum(h['search_gains']) for h in d['histories'].values()),1144)
        self.assertFalse(d['histories']['2']['complete'])
        self.assertEqual(d['ideal_transfer_only_loss_ns'],13290340)
        b = d['minimum_integer_bytes_per_s_to_win']
        self.assertLess(Fraction(d['smallest_image_bytes']*10**9,b), d['fixed_ns'])
        self.assertGreaterEqual(Fraction(d['smallest_image_bytes']*10**9,b-1), d['fixed_ns'])

    def test_corrupt_search_clock(self):
        with ZipFile(o.PULSE) as z:
            path = 'pen_optical-s-3-1-3/'
            r = json.loads(z.read(path+'complete.json'))['record']
            data = z.read(path+'trace')
        r['rounds'][0]['search'] -= 1
        with self.assertRaisesRegex(ValueError,'search marker'):
            o.markers(data,r,[0,4,6,7,39],[3],3)

    def test_smallest_penalty_not_fastest_wired(self):
        # The first stage has the cheapest wired time, the last has the
        # smallest difference. A tie is insufficient for strict dominance.
        w,p = [7,8,9,10],[2,3,4,9]
        self.assertEqual(o.oracle(w,p,18)['1'],1)
        with self.assertRaisesRegex(ValueError,'catch fixed'):
            o.oracle(w,p,19)

    def test_break_each_bound(self):
        # 500 ticks take 20,000 ns. Exactly 200 bytes also take 20,000 ns.
        for size,price in [(200,20001),(201,20000)]:
            with self.assertRaisesRegex(ValueError,'free execution'):
                o.barrier(500,size,price)
        self.assertEqual(o.barrier(500,201,20001)['ideal_transfer_only_loss_ns'],100)
