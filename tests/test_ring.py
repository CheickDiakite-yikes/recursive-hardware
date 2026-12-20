import random
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path
from ring.rules.oracle import (GROUPS,teacher,payload,target,truth,evaluate,
                               independent_scores,cellword,validate)
from ring.rules.logic import formula,canonical,library,rtl
from ring.compiler import header
from ring.measure import validate as tracecheck,expected_events

class Rules(unittest.TestCase):
    def test_rule_compilation(self):
        # One byte covers all eight LUT entries. Grammar comes only from our fixed generator.
        for n in range(256):
            env={'L':240,'C':204,'R':170,'__builtins__':{}}
            self.assertEqual(eval(formula(n).replace('0u','0'),env)&255,n)
        self.assertEqual(cellword(204,69),69)
        self.assertEqual(cellword(240,129),3)
        self.assertEqual(cellword(170,129),192)
        self.assertEqual(cellword(0,255),0)

    def test_duplicate_or_non_byte(self):
        for ids in [[1,1],[True],['x'],[256],[-1]]:
            with self.assertRaises(ValueError):rtl(ids)
        with self.assertRaises(ValueError):payload(dict(label=3),2)
        with self.assertRaises(ValueError):validate(bytes([1])+bytes(255))
        with self.assertRaises(ValueError):validate(bytes(257))
        with self.assertRaises(ValueError):header([5,5])

    def test_orbit_coverage(self):
        self.assertEqual(sum(w*len(xs) for w,xs in GROUPS),256)
        self.assertEqual(sum(len(xs) for w,xs in GROUPS),36)
        self.assertEqual(len(payload(target([191,17],3,2),3)),48)
        for seed in [11,42,126]:
            seq=teacher(seed)
            t=target(seq[:3],3,seed+4)
            expected=independent_scores(t,seq[:2],3)
            for prune in [False,True]:
                order=list(range(256));random.Random(seed).shuffle(order)
                a=evaluate(t,seq[:2],3,prune,order)
                self.assertEqual(a['scores'],expected)
                self.assertEqual(a['id'],expected.index(min(expected)))

    def test_guest_without_instruction(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            (d/'bank.h').write_text(header([135]))
            t=target([135,168],4,211)
            argv=['cc','-std=c11','-O3','-DNATIVE','-I'+str(d),'ring/design/search.c','-o',d/'test']
            subprocess.run(argv,check=True,timeout=30)
            answer=subprocess.check_output([d/'test','0'],input=payload(t,4),timeout=3)
            trace=[list(map(int,row.split())) for row in answer.splitlines()]
            self.assertEqual(trace[0],[1,0])
            self.assertEqual(trace[1:],expected_events(evaluate(t,[135],4)))

    def test_corrupt_timing_and_decision(self):
        t=target([135,168],4,211)
        oracle=evaluate(t,[135],4)
        for log in ['E 2 0 0 1 0\nM 10 2 11 2 0 0 0 0 2 0',
                    'E 2 0 0 1 0\nE 3 0 1 2 0\nM 10 2 12 2 0 0 0 0 2 0']:
            with self.assertRaises(ValueError):tracecheck(log,oracle,[135],4,0,10)
