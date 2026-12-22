"""Independent masks and examples for the offline one-shot quality control."""
from itertools import combinations
from math import comb
import random
import unittest

from pulse import fixed, oracle, trap

ALL = (1 << 64) - 1


class PulseFixed(unittest.TestCase):
    def test_all_subsets(self):
        rng = random.Random(109)
        centers = tuple(rng.getrandbits(64) for _ in range(10))
        rows = [(rng.getrandbits(64), i % 10) for i in range(37)]
        for keep in range(9):
            result = fixed.select(rows, centers, keep)
            scores = []
            for indices in combinations(range(8), keep):
                mask = sum(255 << (8*i) for i in indices)
                correct = sum(oracle.predict(x, centers, mask) == y for x, y in rows)
                scores.append([mask, correct])
            self.assertEqual(len(scores), comb(8, keep))
            self.assertEqual(result['scores'], sorted(scores))
            self.assertEqual([result['mask'], result['correct']],
                             min(scores, key=lambda pair: (-pair[1], pair[0])))
            path = fixed.greedy(rows, centers, keep)
            self.assertEqual(len(path), 8 - keep)
            current = ALL
            for child in path:
                current ^= 255 << (8*oracle.winner(rows, centers, current))
                self.assertEqual(child, current)

    def test_extreme_lanes_and_ties(self):
        centers = (0,) + (ALL,) * 9
        rows = [(ALL, 0), (0, 0), (0, 9), (ALL, 1), (ALL, 9)] * 29
        self.assertEqual(fixed.select(rows, centers, 8)['correct'], 58)
        # At size zero, the first label wins every tie.
        self.assertEqual(fixed.select(rows, centers, 0)['scores'], [[0, 58]])
        rows = [(0, i) for i in range(10)]
        centers = (0,) * 10
        result = fixed.select(rows, centers)
        self.assertEqual(result['mask'], (1 << 32)-1)
        self.assertEqual(result['correct'], 1)
        self.assertEqual(fixed.greedy(rows, centers), [ALL ^ ((1 << i)-1) for i in (8, 16, 24, 32)])

    def test_reject_invalid_input(self):
        rows, centers = trap.example()
        for fn in (fixed.select, fixed.greedy):
            for keep in (-1, False, 1.0, 9):
                with self.assertRaises(ValueError):
                    fn(rows, centers, keep)
            for data in ([], tuple(rows), [(False, 2)], [(1, 10)], [(1, 0.0)], [(0,)], [None]):
                with self.assertRaises(ValueError):
                    fn(data, centers)
            for model in (centers[:-1], centers[1:]+(-1,), centers[1:]+(ALL+1,), list(centers)):
                with self.assertRaises(ValueError):
                    fn(rows, model)

    def test_every_route_to_the_unique_best_requires_a_temporary_loss(self):
        rows, centers = trap.example()
        self.assertEqual(len(set(centers)), 10)
        result = trap.landscape(rows, centers)
        self.assertEqual((result['orders'], result['states']), (1680, 163))
        self.assertEqual(result['best_endpoints'], [99])
        self.assertEqual(result['best_correct'], 10)
        self.assertEqual(result['best_orders'], 24)
        self.assertEqual(result['best_orders_never_below_start'], 0)
        self.assertEqual(result['unavoidable_temporary_loss'], 1)
        self.assertEqual(result['greedy']['correct'], [8, 8, 9, 9, 9])
        self.assertEqual(result['greedy']['unique_at_each_step'], [True]*4)
        scores = dict(result['state_scores'])
        # Reaching subset 99 requires deleting precisely 2, 3, 4 and 7.
        self.assertEqual([scores[255 ^ (1 << i)] for i in (2, 3, 4, 7)], [7]*4)
        self.assertEqual([scores[i] for i in (255, 251, 243, 115, 99)], [8, 7, 8, 8, 10])

    def test_final_quality_loss_is_not_in_itself_temporary(self):
        # Each deletion forces one more example to tie the all-zero reference.
        rows = [(1 << (8*i), i+1) for i in range(8)]
        centers = (0,) + tuple(x for x, y in rows) + (ALL,)
        result = trap.landscape(rows, centers)
        self.assertEqual(result['best_orders'], 1680)
        self.assertEqual(result['best_orders_nondecreasing'], 0)
        self.assertEqual(result['unavoidable_loss_from_start'], 4)
        self.assertEqual(result['unavoidable_temporary_loss'], 0)

    def test_count_atomic_orders_and_reversible_moves(self):
        tables = [dict(trap.landscape(*trap.example())['state_scores'])]
        reports = trap._batches(tables, 99)
        self.assertEqual([r['orders'] for r in reports], [24, 66, 74, 75])
        self.assertEqual([r['safe'] for r in reports], [0, 8, 9, 10])
        self.assertEqual([r['minimum_peak'] for r in reports], [1, 0, 0, 0])
        self.assertEqual(len(set(trap._paths(255, 99))), 75)
        # Greedy followed by 113 -> 99 drops byte 4 and returns byte 1.
        self.assertTrue(trap._step(113, 99))
        self.assertFalse(trap._step(255, 99))
        self.assertFalse(trap._step(99, 103))
        result = trap._swaps(tables, 99)
        self.assertEqual(result['minimum_peak'], 0)
        self.assertEqual(result['shortest_length_at_minimum'], 5)

    def test_shared_order_can_fail_with_individually_safe_orders(self):
        # Synthetic score tables exercising all possible final edges. Two
        # windows disagree on which penultimate state they will accept.
        states = [m for m in range(256) if m.bit_count() >= 4]
        tables = [{m: 10 for m in states} for _ in range(2)]
        for state in states:
            if trap._step(state, 15):
                tables[0][state] = 10 if state == 31 else 8
                tables[1][state] = 10 if state == 47 else 7
        for table in tables:
            self.assertEqual(trap._batches([table], 15)[0]['safe'], 6)
        routes = trap._batches(tables, 15)
        self.assertEqual([r['minimum_peak'] for r in routes], [2, 0, 0, 0])
        self.assertEqual(trap._swaps(tables, 15)['minimum_peak'], 2)


if __name__ == '__main__':
    unittest.main()
