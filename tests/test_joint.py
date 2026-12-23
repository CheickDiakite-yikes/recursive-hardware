from random import Random
from unittest import TestCase

from journal.windows import joint as j


class JointTests(TestCase):
    def test_extra_costs_exhaust_the_same_margin(self):
        data=j.collect()
        for name,margin in [('earlier',395840810),('new',368955410)]:
            row=data[name]['rows'][3]
            self.assertEqual(row['percent'],95)
            self.assertEqual(row['margin_ns'],margin)
            self.assertEqual(row['with_200ms_ns'],margin-400000000)
            _,p,_=next(item for item in j.samples(name=='new') if item[0]==row['table'])
            for diff in (-1,0,1):
                race=j.enumerate_bills(p,(j.X,0,j.LATE),(p.b[1]*95//100,0,p.b[3]),
                                       margin//2+diff)
                self.assertEqual(race['margin'],-2*diff)

    def test_other_futures_cannot_beat_bound(self):
        r=Random(631708)
        for fresh in (False,True):
            for _,p,_ in j.samples(fresh):
                for i in range(6):
                    queues=tuple(r.randrange(1_000_001) for _ in range(3))
                    windows=tuple(r.randrange(p.b[g]+1) for g in (1,2,3))
                    q=r.randrange(586443792)
                    lower=j.guarantee(p,queues[0],windows[0],q)
                    actual=j.enumerate_bills(p,queues,windows,q)
                    self.assertGreaterEqual(actual['margin'],lower)
                    match=j.enumerate_bills(p,(queues[0],0,j.LATE),(windows[0],0,p.b[3]),q)
                    self.assertEqual(match['margin'],lower)

    def test_missing_switch_cost_breaks_pair(self):
        _,p,_=next(j.samples(False))
        p.base['P122']+=p.c-j.FEE-p.a+1
        with self.assertRaisesRegex(ValueError,'pairing bound'):
            j.verify_panel(p,1)
