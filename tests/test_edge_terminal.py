import json
import unittest
from zipfile import ZipFile

from edgepulse import horizon, terminal as t


class TestTerminal(unittest.TestCase):
    def test_no_sham_or_oracle_source(self):
        with ZipFile(t.ROOT/'serial.zip') as z:
            raw = z.read('3-optical/sim.out')
        events = t.outputs(raw)
        self.assertEqual(t.choices(events), [0,4,6,7,39])
        self.assertEqual(len(events),158)
        with self.assertRaises(ValueError):
            t.choices(t.outputs(raw.replace(b'M 0\n', b'M 4\n')))
        with self.assertRaises(ValueError):
            t.choices([(5,v,i) for i,v in enumerate([4,6,3,39])])

    def test_equal_last_answer_is_insufficient(self):
        with ZipFile(t.ROOT/'serial.zip') as z:
            first = t.outputs(z.read('3-semeion/sim.out'))
        other = [(k,v,time+13) for k,v,time in first]
        self.assertEqual(t.lead(other,first)['choices']['earlier'],4)
        self.assertEqual(t.lead(first,other)['choices']['min'],-13)
        k,v,n = other[2]
        other[2] = k,(v+1)%10,n
        with self.assertRaises(ValueError):
            t.lead(other,first)
        with self.assertRaises(ValueError):
            t.lead(first[:-1],first[:-1])

    def test_critical_components_must_agree(self):
        class Archive:
            data = {'chip': {'route7.bit':b'1','state':b'A'}}
        class Corrupted:
            data = {'chip': {'route7.bit':b'1','state':b'B'}}
        with self.assertRaises(ValueError):
            t.same(Archive,Corrupted,'chip',['route7.bit','state'])

    def test_threshold(self):
        self.assertIsNone(horizon.crossing(1,0))
        self.assertIsNone(horizon.crossing(1,-2))
        self.assertEqual(horizon.crossing(0,22),0)
        self.assertEqual(horizon.crossing(1,t.HZ),1)
        self.assertEqual(horizon.crossing(1,t.HZ-1),2)
        with self.assertRaises(ValueError):
            horizon.crossing(float('nan'),3)

    def test_timing_reversal_and_full_bill(self):
        data = horizon.compute()
        self.assertEqual(data,json.loads(horizon.SUMMARY.read_bytes()))
        for name,row in data['data'].items():
            slow,fast = (row['cycles'][k] for k in ('pack24','pack4'))
            self.assertGreater(slow['wired'],slow['serial'])
            self.assertLess(fast['wired'],fast['serial'])
            self.assertEqual(row['best_methods'],['direct','pack24'])
            costs = row['vs_fixed']
            self.assertGreater(costs['repeated']['batches'],costs['once']['batches'])
            self.assertGreater(costs['once']['batches'],0)
