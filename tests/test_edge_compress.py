"""Independent checks for the arithmetic and two-cycle alternatives."""
import random
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from edgepulse import compress, fold, hardware, serial
from tools.record import Run


class CounterTest(unittest.TestCase):
    def test_only_exact_count_sites_change(self):
        for kind,n in [('wired',2),('bank',6),('tile',4),
                       ('parallel',10),('split',6),('dual',12)]:
            original = (fold if kind in ('parallel','split','dual') else hardware).rtl(kind)
            changed = compress.rtl(kind)
            self.assertEqual(changed.count('heap32('),n)
            recovered = changed.replace(compress.counter()+'\n','')
            recovered = re.sub(r'heap32\((\w+)\)',lambda m:hardware._count(m[1]),recovered)
            self.assertEqual(recovered,original)
            with self.assertRaises(ValueError):
                compress.rewrite(changed)
            with self.assertRaises(ValueError):
                compress.rewrite(original.replace('a[0]','a[1]',1))

    @unittest.skipUnless(shutil.which('yosys'),'Yosys required')
    def test_counter_equivalence(self):
        with tempfile.TemporaryDirectory() as d:
            r = Run(Path(d)/'counter')
            (r.d/'extension.v').write_text(compress.rtl())
            compress.prove(r)
            (r.d/'extension.v').write_text(fold.rtl('parallel'))
            with self.assertRaisesRegex(ValueError,'unexpected rewrite'):
                compress.prove(r)


class SerialTest(unittest.TestCase):
    def test_parallel_words(self):
        # Reconstruct the whole score from two independently packed banks.
        rng = random.Random(629)
        for subset in range(256):
            a,b = rng.getrandbits(32),rng.getrandbits(32)
            banks = [hardware._score('bank',0,k,a,b) for k in (0,1)]
            fields = [bank>>(6*i)&63 for bank in banks for i in range(4)]
            total = (banks[0]>>24)+sum(v for j,v in enumerate(fields) if subset>>j&1)
            for k in (0,1):
                z = serial._word(subset,k,a,b)
                self.assertEqual(z>>24,total%256)
                self.assertEqual(z&0xffffff,banks[k]&0xffffff)

    def test_invalid_configuration(self):
        for kind,mask in [('parallel',0),('serial',1),('serial',False)]:
            with self.assertRaises(ValueError):
                serial.rtl(kind,mask)

    @unittest.skipUnless(all(shutil.which(k) for k in ('yosys','iverilog','vvp')),
                         'Yosys and Icarus required')
    def test_transition_proof_and_replay(self):
        with tempfile.TemporaryDirectory() as d:
            r = Run(Path(d)/'serial')
            (r.d/'extension.v').write_text(serial.rtl())
            serial.prove(r)
            rows,mutant = serial._vectors(r.d/'witness.json')
            self.assertEqual(len(rows),2447)
            self.assertEqual(int(rows[3][-8:],16)^mutant,1<<31)
            self.assertEqual(int(rows[2][0],16)&3,1)
            self.assertEqual(int(rows[3][0],16)&3,2)
            with self.assertRaisesRegex(ValueError,'stale witness'):
                serial.prove(r)
