"""Reported examples, split counts, gate boundaries and adverse checks."""
import json
import unittest

from flagship import handwriting as hw


class HandwritingReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = hw.collect()
        cls.opt, cls.sem = cls.data['optical'], cls.data['semeion']

    def test_archived_results_and_overlap(self):
        self.assertEqual(self.data, json.loads(hw.PATH.read_bytes()))
        self.assertEqual(self.opt['overlap'], dict(fit=80, design=5, service=2, validation=1,
                         all=88, raw_distinct_vectors=0, test_unique=1750))
        self.assertEqual(self.sem['overlap']['all'], 0)
        for method, full, unseen in [('pulse1', (1271, 126, 250), (1184, 115, 250)),
                                     ('pulse2', (1397, 44, 42), (1321, 44, 42))]:
            for split, prefix, scores in [('test', (1797, 1395), full), ('unseen', (1709, 1319), unseen)]:
                x = self.opt[method][split]
                self.assertEqual((x['n'], x['before'], x['after'], x['gain'], x['loss']), prefix+scores)

    def test_two_different_selections(self):
        row = self.opt['row_search']
        self.assertEqual(row['dropped_rows'], [1, 2, 5, 7])
        self.assertEqual([i for i, n in row['scores'][1] if n == 91], [2, 5])
        self.assertTrue(row['matched_best_mask'])
        self.assertEqual((row['design_before'], row['design_after'], row['pooled_best'],
                          row['pooled_candidates'], row['pooled_ties']), (387, 366, 366, 70, 1))
        x = self.opt['support']
        self.assertEqual((x['kept'], x['varying'], x['kept_constant'], x['dropped_varying']), (32, 35, 14, 17))
        self.assertGreater(min(x['varying_by_row']), 0)
        self.assertEqual(self.opt['example'], dict(index=8, number=9, label=8, pixels='3c643c18382c3c1c',
                         predictions=[8, 8, 6, 6, 1], exact=8, tied=[1, 4, 8], distance=6, in_training=False))

    def test_gate_uses_original_splits_and_exact_inequalities(self):
        self.assertFalse(self.data['pulse2_gate'])
        for dataset, split, ok in ((self.opt, 'test', True), (self.opt, 'validation', False),
                                   (self.sem, 'test', False)):
            result = dataset['pulse2'][split]
            self.assertTrue(result['within_two_pp'])
            self.assertIs(result['strict_gain'], ok)
            self.assertIs(result['passed'], ok)
            self.assertNotIn('passed', dataset['pulse2']['unseen'])
        for original, pooled, ok in [(49, 52, True), (49, 53, False), (50, 49, False)]:
            self.assertIs(hw.gate(dict(n=100, before=original, after=50, pooled=pooled))['passed'], ok)

    def test_faulty_pixel_witness(self):
        proof = json.loads((hw.ROOT/'pulse/support.json').read_bytes())
        proof['witnesses'][0]['y'] ^= 1
        with self.assertRaisesRegex(ValueError, 'one-pixel witness'):
            hw.support(proof['centroids'], hw.FULL, proof)
