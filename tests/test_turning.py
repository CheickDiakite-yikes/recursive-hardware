"""Counterexamples and independent checks for the paper's worked examples."""
from itertools import combinations,product
import unittest
from unittest.mock import patch

from shared.audit import read_arm
from turning.boxes import boxes,cost_sum,path_example
from turning.distance import corpus,exact,triples
from turning.study import disjoint,reference


class TestTurning(unittest.TestCase):
    def test_unreachable_bound(self):
        rows={(1,2,3):20,(4,5,6):1,(4,5,7):1}
        self.assertFalse(disjoint(rows))
        r=reference(rows)
        self.assertGreater(r['bound'],r['best'])
        self.assertEqual(r['stop'],len(r['ordered']))
        self.assertEqual(r['best'],44)

    def test_order_changes_the_decision_time(self):
        rows={(1,2):1,(3,4):1,(5,6):1,(7,8):4}
        self.assertTrue(disjoint(rows))
        r=reference(rows)
        self.assertEqual(r['ties'],[2,3,4])
        self.assertEqual(r['stop'],2)
        self.assertEqual(r['plan'],((1,2),(3,4),(7,8)))

    def test_no_pruning_in_box_count(self):
        # Repeated letters and shared triples. Enumerate literal dictionaries.
        words={'AAAA':4,'AAAB':2,'ABAB':3}
        pool={w[i:j] for w in words for i in range(4) for j in range(i+2,5)}
        start={'AAAA','ABAB'}
        results=boxes(words,2)
        for d,r in enumerate(results['by_swaps']):
            values=[cost_sum(words,set(pair)) for pair in combinations(pool,2)
                    if len(start-set(pair))==d]
            self.assertEqual((r['presses'],r['winners'],r['boxes']),
                             (min(values),values.count(min(values)),len(values)))

    def test_one_missing_spare(self):
        self.assertEqual(exact(corpus(8,True),16)[7],0)
        self.assertEqual(exact(triples(3),3),[0,-3,-2,3])

    def test_wrong_trade(self):
        square={a+b:6 for a,b in product(['AB','CD','EF','GH'],['IJ','KL','MN','OP'])}
        square.update({(i,)*4:4 for i in range(8)})
        with self.assertRaisesRegex(ValueError,'invalid exchange'):
            path_example(square,'AB AB')

    def test_faulty_clock_or_missing_operation(self):
        good=b'E 2 0 0 0 0\nE 7 6 9 1 0\nP 0 1\nM 9 3 12 1 0 0 0 0 1 0\n'
        self.assertEqual(read_arm(good,b'')['cycles'],9)
        with self.assertRaisesRegex(ValueError,'edge count'):
            read_arm(good.replace(b'3 12',b'3 13'),b'')
        with self.assertRaisesRegex(ValueError,'transactions'):
            read_arm(good.replace(b'9 1 0',b'9 1 1').replace(b'12 1 0 0',b'12 1 1 1'),b'')

    def test_reject_changed_score(self):
        from turning.study import compare
        rows={(1,2):1,(2,3):2,(4,5):6}
        events=[[2,0]]+reference(rows)['tail']
        events[-1][-1]+=1
        with patch('turning.study.execute',return_value={'arms':[{'events':events}]*2}), \
             patch('turning.study.check_hits'):
            with self.assertRaisesRegex(ValueError,'trace'):
                compare(None,None,[[],[]],[],rows)
