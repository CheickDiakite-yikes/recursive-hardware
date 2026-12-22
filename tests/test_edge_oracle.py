"""Synthetic only. The oracle and these tests never import a data loader."""
import json
import random
import unittest

from edgepulse import oracle


def fixture():
    rng = random.Random(14159265)
    centers = tuple(rng.getrandbits(64) for _ in range(10))
    rows = [(rng.getrandbits(64), rng.randrange(10)) for _ in range(80)]
    return centers, rows


def direct_table(rows, centers):
    # The reference operates on *differences* and adds separate integer
    # counts. The predictor expands each *image* before taking differences.
    table = [[] for _ in range(256)]
    for x, _ in rows:
        distances = []
        for center in centers:
            d = x ^ center
            counts = [d.bit_count()]
            for k in range(8):
                extra = oracle.layer(d, k)
                counts += [value + extra for value in counts]
            distances.append(counts)
        for result, values in zip(table, zip(*distances, strict=True), strict=True):
            result.append(values.index(min(values)))
    return table


def hits(rows, predictions):
    return sum(y == pred for (_, y), pred in zip(rows, predictions, strict=True))


class EdgeOracle(unittest.TestCase):
    def test_pair_wiring_cancellation_and_extremes(self):
        for k in range(8):
            for i in range(32):
                low = 1 << i
                high = 1 << (32 + (i ^ k))
                self.assertEqual(oracle.layer(low, k), 1)
                self.assertEqual(oracle.layer(high, k), 1)
                for j in range(8):
                    self.assertEqual(oracle.layer(low | high, j), 0 if j == k else 2)
        ones = (1 << 64) - 1
        for mask in range(256):
            self.assertEqual(oracle.distance(0, mask), 0)
            self.assertEqual(oracle.distance(ones, mask), 64)
            self.assertEqual(oracle.distance(0xffffffff, mask), 32 * (1 + mask.bit_count()))
        # A truncated eight-bit distance would give digit zero the win.
        self.assertEqual(oracle.predict(0, (0xffffffff,) + (ones,) * 9, 255), 1)

    def test_all_masks_and_candidate_scores(self):
        centers, rows = fixture()
        rows = rows[:12]
        table = direct_table(rows, centers)
        for mask, predicted in enumerate(table):
            self.assertEqual(oracle.predictions(rows, centers, mask), predicted)
            self.assertEqual([oracle.predict(x, centers, mask) for x, _ in rows], predicted)
            expected = [(k, hits(rows, table[mask | (1 << k)]))
                        for k in range(8) if not mask & (1 << k)]
            self.assertEqual(list(oracle.scores(rows, centers, mask).items()), expected)

    def test_exhaustive_fixed_comparison_and_evaluation(self):
        centers, rows = fixture()
        windows = [rows[i:i+10] for i in range(0, 40, 10)]
        validation = rows[40:60]
        test = rows[60:] + [rows[0], rows[40], rows[40]]
        design = direct_table(rows[:40], centers)
        history = [0]
        for index, window in enumerate(windows):
            parent = history[-1]
            candidates = [parent | (1 << k) for k in range(8) if not parent & (1 << k)]
            history.append(max(candidates, key=lambda m: hits(window, design[m][10*index:10*index+10])))
        result = oracle.quality(windows, validation, test, centers, history)
        self.assertEqual(json.loads(json.dumps(result)), result)
        self.assertEqual(result['history'], history)
        self.assertEqual(result['design_n'], 40)
        self.assertEqual(result['overlap']['test'], dict(n=23, unique_inputs=22,
                         rows_seen_in_design=1, rows_seen_in_validation=2))
        held = direct_table(test, centers)
        for step, stage in enumerate(result['stages']):
            scores = [[m, hits(rows[:40], p)] for m, p in enumerate(design) if m.bit_count() == step]
            self.assertEqual(len(scores), (1, 8, 28, 56, 70)[step])
            self.assertEqual(stage['fixed_scores'], scores)
            best, count = max(scores, key=lambda item: item[1])
            self.assertEqual((stage['fixed_mask'], stage['fixed_design_correct']), (best, count))
            self.assertEqual(stage['design_correct'], dict(scores)[history[step]])
            report = stage['test']
            chosen = held[history[step]]
            self.assertEqual(list(map(int, report['predictions'])), chosen)
            self.assertEqual(list(map(int, report['fixed_predictions'])), held[best])
            self.assertEqual(report['correct'], hits(test, chosen))
            for rival, mask in [('baseline', 0), ('fixed', best)]:
                self.assertEqual(report[rival + '_correct'], hits(test, held[mask]))
                paired = report['vs_' + rival]
                self.assertEqual(paired['gain'] - paired['loss'], hits(test, chosen) - hits(test, held[mask]))
                self.assertEqual(paired['disagree'], sum(a != b for a, b in zip(chosen, held[mask])))
                self.assertEqual(sum(paired.values()) - paired['disagree'], len(test))
            for row in report['classes']:
                indices = [j for j, (_, y) in enumerate(test) if y == row['digit']]
                self.assertEqual(row['n'], len(indices))
                for key, mask in [('correct', history[step]), ('fixed_correct', best), ('baseline_correct', 0)]:
                    self.assertEqual(row[key], sum(held[mask][j] == row['digit'] for j in indices))
        changed = [(x, (y+1) % 10) for x, y in validation]
        second = oracle.quality(windows, changed, None, centers, history)
        for a, b in zip(result['stages'], second['stages'], strict=True):
            self.assertIsNone(b['test'])
            self.assertEqual(a['fixed_scores'], b['fixed_scores'])
            self.assertEqual(a['fixed_mask'], b['fixed_mask'])
            self.assertEqual(a['validation']['predictions'], b['validation']['predictions'])

    def test_distinct_wrong_digits_still_disagree(self):
        result = oracle._paired([1] * 5, [1, 1, 2, 2, 2], [1, 2, 1, 3, 2])
        self.assertEqual(result, dict(gain=1, loss=1, both_correct=1, both_wrong=2, disagree=3))

    def test_ties_and_corrupted_history(self):
        centers = (7,) * 10
        rows = [(0, 0), (5, 1)]
        self.assertEqual(oracle.predictions(rows, centers, 255), [0, 0])
        history = [0, 1, 3, 7, 15]
        report = oracle.quality([rows] * 4, None, rows, centers, history)
        self.assertEqual([step['fixed_mask'] for step in report['stages']], history)
        for corrupt in (history[:-1], [0, 2, 3, 7, 15], [0, 1, 3, 7, 7],
                        [0, 1, 3, 7, 31], [False, 1, 3, 7, 15]):
            with self.assertRaises(ValueError):
                oracle.quality([rows] * 4, None, rows, centers, corrupt)

    def test_reject_out_of_domain(self):
        centers, _ = fixture()
        for mask in [-1, 256, True, 1.0]:
            with self.assertRaises(ValueError):
                oracle.predict(0, centers, mask)
        for x in [1 << 64, -1, False]:
            with self.assertRaises(ValueError):
                oracle.layer(x, 0)
        with self.assertRaises(ValueError):
            oracle.layer(0, 8)
        with self.assertRaises(ValueError):
            oracle.predict(0, centers[:9], 0)
        for rows in ([], [(1, -1)], [(1, 0), (2, 10)], [(1, False)], [(-1, 5)]):
            with self.assertRaises(ValueError):
                oracle.scores(rows, centers, 0)
