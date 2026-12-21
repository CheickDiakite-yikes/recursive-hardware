import unittest
from bootstrap.isa import move, target, rewrite, oracle, rd, unit, read_guest
from bootstrap.experiment import parse, fit
from bootstrap.units import evaluate
from analysis.self_controls import advance, flat, reuse

# Two short chains on different registers. No hand-specified guest call sites.
A = [(1<<20)|(1<<15)|(2<<7)|19, (3<<20)|(2<<15)|(7<<12)|(2<<7)|19]
B = [(1<<20)|(4<<15)|(5<<7)|19, (3<<20)|(5<<15)|(7<<12)|(5<<7)|19]


class SelfMining(unittest.TestCase):
    def test_relocations(self):
        for delta in range(-1024,1024):
            for insn in (0x621063, 111):
                self.assertEqual(target(0, move(insn,delta)), delta)
        new = rewrite([move(99,3), *A, move(111,-3)], [258], 0)
        self.assertEqual(target(0,new[0]), 2)
        self.assertEqual(target(2,new[2]), 0)
        self.assertEqual(advance([0,1,2,3],258),[0,1,3])

    def test_forbid_interior_entry_and_nonlocal_address(self):
        with self.assertRaises(ValueError):
            rewrite([*A,move(111,-1)], [2], 0)
        for op in (0x67,0x17,0x2000033,0x2b,0x0080006f):
            with self.assertRaises(ValueError):
                oracle([op],[1],0)

    def test_reject_false_dependencies_and_overlaps(self):
        self.assertEqual(oracle([A[0],A[0]],[1]*2,0), [])
        self.assertEqual(oracle([A[0],0x30023],[1]*2,0), [])
        with self.assertRaises(ValueError):
            rewrite(A+[A[-1]],[2,258],0)

    def test_shared_mapping(self):
        a = flat(A+B,[7]*4,1)
        code, sites = reuse(A+B, a['units'])
        self.assertEqual([rd(w) for w in code],[2,5])
        self.assertEqual([w>>25 for w in code],[0,0])
        self.assertEqual(sites,[(2,0),(514,0)])
        self.assertEqual(evaluate(a['units'][0]['expr'],0xffffffff,0,[]),0)
        self.assertEqual(evaluate(a['units'][0]['expr'],6,0,[]),3)

    def test_hierarchy_and_third_input(self):
        code = rewrite(A+[A[-1]], [2],0)
        u = unit(A,2)
        self.assertEqual(evaluate(unit(code,2)['expr'],5,0,[u]),2)
        op = (3<<20)|(1<<15)|(2<<7)|51
        more = (4<<20)|(2<<15)|(2<<7)|51
        self.assertEqual(oracle([op,more],[2,2],0),[])

    def test_trace_corruption(self):
        log = 'E 2 0 0 0 0\nE 7 0 8 1 0\nP 256 1\nM 8 7 15 1 0 0 0 0 1 0'
        self.assertEqual(parse(log,b'',256,[19],[],[])['cycles'],8)
        for bad in (log.replace('15 1','16 1'), log.replace('E 7 0','E 7 2'),
                    log.replace('P 256 1','P 256 2'),log.replace('1 0 0 0 0 1','1 1 1 0 0 1')):
            with self.assertRaises(ValueError):
                parse(bad,b'',256,[19],[],[])
        self.assertFalse(fit([]))
        with self.assertRaises(ValueError):
            read_guest(b'')
