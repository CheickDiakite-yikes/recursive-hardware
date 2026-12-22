"""All fixtures here are synthetic. This suite never opens the digit data."""
import random
import unittest

from pulse.oracle import candidates, distance, predict, predictions, winner

ALL = (1 << 64) - 1
TOP = 1 << 63
CENTERS = (0, 1, TOP) + (ALL,) * 7
ROWS = [(0, 0), (1, 1), (1, 1), (TOP, 2)]
ENDS = (255 << 56) | 255


class PulseOracle(unittest.TestCase):
    def test_distance_edges(self):
        self.assertEqual(distance(0, ALL, ALL), 64)
        self.assertEqual(distance(ALL, ALL, ALL), 0)
        self.assertEqual(distance(ALL, 0, 0), 0)
        for i in range(64):
            bit = 1 << i
            self.assertEqual(distance(bit, 0, bit), 1)
            self.assertEqual(distance(0, bit, ALL ^ bit), 0)

    def test_predictions_and_class_ties(self):
        self.assertEqual(predictions(ROWS, CENTERS, ALL), [0, 1, 1, 2])
        self.assertEqual(predictions(ROWS, CENTERS, 0), [0] * len(ROWS))
        self.assertEqual(predict(ALL, CENTERS, ALL), 3)
        self.assertEqual(predict(TOP | 1, CENTERS, ALL), 1)
        self.assertEqual(predict(TOP | 1, CENTERS, TOP), 2)
        relabeled = [(x, (label + 1) % 10) for x, label in ROWS]
        self.assertEqual(predictions(relabeled, CENTERS, ALL), [0, 1, 1, 2])

    def test_repeated_examples_count_and_order_matters_only_for_output(self):
        self.assertEqual(candidates(ROWS, CENTERS, ENDS), [(0, 2), (7, 3)])
        self.assertEqual(winner(ROWS[::-1], CENTERS, ENDS), 7)
        unique = [ROWS[0], ROWS[1], ROWS[-1]]
        self.assertEqual(candidates(unique, CENTERS, ENDS), [(0, 2), (7, 2)])
        self.assertEqual(winner(unique, CENTERS, ENDS), 0)
        self.assertEqual(candidates(ROWS, CENTERS, 255 << 24), [(3, 1)])
        self.assertEqual(candidates(ROWS, CENTERS, 0), [])
        with self.assertRaises(ValueError):
            winner(ROWS, CENTERS, 0)

    def test_every_byte_subset_against_direct_bit_comparisons(self):
        rng = random.Random(87)
        centers = tuple(rng.getrandbits(64) for _ in range(10))
        rows = [(rng.getrandbits(64), i) for i in range(10)]
        masks = {}
        scores = {}
        for subset in range(256):
            bits = [i for i in range(64) if subset >> (i // 8) & 1]
            mask = masks[subset] = sum(1 << i for i in bits)
            labels = []
            for x, label in rows:
                distances = [sum((x >> i & 1) != (center >> i & 1) for i in bits)
                             for center in centers]
                labels.append(distances.index(min(distances)))
            self.assertEqual(predictions(rows, centers, mask), labels)
            scores[subset] = sum(y == row[1] for y, row in zip(labels, rows, strict=True))
        for subset, mask in masks.items():
            trials = [(i, scores[subset - (1 << i)]) for i in range(8) if subset >> i & 1]
            self.assertEqual(candidates(rows, centers, mask), trials)
            if trials:
                self.assertEqual(winner(rows, centers, mask), max(trials, key=lambda t: t[1])[0])

    def test_reject_bad_words_model_and_mask(self):
        for bad in (-1, ALL + 1, False, 0.0, '1', None):
            with self.subTest(bad=bad):
                for args in ((bad, 0, 0), (0, bad, 0), (0, 0, bad)):
                    with self.assertRaises(ValueError):
                        distance(*args)
                with self.assertRaises(ValueError):
                    predict(bad, CENTERS, ALL)
                with self.assertRaises(ValueError):
                    candidates(ROWS, CENTERS[:-1] + (bad,), ALL)
                with self.assertRaises(ValueError):
                    predictions(ROWS, CENTERS, bad)
                with self.assertRaises(ValueError):
                    winner([(bad, 0)], CENTERS, ALL)
        for invalid in (CENTERS[:-1], CENTERS + (1,), list(CENTERS), None):
            with self.assertRaises(ValueError):
                predictions(ROWS, invalid, ALL)
        for mask in (1, TOP, ALL ^ (1 << 21)):
            for fn in (candidates, winner):
                with self.assertRaises(ValueError):
                    fn(ROWS, CENTERS, mask)

    def test_reject_bad_examples_including_last_entry(self):
        invalid = [(1, False), (0, 10), (TOP, -1), (1, 1.0), [0, 0], (1, 1, 0), (0,), None]
        for rows in ([], None, tuple(ROWS), *(ROWS + [bad] for bad in invalid)):
            for fn in (predictions, candidates, winner):
                with self.assertRaises(ValueError):
                    fn(rows, CENTERS, ALL)


if __name__ == '__main__':
    unittest.main()
