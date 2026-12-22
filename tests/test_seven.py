import json
import lzma
import unittest
from itertools import combinations

from seven.check import base, verify
from seven.upper import check_case, verify as upper


def subsets(items):
    for k in range(len(items)+1):
        yield from combinations(items, k)


class Seven(unittest.TestCase):
    def setUp(self):
        self.instance = json.loads((base/"instance.json").read_bytes())
        self.cert = json.loads((base/"cert.json").read_bytes())
        with lzma.open(base/"layer.jsonl.xz") as f:
            self.example = f.readline()

    def test_complete(self):
        with lzma.open(base/"layer.jsonl.xz") as f:
            summary = upper(f)
        totals = [sum(v[name] for v in summary.values())
                  for name in ("classes", "labeled", "schedules", "inequalities")]
        self.assertEqual(totals, [899, 214906, 9863, 22886])
        self.assertEqual(verify(self.instance, self.cert),
                         [(0, 2227, 39), (1, 2083, 244), (2, 2082, 0)])

    def test_missing_or_repeated_class(self):
        with self.assertRaisesRegex(ValueError, "missing graph"):
            upper([self.example])
        with self.assertRaisesRegex(ValueError, "repeated graph"):
            upper([self.example]*2)

    def test_multipliers(self):
        edges, states, conflicts = json.loads(self.example)
        with self.assertRaisesRegex(ValueError, "uncovered"):
            check_case(edges, states, [])
        for w, error in [(0, "bad term"), (-1, "bad term"), (1.0, "bad term"),
                         (2, "multiplier inequality")]:
            conflicts[0][0][1] = w
            with self.assertRaisesRegex(ValueError, error):
                check_case(edges, states, conflicts)

    def test_illegal_edge_and_capacity(self):
        edges, states, conflicts = json.loads(self.example)
        with self.assertRaisesRegex(ValueError, "illegal pair"):
            check_case([[0, 1]]*3, states, conflicts)
        states[0] = 15  # one row, all three columns
        with self.assertRaisesRegex(ValueError, "capacity"):
            check_case(edges, states, conflicts)

    def test_faulty_path(self):
        self.cert[0]["path"].pop(1)
        with self.assertRaisesRegex(ValueError, "illegal transition"):
            verify(self.instance, self.cert)

    def test_false_bill(self):
        self.cert[0]["path"][1][0] -= 1
        with self.assertRaisesRegex(ValueError, "path price"):
            verify(self.instance, self.cert)

    def test_unsealed(self):
        cut = self.cert[0]["closed"]
        # Keep the sizes internally consistent while dropping a real neighbor.
        cut["component"].remove(self.cert[0]["path"][1][1])
        cut["size_histogram"]["7"] -= 1
        with self.assertRaisesRegex(ValueError, "unsealed|boundary size|disconnected"):
            verify(self.instance, self.cert)

    def test_hand_table(self):
        # Enumerate all 128 possible sets of missing originals per shared set.
        # Read the printed numbers back so a transcription error fails too.
        w = self.instance["old"]
        protected = {s for s in w if w[s] == 97}
        fees = dict.fromkeys("ABCD", 144)
        for s, count in self.instance["other"].items():
            if len(set(s)) < 4:
                fees[s[0]] -= count
        table = []
        labels = ("empty", *("".join(s) for s in list(subsets("ABCD"))[1:]))
        for label in labels:
            shared = set() if label == "empty" else set(label)
            prices = []
            for missing in subsets(w):
                h = sum(fees[i] for i in shared)
                for s in missing:
                    h += w[s]*(3-len(set(s) & shared))-144
                prices.append((len(protected.intersection(missing)), h))
            result = [min(h for k, h in prices if k == i) for i in [0, 1]]
            result.append(min(h for k, h in prices))
            table.append("| " + label + " | " + " | ".join(map(str, result)) + " |")
        self.assertIn("\n".join(table), (base/"PROOF.md").read_text())

    def test_more_parallel_pairs(self):
        from seven.coverage import main
        from seven.upper import expected
        actual = main()
        self.assertEqual(actual, json.loads((base/"coverage.json").read_text()))
        self.assertEqual([r["better"] for r in actual["examples"]], [1, 1, 1])
        self.assertEqual([r["start"]-r["floors"][1] for r in actual["examples"]], [1, 1, 1])
        self.assertEqual([expected(k, 4)-expected(k) for k in (3, 4, 5)], [3, 60, 1190])
        self.assertEqual(expected(5, 5)-expected(5, 4), 10)

    def test_single_edits(self):
        from collections import Counter
        from seven.sensitivity import run
        rows = run()
        self.assertEqual(rows, json.loads((base/"sensitivity.json").read_bytes()))
        self.assertEqual(Counter(row["outcome"] for row in rows[1:]),
                         {"no improvement": 23, "one spare works": 23})

    def test_distance(self):
        old = self.instance["old"]
        counts = old | self.instance["other"]
        def price(box, c, edit):
            result = 0
            for w, count in counts.items():
                shortest = [0]
                for i in range(1, 5):
                    shortest.append(1+min(shortest[j] for j in range(i)
                                          if i == j+1 or w[j:i] in box))
                result += (count*c + edit*(w == "abcd")) * shortest[-1]
            return result
        for c in [1, 2, 3, 4, 17, 10**20]:
            h = (c + 2)//3
            self.assertLess(3*(h-1), c)
            self.assertLessEqual(c, 3*h)
            for delta in [h-1, h]:
                with self.subTest(c=c, delta=delta):
                    gone = price(self.instance["destination"], c, -delta) >= price(old, c, -delta)
                    self.assertEqual(gone, h == delta)
                    path = [price(s.split(), c, delta) for _, s in self.cert[1]["path"]]
                    self.assertLess(path[-1], path[0])
                    self.assertEqual(max(path) == path[0], h == delta)
