"""Constructed examples only. No Pulse data or trained templates."""
import contextlib
import io
import random
import unittest

from edgepulse import oracle, separate


class EdgeSeparation(unittest.TestCase):
    def test_two_families(self):
        with contextlib.redirect_stdout(io.StringIO()):
            separate.demonstrate()

    def test_strict_flip_in_the_drawing(self):
        x = (1 << 33) | (1 << 32) | 1
        for mask, expected in [(0, [3, 2]), (3, [5, 6])]:
            values = [oracle.distance(x ^ c, mask) for c in separate.EXPRESSIVE]
            self.assertEqual(values[:2], expected)
            self.assertGreater(min(values[2:]), max(expected))

    def test_all_masks_preserve_second_family(self):
        rng = random.Random(813)
        xs = [0, 1 << 63, 0xffffffff, (1 << 64) - 1] + [rng.getrandbits(64) for _ in range(16)]
        for x in xs:
            expected = min(range(10), key=lambda i: (x ^ separate.INVARIANT[i]).bit_count())
            for mask in range(256):
                self.assertEqual(oracle.predict(x, separate.INVARIANT, mask), expected)

    def test_permutation_wiring_and_old_call_equivalence(self):
        for k in range(8):
            for i in range(32):
                self.assertEqual(separate.feature(1 << (32+i), k), 1 << (i ^ k))
                self.assertEqual(separate.feature(1 << i, k), 1 << i)
        rng = random.Random(111)
        for mask in range(256):
            x, c = rng.getrandbits(64), rng.getrandbits(64)
            calls = list(separate.old_operands(separate.cache(x), separate.cache(c), mask))
            self.assertEqual(len(calls), 1 + (mask.bit_count() + 1) // 2)
            self.assertTrue(all(0 <= word < 1 << 32 for pair in calls for word in pair))
            count = sum(a.bit_count() + b.bit_count() for a, b in calls)
            self.assertEqual(count, oracle.distance(x ^ c, mask))

    def test_tight_upper_bound_at_every_weight(self):
        for r in range(9):
            mask = (1 << r) - 1
            for h in range(65):
                d = (1 << h) - 1
                self.assertEqual(oracle.distance(d, mask), h + r * min(h, 64-h))
