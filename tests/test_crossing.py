import json
from fractions import Fraction as F
from pathlib import Path
from unittest import TestCase
from crossing.archive import encode,decode
from crossing.model import BOX,WORDS,COST,simulate,series,train,oracle,price,TEST
from crossing.frontier import trace,literal
from crossing.fork import ROWS
from crossing.odds import decide,line,hull
from crossing.dispatch import minimize,equal_ops


class Crossing(TestCase):
    def test_swap(self):
        self.assertEqual(len(BOX),17)
        self.assertTrue(all(len(set(a)^set(b))==2 for a,b in zip(BOX,BOX[1:])))
        for h,l in [(7,3),(6,5),(3,2)]:
            self.assertEqual(oracle(h,l),min(price(BOX[i],h,l) for i in [0,16]))
        p=train()['learned']['policy']
        for s in TEST:
            self.assertEqual(simulate(p,series(s),True)['state'],[0]*384)

    def test_dispatch(self):
        p=train()['learned']['policy']
        exits=minimize(p)
        for s in TEST:
            data=series(s)
            u=pos=0
            for a,goal in zip(data,simulate(p,data)['state']):
                before,j,u=exits[u][a]
                self.assertEqual((before,j),(pos,goal))
                pos=j

    def test_broken_logs(self):
        ops=bytes(range(56))
        self.assertEqual(decode(encode(ops)),ops)
        self.assertFalse(equal_ops(ops,ops[:-28]))
        for j in range(12,28):
            bad=bytearray(ops)
            bad[j]^=1
            self.assertFalse(equal_ops(ops,bad))
        with self.assertRaises(ValueError):encode(ops[:-1])
        with self.assertRaises(ValueError):
            trace(4,[0xff00],[1],set(WORDS[:16]))

    def test_exact_threshold_and_tie(self):
        cut=F(363,601)
        for q,expected in [(F(603,1000),4),(F(605,1000),13),(F(65,100),14)]:
            self.assertEqual(ROWS[decide(ROWS,q)]['distance'],expected)
        tied=[r['distance'] for r in ROWS if line(r,cut)==min(line(t,cut) for t in ROWS)]
        self.assertEqual(tied,[4,13])
        blocked=json.loads(Path('crossing/all_paths.json').read_text())['restricted']
        q=F(605,1000)
        self.assertEqual(min(line(t,q) for t in blocked)-min(line(t,q) for t in ROWS),F(121,200))
        self.assertEqual(ROWS[16]['endings'],[[14,13,247,250]])
        self.assertEqual(ROWS[17]['endings'],[[15,14,241,247]])
        for row in ROWS:
            s=literal(4,row['prefix'][-1])
            self.assertEqual(len(set(WORDS[:16])-s),row['distance'])

    def test_return_obligation(self):
        variants=json.loads(Path('crossing/terminal.json').read_text())
        rows=variants['free']['rows']
        self.assertEqual([(r['cost'],r['endings']) for r in rows],[(r['cost'],r['endings']) for r in ROWS])
        stop=variants['stop']['active']
        self.assertEqual([(r['after'],r['endings']) for r in stop],
                         [('0',[[0,0,256,256]]),('19/403',[[15,16,241,232]])])
        blocked=json.loads(Path('crossing/all_paths.json').read_text())['restricted']
        points={F(p['after']) for p in hull(ROWS)+hull(blocked)}|{F(1)}
        gap={q:min(line(t,q) for t in blocked)-min(line(t,q) for t in ROWS) for q in points}
        self.assertEqual({q:g for q,g in gap.items() if g},{F(37,61):F(94,61),F(367,601):4,F(34,55):4})
