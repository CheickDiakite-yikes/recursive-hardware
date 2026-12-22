"""Synthetic trace mutations and a replay of the small serial CPU fault archive."""
from pathlib import Path
import struct
import unittest

from edgepulse import fault


def fixture(pattern, installed):
    # Requested 1. The three low-bank offsets after layer 0 each count
    # ten unequal pairs. Layer 0 counts eight. Base population is ten.
    lanes = 8 | (10 << 6) | (10 << 12) | (10 << 18)
    raw = 18 if installed == 1 else 20
    row = 1 | installed << 8 | (18 ^ 20) << 24
    read, write = 0xab, 0x040000ab
    records = [
        ('E', (5,pattern,20,2,0)),
        ('E', (2,row,30,4,0)),
        ('R', (36,39,4,write,installed,0,0,0)),
    ]
    seen = []
    for i in range(3):
        t = 50+30*i
        records.append(('R', (t,t+4,0,read,0xff01,1,raw << 24 | lanes,1)))
        score = raw ^ (6 if pattern >> i & 1 else 0)
        seen.append(score)
        records.append(('E', (3,score << 24 | lanes,t+10,10+4*i,2+i)))
    records += [('E', (4,int(seen.count(18) < 2),130,20,4)),
                ('E', (7,0,140,22,4)), ('Z', (131,22,4,1,7,22,3))]
    return records, struct.pack('<II', read, write), [row], pattern, 10


class FaultTest(unittest.TestCase):
    def test_challenge_pairs(self):
        rows = fault.jobs()
        self.assertEqual(len(set(rows)), 512)
        for m in range(256):
            clean, wrong = rows[2*m:2*m+2]
            self.assertEqual(clean & 0xffff, 257*m)
            self.assertEqual(wrong & 255, m)
            alt = (wrong >> 8) & 255
            self.assertNotEqual(m, alt)
            if m not in (0, 255):
                self.assertEqual(m.bit_count(), alt.bit_count())
                self.assertEqual((m ^ alt).bit_count(), 2)
            # Independent closed form for the two deliberately confused bytes.
            h = m.bit_count()+9
            want = h*(m.bit_count()+1)-2*m.bit_count()
            lie = h*(alt.bit_count()+1)-2*(m & alt).bit_count()
            self.assertEqual(clean >> 24, want ^ lie)
            self.assertEqual(wrong >> 24, want ^ lie)

    def test_vote_and_counterexample(self):
        for installed in (1, 2):
            for pattern in range(8):
                result = fault.audit_arm(*fixture(pattern, installed))
                fails = pattern.bit_count() >= 2
                self.assertEqual(result['false_accept'], int(fails and installed == 2))
                self.assertEqual(result['false_reject'], int(fails and installed == 1))

    def test_reject_trace_mutations(self):
        for index, field in [(1,1), (2,4), (3,1), (3,2), (3,3), (3,6), (3,7),
                             (4,1), (4,4), (9,1), (11,0), (11,6)]:
            records, fw, rows, pattern, prefix = fixture(1, 2)
            tag, values = records[index]
            damaged = list(values)
            damaged[field] ^= 1
            records[index] = tag, tuple(damaged)
            with self.subTest(index=index, field=field), self.assertRaises(ValueError):
                fault.audit_arm(records, fw, rows, pattern, prefix)

    @unittest.skipUnless(Path('edgepulse/fault.zip').exists(), 'requires the archived trial')
    def test_archived_cpu(self):
        report = fault.review(Path('edgepulse/fault.zip'))
        self.assertEqual(report['single_fault_trials'], 1536)
        self.assertEqual(report['arms']['1'], report['arms']['4'])
        self.assertEqual(report['arms']['5']['false_accept'], 256)
        self.assertEqual(report['arms']['5']['false_reject'], 256)
