import json
from itertools import permutations
import unittest

from seven import transfer as t


class Transfer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(t.encode(t.study()))
        cls.job = json.loads((t.HERE / "instance.json").read_bytes())

    def test_complete(self):
        self.assertEqual(self.data, json.loads((t.HERE / "transfer.json").read_bytes()))
        rows = self.data["transfers"]
        names = self.job["old"] | self.job["other"]
        self.assertEqual(len(rows), 506)
        self.assertEqual({(i, j) for i, j, *_ in rows}, set(permutations(names, 2)))
        summary = self.data["summary"]
        self.assertEqual(sum(summary["total_by_size"]), 638274270314)
        self.assertEqual(summary["three_cheapest_levels_at_seven"], [[-1, 1], [0, 1], [28, 3]])
        self.assertEqual(summary["transfers"], {"blocked": 52, "safe": 303, "no gain": 151})
        self.assertEqual(summary["blocked_with_a_changed_crossing"], 22)
        self.assertEqual(summary["start_component"], 244)
        self.assertEqual(summary["spread_six_at_one"], 3)

    def test_adverse_transfer(self):
        result = {(i, j): rest for i, j, *rest in self.data["transfers"]}
        self.assertEqual(result["BBDD", "AADD"], [-1, 1, 247, "blocked"])
        self.assertEqual(result["AADD", "BBDD"], [-1, 0, 1038, "safe"])
        self.assertEqual(result["AAmn", "CCyz"][-1], "blocked")
        self.assertEqual(result["CCyz", "AAmn"][-1], "safe")

    def test_agrees_with_projected_single_edits(self):
        results = {(i or j, -1 if i else 1): status for i, j, *_, status in self.data["single_edits"]}
        projected = json.loads((t.HERE / "sensitivity.json").read_bytes())
        mapping = {"no improvement": "no gain", "one spare works": "safe"}
        self.assertEqual(results, {(r["word"], r["delta"]): mapping[r["outcome"]]
                                   for r in projected if r["word"]})

    def test_projected_transfer_replay(self):
        # With every private piece upgraded to its word, the only proper
        # pieces left are disjoint end pairs. Generate moves outwards from
        # the start instead of building the inventory or using its cut.
        from functools import cache
        from seven.sensitivity import moves, SHARED

        counts = self.job["old"] | self.job["other"]
        start = frozenset(self.job["old"])
        target = frozenset(self.job["destination"])
        pool = sorted(counts.keys() | SHARED)
        names = list(counts)

        @cache
        def price(box):
            cost = [1 if w in box else 4 - (w[:2] in box) - (w[2:] in box) for w in names]
            diff = [p - (1 if w in start else 4) for p, w in zip(cost, names)]
            return sum(counts[w]*v for w, v in zip(names, diff)), diff

        seen, todo, adj = {start}, [start], {}
        while todo:
            x = todo.pop()
            adj[x] = {s for s in moves(x, pool) if price(s)[0] <= 6}
            todo.extend(adj[x] - seen)
            seen.update(adj[x])
        self.assertEqual(len(seen), 474)
        self.assertEqual({s for s in seen if len(s) <= 7}, {start, target})

        def walk(source, allowed):
            reached = {source}
            while new := (set().union(*(adj[s] for s in reached)) & allowed) - reached:
                reached.update(new)
            return reached

        low = {s for s in seen if price(s)[0] <= -6}
        a, b = walk(start, low), walk(target, low)
        cut = {s for s in seen if a & adj[s] and b & adj[s]}
        self.assertEqual(sorted([price(s)[0], " ".join(sorted(s))] for s in cut),
                         self.data["crossings"])
        self.assertNotIn(target, walk(start, seen - cut))
        self.assertEqual(max(max(price(s)[1])-min(price(s)[1]) for s in cut), 5)
        for i, j, delta, least, _, status in self.data["transfers"]:
            p, q = names.index(i), names.index(j)
            def bill(s):
                v, diff = price(s)
                return v + diff[q] - diff[p]
            reached = walk(start, {s for s in seen if bill(s) <= 0})
            self.assertEqual(bill(target), delta)
            self.assertEqual(min(map(bill, cut)), least)
            self.assertEqual(status, "no gain" if delta >= 0 else
                             "safe" if target in reached else "blocked", (i, j))
            if status == "blocked":
                unchanged = all(price(s)[1][p] == price(s)[1][q] for s in cut)
                self.assertEqual(unchanged, i[:2] == j[:2])
                if not unchanged:
                    self.assertTrue((i, j) == ("BBDD", "AADD") or
                                    (i[:2], j[:2]) in {("AA", "CC"), ("BB", "DD")})

    def test_detour_avoiding_cut(self):
        # Two endpoints, one direct crossing and an additional two-step detour.
        edges = [0b01100, 0b10100, 0b00011, 0b10001, 0b01010]
        with self.assertRaisesRegex(ValueError, "bypass"):
            t.find_cut(edges, [0, -1, 1, 1, 1], 0, 1)

    def test_scaled_boundaries(self):
        counts = self.job["old"] | self.job["other"]
        cert = json.loads((t.HERE / "cert.json").read_bytes())
        path = [set(row.split()) for _, row in cert[1]["path"]]

        def presses(word, box):
            best = [0]
            for stop in range(1, len(word) + 1):
                best.append(1 + min(best[i] for i in range(stop)
                                    if i == stop-1 or word[i:stop] in box))
            return best[-1]

        def relative(box, c, moved):
            return sum((c * n + moved * ((w == "abcd") - (w == "BBCC"))) *
                       (presses(w, box) - presses(w, path[0])) for w, n in counts.items())

        for c in [*range(1, 32), 10**30 + 1]:
            open_path, lose_goal = (c + 4)//5, (c + 3)//4
            self.assertLess(relative(path[-1], c, open_path), 0)
            self.assertEqual(max(relative(x, c, open_path) for x in path), 0)
            self.assertGreater(max(relative(x, c, open_path-1) for x in path), 0)
            self.assertGreaterEqual(relative(path[-1], c, -lose_goal), 0)
            self.assertLess(relative(path[-1], c, 1-lose_goal), 0)
