"""Synthetic monitor transcripts. No simulator, digit labels or runs/ required."""
from struct import pack
import unittest

from pulse.build import image
from pulse.check import verify

FULL = (1 << 64)-1
CENTERS = (0, 1 << 42) + (0,)*8
SERVICE = [[(0, 7), (1 << 20, 3)]]
WINDOW = [[(1 << 30, 0)]]
OP = [(k << 25) | (11 << 20) | (10 << 15) | (12 << 7) | 43 for k in range(3)]
FW = pack('<3I', *OP)


def trace(arms='0', live=True):
    """All predictions tie for class zero. All eight trials score one.

    Only the low byte can win the tie. Inputs deliberately leave that
    byte clear so a wrong initial circuit can evade result-only checks.
    Times are plausible synthetic records, never performance measurements.
    """
    out = [['M', 7], ['E', 1, 1, 132, 20, 0], ['Z', 133, 20, 0, 0, 14, 22, 0]]
    for mode in arms:
        out.append(['M', int(mode)])
        t, retired, n = 300, 30, 0

        def event(tag, value):
            nonlocal t, retired
            t += 60
            retired += 10
            out.append(['E', tag, value, t, retired, n])

        def call(k, operand, result):
            nonlocal t, retired, n
            t += 40
            retired += 8
            n += 1
            out.append(['R', t-3, t, k*4, OP[k], operand & 0xffffffff, operand >> 32, result, 0])

        def classify(x):
            if mode in '025':
                for c in CENTERS:
                    call(2 if mode == '2' else 0, x ^ c, (x ^ c).bit_count())

        event(3, 0)
        for x, _ in SERVICE[0]:
            classify(x)
            event(2, 0)
        event(8, 0)
        classify(WINDOW[0][0][0])
        for j in range(8):
            event(4, (j << 16) | 1)
        event(5, 0xffffff00)
        event(6, 0xffffffff)
        if mode == '0' and live:
            call(1, FULL ^ 255, 0)
            for i in range(8):
                call(0, 255 << (8*i), 8 if i else 0)
        event(9, 0)
        event(7, 0)
        out.append(['Z', t+1-133, retired, n, 100, 40, retired+2, 0])
    return out


def check(records, arms='0', physical=None, limit=10_000_000):
    text = ''.join(' '.join(map(str, row)) + '\n' for row in records)
    return verify(text, FW, physical, FULL, WINDOW, SERVICE, CENTERS, arms, limit)


def first(records, *prefix):
    return next(i for i, row in enumerate(records) if tuple(row[:len(prefix)]) == prefix)


class PulseTrace(unittest.TestCase):
    def test_positive_and_tight_deadline(self):
        for physical in (None, FULL):
            records = trace('012345', physical is None)
            limit = 8193 + 133 + max(r[1] for r in records if r[0] == 'Z')
            report = check(records, '012345', physical, limit)
            self.assertEqual(report['stages'][0]['next'], FULL ^ 255)
            self.assertEqual(report['arms']['0']['custom'], 39 if physical is None else 30)
            self.assertEqual(report['arms']['1'], report['arms']['4'])
            with self.assertRaises(ValueError):
                check(records, '012345', physical, limit-1)

    def test_parent_identity_even_when_inputs_do_not_expose_it(self):
        for wrong in (FULL ^ 255, FULL + 1 + FULL):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                check(trace(live=False), physical=wrong)

    def test_first_prediction_or_score_before_its_work(self):
        for delivered, origin in ((2, 3), (4, 8)):
            records = trace()
            row = records.pop(first(records, 'E', delivered))
            index = first(records, 'E', origin)
            _, _, _, t, retired, n = records[index]
            row[3:] = [t+20, retired+4, n]
            records.insert(index+1, row)
            with self.subTest(tag=delivered), self.assertRaises(ValueError):
                check(records)

    def test_clock_and_counter_faults(self):
        for name in ('latency', 'issued_early', 'bad_order', 'missing_cycle', 'boot_wait',
                     'negative_loads', 'no_stores', 'no_fetch', 'impossible_retirements'):
            records = trace()
            i = first(records, 'R')
            if name == 'latency':
                records[i][2] += 1
            elif name == 'issued_early':
                j = first(records, 'E', 6)
                tick = records[j][3]
                records[j+1][1:3] = [tick-1, tick+2]
            elif name == 'bad_order':
                records[i-1], records[i] = records[i], records[i-1]
            elif name == 'missing_cycle':
                records[-1][1] -= 1
            elif name == 'boot_wait':
                records[2][-1] = 1
            elif name == 'negative_loads':
                records[-1][4] = -1
            elif name == 'no_stores':
                records[-1][5] = 0
            elif name == 'no_fetch':
                records[-1][6] = 0
            else:
                j = first(records, 'E', 5)
                records[j][3] = records[j-1][3]+1  # ten retirements in a single tick
            with self.subTest(name=name), self.assertRaises(ValueError):
                check(records)

    def test_actuator_probe_and_choice(self):
        for name in ('too_wide', 'wrong_write', 'bad_probe', 'missing_write', 'choice', 'score'):
            records = trace()
            i = first(records, 'E', 6) + 1
            if name == 'too_wide':
                records[i][5:7] = [FULL ^ 255, 0]  # same combined value, impossible RV32 halves
            elif name == 'wrong_write':
                records[i][5] ^= 255
            elif name == 'bad_probe':
                records[i+1][7] = 8
            elif name == 'missing_write':
                records.pop(i)
            elif name == 'choice':
                records[first(records, 'E', 5)][2] = 0xffff00ff
            else:
                records[first(records, 'E', 4)][2] = 0
            with self.subTest(name=name), self.assertRaises(ValueError):
                check(records)

    def test_disabled_exposure_sham_and_substitution(self):
        records = trace(live=False)
        records[first(records, 'M', 0)][1] = 1
        with self.assertRaises(ValueError):
            check(records, '1', FULL)
        records = trace('14')
        records[-1][4] += 1
        with self.assertRaises(ValueError):
            check(records, '14')
        records = trace()
        records[first(records, 'R')][3:5] = [8, OP[2]]
        with self.assertRaises(ValueError):
            check(records)

    def test_service_labels_absent_from_image(self):
        def build(service, search):
            return image(FW, None, FULL, search, service, CENTERS)
        baseline = build(SERVICE, WINDOW)
        self.assertEqual(baseline, build([[(x, (y+1) % 10) for x, y in SERVICE[0]]], WINDOW))
        self.assertNotEqual(baseline, build(SERVICE, [[(1 << 30, 1)]]))
        self.assertNotEqual(baseline, build([[(0, 7), (1 << 22, 3)]], WINDOW))
        with self.assertRaises(ValueError):
            image(FW, FULL ^ 255, FULL, WINDOW, SERVICE, CENTERS)


if __name__ == '__main__':
    unittest.main()
