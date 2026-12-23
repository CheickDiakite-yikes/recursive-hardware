"""Adverse checks for the 1,440-slot examples."""
import json
import unittest

from flagship import certificate as c


class CertificateTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(c.SOURCE.read_bytes())
        self.large, = [g for g in self.data['graphs'] if g['vertices'] == c.N]

    def test_finite_certificate(self):
        self.assertEqual(c.verify(), dict(
            k=1440, start=1_791_999, goal=1_791_998, local_comparisons=5600,
            proportional_start=1_791_520, proportional_goal=1_791_040,
            crossings_min=14, peak_loss_min=391, proportional_loss_min=145))

    def test_full_order_needs_the_other_words(self):
        primary, spare = c.prices(self.large['edges'], False)
        self.assertEqual((len(primary), len(spare)), (1440, 640))
        self.assertEqual(set(spare.values()), {400})
        self.assertEqual(sum(primary.values()), 767999)
        self.assertEqual(3*sum(spare.values()), 768000)
        self.assertEqual(3*sum(spare.values()) - sum(primary.values()), 1)
        # Without the additional 640 words the starting box already
        # prints every copy in a single press. Reject that truncated order.
        with self.assertRaisesRegex(ValueError, "slot counts"):
            c.bills(primary, {})

    def test_one_walk_missing(self):
        self.data['walk']['trace'] -= 1
        with self.assertRaisesRegex(ValueError, 'walk trace'):
            c.verify(self.data)

    def test_invalid_graph(self):
        edges = self.large['edges']
        for first, reason in [([1, 1], 'loop'), ([0, c.N], 'vertex'),
                              ([0, 2], 'degree')]:
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                c.adjacency([first] + edges[1:])
        # Eighty disjoint copies of K4 have the correct size and degrees.
        isolated = [(i+a, i+b) for i in range(0, c.N, 4)
                    for a in range(4) for b in range(a+1, 4)]
        with self.assertRaisesRegex(ValueError, 'disconnected'):
            c.adjacency(isolated)

    def test_wrong_price(self):
        self.large['proportional']['goal'] += 1
        with self.assertRaisesRegex(ValueError, 'proportional accounting'):
            c.verify(self.data)

    def test_greedy_tie(self):
        main, spare = c.prices(self.large['edges'], False)
        # Make the three remaining incidences on one original equally heavy.
        for word in main:
            if word[:2] == (0, 0):
                main[word] = 708
        with self.assertRaisesRegex(ValueError, 'greedy tie'):
            c.bills(main, spare)


if __name__ == '__main__':
    unittest.main()
