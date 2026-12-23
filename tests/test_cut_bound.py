"""Adverse checks for the stronger finite loss bounds."""
from itertools import combinations, product
import json
import unittest

from bridge import cut_bound as cut


class CutBoundTests(unittest.TestCase):
    def test_exact_results(self):
        self.assertEqual(cut.verify(), dict(
            single_x=160, proportional_x=136, cut_min=30,
            cycle_min_if_tight=6, few_intervals_matching_min=[62, 58],
            single_loss_min=1115, proportional_loss_min=900))

    def test_cycle_matching_and_orientation(self):
        edges, = [g['edges'] for g in json.loads(cut.SOURCE.read_bytes())['graphs']
                  if g['vertices'] == cut.N]
        for i, e, message in [(0, [1, 0], 'directed cycle'),
                              (-1, [0, 0], 'matching'),
                              (-1, edges[-1][::-1], 'different ordered edges')]:
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                changed = edges.copy()
                changed[i] = e
                cut.pinned_graph(changed)

    def test_residual_on_complete_graph_and_disconnected_copy(self):
        # K4 has eigenvalues 3, -1, -1, -1. Two disjoint copies give a
        # second eigenvalue of 3 and must fail the spectral threshold.
        graph = [[j for j in range(4) if i != j] for i in range(4)]
        self.assertEqual(cut.residual(graph), 3*cut.polynomial(-1, 50)**2)
        two = graph + [[v+4 for v in row] for row in graph]
        self.assertGreater(cut.residual(two), cut.polynomial(cut.LIMIT, 50)**2)

    def test_walk_bound_rounds_using_parity(self):
        # At x=134 the walk count alone no longer certifies 30.
        self.assertEqual([cut.cut_floor(x) for x in (134, 135, 136, 160)],
                         [28, 29, 30, 30])

    def test_charge_against_best_private_completion(self):
        # On two smaller cycles check every choice of point and marker pairs.
        # Work directly in presses. Buy the whole words with the highest
        # remaining savings, without assigning any credits to individual pairs.
        for n in (4, 6):
            cycle = [(i, (i+1) % n) for i in range(n)]
            edges = cycle + [(i, i+n//2) for i in range(n//2)]
            for point in product((0, 1), repeat=n):
                x = sum(point)
                h = sum(point[u] != point[v] for u, v in cycle)
                for marker in product((0, 1), repeat=len(edges)):
                    c = sum(point[v] != s for edge, s in zip(edges, marker) for v in edge)
                    slots = 3*len(edges) - x - sum(marker)
                    for prop in (False, True):
                        savings = [3*400]*(2*n)
                        seen = [0]*n
                        for j, ((u, v), s) in enumerate(zip(edges, marker)):
                            high = 708 + 4*seen[u]
                            low = 428 + 4*seen[v]
                            seen[u] += 1
                            seen[v] += 1
                            square = 1600 - high - low - int(prop or j == 0)
                            savings.extend([(3-point[u]-s)*high, (3-point[v]-s)*low,
                                            (3-2*s)*square])
                        # Cancel one press per copy on both sides.
                        loss = sum(sorted(savings, reverse=True)[slots:]) - 2*n*3*400
                        if prop:
                            self.assertGreaterEqual(2*loss, 72*c + 13*h - 3*x - c)
                        else:
                            self.assertGreaterEqual(loss, 36*c + 6*h - 1)

    def test_intervals_against_every_small_subset(self):
        # Test independent enumeration with several different placements.
        for matching in ([(0, 2), (1, 3), (4, 7), (5, 9), (6, 8)],
                         [(i, i+5) for i in range(5)],
                         [(i, i+1) for i in range(0, 10, 2)]):
            for x in range(2, 10):
                best = min(sum((u in s) != (v in s) for u, v in matching)
                           for s in combinations(range(10), x)
                           if sum((i-1) % 10 not in s for i in s) <= 2)
                self.assertEqual(cut.few_intervals(matching, x), best)
