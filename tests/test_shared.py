"""Adversarial tests for theorem assumptions, evidence and placement."""
import copy
import json
import unittest
import zipfile
from itertools import product
from fractions import Fraction
from shared.audit import read_arm
from shared.export import ARCHIVE
from shared.solver import brute,coverage,greedy,parse,value,strict,feasible
from shared.exchange import residual
from shared.chip import CFG
from shared.loop import verify_choice,packed
from shared.migration import fixed,canon,bind
from shared.transfer import check_output,panel
from shared.weighted import extrema,theory


class SharedTests(unittest.TestCase):
    def test_earlier_guarantee_stops(self):
        ws=strict(CFG)
        v,tr=greedy(ws,3)
        best=brute(ws,3)
        self.assertEqual((v,best['score'],best['legal']),(75,102,2925))
        self.assertLess(v*4,3*best['score'])
        self.assertEqual([t['ties'] for t in tr],[1]*3)
        self.assertEqual(coverage(ws,3)['score'],best['score'])

    def test_paid_prerequisite(self):
        w=(1,2,3,4)
        self.assertFalse(feasible(w,set(),'tree'))
        self.assertTrue(feasible(w,{(2,3)},'tree'))
        self.assertEqual(brute({w:1},1)['score'],2)
        self.assertEqual(brute({w:1},1,'direct')['score'],3)
        self.assertEqual(brute({w:1},2)['score'],3)
        self.assertEqual(parse((1,1,1,1),{(1,1)})[0],2)

    def test_complements(self):
        w={(1,2,3,4):1}
        a,b,c=(1,2),(2,3),(3,4)
        self.assertEqual(value(w,{a,b}),value(w,{b}))
        self.assertGreater(value(w,{a,b,c}),value(w,{b,c}))
        with self.assertRaises(ValueError):coverage(w,1)

    def test_ten_letter_exchange_failure(self):
        w={tuple(range(10)):1}
        S={(3,4,5,6)}
        O={(0,1,2,3),(4,5),(6,7,8,9)}
        self.assertEqual(value(w,O),7)
        self.assertTrue(all(value(w,S|{t})==3 for t in O))

    def test_weighted_exchange(self):
        for weights in product(range(1,6),repeat=3):
            w={(0,1,i+2):n for i,n in enumerate(weights)}
            best,r=residual(w,1)
            self.assertEqual(r,int(2*max(weights)<sum(weights)))
            self.assertEqual(best,coverage(w,1)['score'])
        self.assertEqual(residual({(0,0,0):7,(0,0,1):5},1),(14,0))

    def test_peak(self):
        self.assertAlmostEqual(extrema(3)['alpha'],(7+12**.5)/37)
        self.assertAlmostEqual(extrema(4)['alpha'],.19743456954215616)
        self.assertEqual(theory(.5,3),1/6)

    def test_register_reuse_and_wrong_shift(self):
        u=fixed([3])[0]
        code=u['words'][:]
        code[1]=(code[1]&~(31<<15))|(6<<15)
        path,links=bind(code,[u])
        self.assertEqual(len(path),1)
        self.assertEqual(links[0][3:5],[6,6])
        self.assertEqual(bind(code,fixed([2]))[0],code)
        self.assertNotEqual(canon(u['expr'],[6,7]),canon(u['expr'],[6,6]))

    def test_reject_changed_clock_and_dead_transaction(self):
        with zipfile.ZipFile(ARCHIVE) as z:
            p='closed/parent/try0/search/'
            raw=z.read(p+'arm1.out')
            ops=z.read(p+'ops1.bin')
            self.assertEqual(read_arm(raw,ops)['cycles'],21677)
            with self.assertRaises(ValueError):read_arm(raw.replace(b'M 21677 ',b'M 21676 '),ops)
            with self.assertRaises(ValueError):read_arm(raw,ops[:-28])

    def test_reject_altered_proposal_or_score(self):
        with zipfile.ZipFile(ARCHIVE) as z:
            x=json.loads(z.read('closed/parent/complete.json'))['next']
        a=x['search']['arms'][1]
        w={tuple(w):n for w,n in x['words']}
        verify_choice(a,w)
        for i in [1,-3,-2,-1]:
            b=copy.deepcopy(a)
            b['events'][i][1]^=1
            with self.assertRaises((KeyError,ValueError)):verify_choice(b,w)
        with self.assertRaises(ValueError):packed({(1,2,3):0})
        with self.assertRaises(ValueError):packed({(1,2,1024):1})

    def test_constrained_orientation(self):
        w=dict(panel())['q3i0']
        e=[[2,0],[3,1025],[4,3],[3,2049],[4,3],[3,1026],[4,2],[7,8]]
        self.assertEqual(check_output('prefix',e,w),8)
        self.assertEqual(value(w,{(1,1),(1,2),(2,1)}),10)
        with self.assertRaises(ValueError):check_output('exact',e,w)
