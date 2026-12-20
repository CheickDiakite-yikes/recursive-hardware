import sys,unittest,tempfile
from pathlib import Path
sys.path[:0]=['tools','adaptive','analysis']
from oracle import SMOKE,FAULT,verify,tasks,validate,truth,check
from hardware import generate
from fork import check_metrics
from audit import parse
from run import solve,scores
from smoke import smoke

class Study(unittest.TestCase):
    def test_missing_or_wrong(self):
        with self.assertRaises(ValueError):verify([], [SMOKE],0)
        with self.assertRaises(ValueError):check(FAULT,0x030711)
        with self.assertRaises(ValueError):truth(0,-1,0)
        with self.assertRaises(ValueError):generate(8)
    def test_labels(self):
        for ts in ([dict(target=1,answer=1)],[1,1],[True],[],[2**32]):
            with self.assertRaises(ValueError):validate(ts)
    def test_broken_verifier(self):
        def challenge(fn):
            if not fn(SMOKE) or fn(FAULT):raise ValueError('verifier failed challenge')
        challenge(lambda t:all((t>>i&1)==((i&1)^((i>>1)&1) if i&8 else ((i>>1)&1)&((i>>2)&1)) for i in range(16)))
        with self.assertRaises(ValueError):challenge(lambda t:True)
    def test_dead_and_stalled(self):
        m=[20,1,21,5,0,0,1,2,6,0]
        check_metrics(m,0,1,True)
        with self.assertRaises(ValueError):check_metrics(m,1,1,True)
        m[-1]=1
        with self.assertRaises(ValueError):check_metrics(m,0,1,True)
    def test_bad_clock(self):
        with self.assertRaises(ValueError):parse('E 2 0 0\nM 10 100 111 2 0 0 1 2 1 0',0)
    def test_wrong_writeback(self):
        with self.assertRaises(ValueError):parse('E 2 0 0\nX 1 2 1 1 0 0 1 3\nM 10 1 11 2 1 1 1 2 1 0',1)
    def test_smoke(self):
        self.assertEqual(SMOKE,0x66c066c0)
        self.assertEqual(SMOKE^FAULT,0x88008800)
        self.assertEqual(truth(3,7,17),SMOKE)
        self.assertEqual(len(set(tasks(173))),4)
    def test_pruning_and_rank(self):
        self.assertEqual(solve(0xaaaaaaaa^7)[1],0)
        self.assertEqual(solve(0x69969669)[1],1)
        self.assertEqual([scores(210,n*175,1)[-1] for n in (1,2)],[(7,2),(7,4)])
