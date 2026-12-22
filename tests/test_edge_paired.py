"""Synthetic checks for the packing challenge, independent of the large archives."""
from copy import deepcopy
from pathlib import Path
from struct import pack
import unittest

from edgepulse import check, oracle, paired, separate


def fixture():
    """A tiny hand-clocked parser fixture. These cycles have no physical meaning."""
    centers = tuple(range(10))
    rows = [(0x137593bc02468ace, 3)]
    start = 7
    picks = oracle.scores(rows, centers, start)
    chosen = start | (1 << max(picks, key=picks.get))
    lines = ['M 7', 'E 1 1 99 8 0', 'Z 100 8 0 0 1 8 0']
    firmware = pack('<II', 43, 43 | (2 << 25))
    for arm in (0, 1, 2, 4):
        lines.append(f'M {arm}')
        tick, retired, n, stores = 100, 0, 0, 0

        def event(tag, payload):
            nonlocal tick, retired, stores
            tick += 10
            retired += 2
            stores += 1
            lines.append(f'E {tag} {payload} {tick} {retired} {n}')

        def calls(design):
            nonlocal tick, retired, n
            for op, d, z in paired.paired_calls('wired', arm, 0, start, design, rows, centers):
                a, b = d & 0xffffffff, d >> 32
                lines.append(f'R {tick+1} {tick+4} {2*op} {43 | (op<<25)} {a} {b} {z} 0')
                tick += 5
                retired += 1
                n += 1

        event(3, 0)
        calls(False)
        event(2, oracle.predict(rows[0][0], centers, start))
        event(8, 0)
        calls(True)
        for k, count in picks.items():
            event(4, (k << 16) | count)
        event(5, chosen)
        event(9, 0)
        event(7, 0)
        lines.append(f'Z {tick-99} {retired} {n} 1 {stores} {retired} 0')
    spec = (firmware, 'wired', 0, start, [rows], [rows], centers, '0124')
    return lines, spec


class PairedChallenge(unittest.TestCase):
    def test_frozen_guest_and_private_verifier(self):
        self.assertEqual(paired.sha(Path('edgepulse/guest.c')), paired.ORIGINAL)
        self.assertIn(b'if(m>3)', paired.derived())
        self.assertEqual(paired.digest(paired.derived()),
                         'f0faca784bad06a810e0f751ffcbc57a850c08d0c388c583dde4e8575ab8caa3')
        self.assertIs(check.verify.__globals__['calls_for'], check.calls_for)
        self.assertIs(paired.verify.__globals__['calls_for'], paired.paired_calls)

    def test_every_legal_subset_and_pairing(self):
        x, c = 0x12345678abcdef00, 0x00af01c142b744ab
        features = [separate.feature(x, k) ^ separate.feature(c, k) for k in range(8)]
        for mask in range(256):
            if mask.bit_count() > 3:
                continue
            for physical in range(256):
                if physical & mask != physical:
                    continue
                for arm in (0, 1, 2, 4):
                    args = ('wired', arm, physical, mask)
                    service = list(paired.paired_calls(*args, False, [(x, 0)], (c,)))
                    design = list(paired.paired_calls(*args, True, [(x, 0)], (c,)))
                    if arm in (1, 4):
                        self.assertEqual((service, design), ([], []))
                        continue
                    hard = physical if arm == 0 else 0
                    expected = [(arm, x ^ c, oracle.distance(x ^ c, hard))]
                    pending = [features[k] for k in range(8) if (mask ^ hard) & (1 << k)]
                    while pending:
                        word = pending.pop(0)
                        if pending:
                            word |= pending.pop(0) << 32
                        expected.append((2, word, word.bit_count()))
                    self.assertEqual(service, expected)
                    self.assertEqual(sum(z for op, d, z in service), oracle.distance(x ^ c, mask))
                    expected.extend((2, w, w.bit_count()) for k, w in enumerate(features)
                                    if not mask & (1 << k))
                    self.assertEqual(design, expected)

    def test_reject_outside_specialization(self):
        for physical, mask in [(0, 15), (8, 7), (0, 256)]:
            with self.assertRaises(ValueError):
                list(paired.paired_calls('wired', 0, physical, mask, False, [(1, 0)], (0,)))

    def test_mutated_high_half_rejected_even_with_correct_count(self):
        lines, spec = fixture()
        paired.verify('\n'.join(lines), *spec)
        with self.assertRaises(ValueError):
            check.verify('\n'.join(lines), *spec)
        # Alter only the upper feature. Recalculate the output to preserve the
        # population count instruction's local semantics on the wrong operand.
        index = next(i for i, s in enumerate(lines) if s.startswith('R ') and s.split()[3] == '4')
        fields = lines[index].split()
        self.assertNotEqual(int(fields[6]), 0)
        fields[6] = str(int(fields[6]) ^ 1)
        fields[7] = str(int(fields[5]).bit_count() + int(fields[6]).bit_count())
        lines[index] = ' '.join(fields)
        with self.assertRaisesRegex(ValueError, 'PCPI mismatch'):
            paired.verify('\n'.join(lines), *spec)

    def test_work_and_exposure_drift_rejected(self):
        # This is a counter fixture, not a simulated cycle measurement.
        args = dict(order=[0, 1, 2, 4], choice=7, stages=['same'],
                    params=dict(start=3, physical=0), prefix=100)
        def record(packed):
            arms = {}
            for arm in paired.ARM:
                n = int(arm in '02') * (9 - packed)
                arms[arm] = dict(cycles=100000, custom=1600*n,
                                 times=[dict(service=10, search=100, search_ops=1280*n)])
            return dict(args, arms=arms)
        a, b = record(0), record(1)
        self.assertEqual(paired.compare(a, b)['0']['saved']['calls'], 1600)
        altered = deepcopy(b)
        altered['arms']['0']['custom'] += 1
        with self.assertRaisesRegex(ValueError, 'packing exposure'):
            paired.compare(a, altered)
        with self.assertRaisesRegex(ValueError, 'work or order'):
            paired.compare(a, dict(b, choice=11))
