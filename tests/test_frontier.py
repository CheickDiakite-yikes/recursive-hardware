import unittest
import random
from frontier.audit import audit, representatives
from frontier.census import exact, intervals, moves, types
from frontier.plan import forecast, optimal, check_schedule
from frontier.study import check_dp
from frontier.witness import words


class Boundary(unittest.TestCase):
    def test_nonhereditary(self):
        # The head reads A and B, no D. Its full prefix is legal, its suffix is not.
        self.assertEqual(intervals((6,3,5)), (0,2,2))
        self.assertEqual(list(moves((3,5))), [])
        self.assertEqual(exact((6,3,5))[0],(0,2,2))

    def test_tight(self):
        best,early,worst=exact((1,1,3,1,5,1))
        self.assertEqual(best,early)
        self.assertEqual((best[2],worst[2]),(4,3))
        self.assertEqual(optimal(words(),[1]*6,2)[2],(4,[3,771]))

    def test_small(self):
        for n in range(1,7):
            total=0
            for s in types(n):
                total+=1
                opt,early,late=exact(s)
                self.assertEqual(opt,intervals(s))
                self.assertEqual(opt,early)
                self.assertTrue(all(3*a<=4*b for a,b in zip(opt,late)))
            self.assertEqual(total,representatives(n))

    def test_competing_frequencies(self):
        # Concrete legal RV32 register words, with end-of-chain barriers.
        rng=random.Random(9014)
        def add(a,b):
            return b<<20|a<<15|5<<7|51
        for _ in range(120):
            code,counts=[],[]
            for _ in range(rng.randrange(1,6)):
                n=rng.randrange(2,12)
                code.append(add(rng.randrange(5,9),rng.randrange(5,9)))
                code.extend(add(5,rng.choice([0,0,5,6,7,8])) for _ in range(n-1))
                code.append(55)
                counts.extend([rng.randrange(0,17)]*n+[0])
            dp=optimal(code,counts,4)
            plan=forecast(code,counts,4)[0]
            for k in range(5):
                self.assertEqual(sum(x['score'] for x in plan[:k]),dp[k][0])

    def test_reject_invalid_schedule_and_profile(self):
        with self.assertRaises(ValueError):
            check_schedule(words(),words(),[0])
        with self.assertRaises(ValueError):
            optimal(words(),[1,2,1,1,1,1],3)
        with self.assertRaises(ValueError):
            check_dp('E 2 0 0 0 0\nE 7 6 1 2 3',words(),[1]*6,3)

    def test_archive(self):
        d=audit()
        self.assertEqual((d['forks'],d['cores']),(21,8))
        self.assertEqual(d['hardware']['costs'][1]['cover'][-1]%256,4)
        self.assertEqual(d['hardware']['rows'][4]['hits'][0],0)
        self.assertNotEqual(d['proof']['correct'],d['proof']['mutant'])
