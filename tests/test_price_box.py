"""Compare price-box guarantees with exact integer service at all corners."""
from fractions import Fraction
from itertools import product
from unittest import TestCase

from journal.return_check import elapsed
from journal.returns import FEE, Panel, model
from journal.windows import box


def direct(panel, queues, prices, overlaps):
    # Independently optimize the integer split by binary search. For each
    # path, take the largest positive savings from a temporary return first.
    times = {'1':[None]*3, 'P':[None]*3}
    for path, total in panel.base.items():
        gains = []
        for g,(n,b,t) in enumerate(zip(queues,prices,overlaps,strict=True),1):
            old, new = path[g-1:g+1]
            u,v = panel.r[g,old], panel.r[g,new]
            if new != str(g):
                total += n*min(u,v)
                continue
            bill = elapsed(n,u,v,b,t*b)
            total += bill-panel.b[g]
            if old != 'P':
                staged = elapsed(n,panel.r[g,'P'],v,b,t*b)+FEE
                gains.append(max(0,bill-staged))
        gains.sort(reverse=True)
        best = times[path[1]]
        for k in range(3):
            time = total-sum(gains[:k])
            if best[k] is None or time < best[k]:
                best[k] = time
    return tuple(w-b for w,b in zip(times['P'],times['1']))


class PriceBoxTests(TestCase):
    def test_recorded_limits(self):
        result = box.verify()
        self.assertEqual(result['common_ns'], (91_382_398,498_460_623,103_205_750))
        self.assertEqual(result['independent_ns'], (140_452_894,230_099_503,299_406_753))
        self.assertEqual(result['adverse_wait_minus_build_ns'][0],(-1_654_250_800,-1_556_274_200))

    def test_corners_and_counterexample(self):
        changes = model.changes()
        for key,shift in product(model.CASES, [dict.fromkeys(changes,0),changes]):
            p = Panel(key,shift)
            for case in (box.COMMON,box.INDEPENDENT):
                lower = box.bounds(p,case)
                size = len(case.seconds)
                for price in product(*case.seconds):
                    bills = tuple(v*box.SECOND for v in price)*(3//size)
                    for overlap in product((case.min_overlap,1), repeat=size):
                        a,b,c = direct(p,case.queues,bills,overlap*(3//size))
                        self.assertTrue(all(g >= l for g,l in zip((a,-b,c),lower)),
                                        (key,price,overlap,a,b,c,lower))
            bills = tuple(t*box.SECOND for t in (32,5,5))
            self.assertEqual(box.adverse(p),direct(p,box.COMMON.queues,bills,(1,1,1)))

    def test_interior_rounding_and_changed_rates(self):
        p = Panel('A3',model.changes())
        case = box.INDEPENDENT
        before = box.bounds(p,case)
        p.r[1,'1'] += 40
        lower = box.bounds(p,case)
        self.assertNotEqual(before,lower)
        a,b,c = direct(p,case.queues,(9_312_083_999,7_100_000_003,16_010_000_023),
                       (Fraction(97,100), Fraction(20,21), Fraction(999,1000)))
        self.assertTrue(all(g >= l for g,l in zip((a,-b,c),lower)))

    def test_fail_closed(self):
        p = Panel('B5',model.changes())
        with self.assertRaisesRegex(ValueError,'unsaturated'):
            box.bounds(p,box.COMMON._replace(queues=(1,100_000,100_000)))
        with self.assertRaisesRegex(ValueError,'overlap'):
            box.bounds(p,box.COMMON._replace(min_overlap=Fraction(11,10)))
        original = p.r[2,'2']
        p.r[2,'2'] = p.r[2,'P']+1
        with self.assertRaisesRegex(ValueError,'slower'):
            box.bounds(p)
        p.r[2,'2'] = original
        del p.base['PP23']
        with self.assertRaisesRegex(ValueError,'schedule'):
            box.bounds(p)
