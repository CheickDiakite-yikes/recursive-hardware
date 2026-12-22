"""Re-evaluate the 46 single-copy variations fixed at d6c3496."""
from collections import Counter, deque
from itertools import combinations
from functools import lru_cache
import json
from pathlib import Path
import sys

from bridge.check import cost_fn
from tools.record import require, save

BASE = Path(__file__).resolve().parent
SHARED = frozenset({"AA", "BB", "CC", "DD"})


def label(ds):
    return " ".join(sorted(ds))


def moves(box, pool):
    for x in sorted(box):
        less = box - {x}
        yield less
        for y in pool:
            if y not in box:
                yield less | {y}
    if len(box) < 8:
        for y in pool:
            if y not in box:
                yield box | {y}


def experiment(word, delta):
    doc = json.loads((BASE/"instance.json").read_bytes())
    counts = doc["old"] | doc["other"]
    start = frozenset(doc["old"])
    if word:
        counts[word] += delta
    require(min(counts[w] for w in start) > max(counts[w] for w in counts if w not in start),
            "starting ranks changed")
    pool = sorted(set(counts) | SHARED)
    # In this projected alphabet every available proper piece is disjoint
    # from the others in a given word. Count the exploitable pairs directly.
    menus = {}
    best = 10**9
    for j in range(5):
        for subset in combinations(sorted(SHARED), j):
            raw = {w: (4-sum(s in w for s in subset))*count for w, count in counts.items()}
            prizes = {w: raw[w]-counts[w] for w in counts}
            base = sum(raw.values())
            menus[frozenset(subset)] = base, prizes
            best = min(best, base-sum(sorted(prizes.values(), reverse=True)[:7-j]))

    @lru_cache(maxsize=100000)
    def cost(box):
        base, prizes = menus[box & SHARED]
        return base - sum(prizes[w] for w in box if w not in SHARED)

    first = cost(start)
    result = dict(word=word, delta=delta, start=first, best=best)
    if best == first:
        return result | dict(outcome="no improvement")
    require(best < first, "start beats optimal")
    prev = {start: None}
    todo = deque([start])
    while todo:
        box = todo.popleft()
        if len(box) <= 7 and cost(box) < first:
            path = []
            while box is not None:
                path.append([cost(box), label(box)])
                box = prev[box]
            return result | dict(outcome="one spare works", path=path[::-1])
        for nxt in moves(box, pool):
            if nxt not in prev and cost(nxt) <= first:
                todo.append(nxt)
                prev[nxt] = box
    return result | dict(outcome="blocked", closed=sorted(map(label, prev)))


def check(row):
    # Recompute with the full eight-segmentation evaluator and separately
    # enumerate every reachable boundary via the Cartesian product of edits.
    doc = json.loads((BASE/"instance.json").read_bytes())
    counts = doc["old"] | doc["other"]
    start = frozenset(doc["old"])
    if row["word"]:
        counts[row["word"]] += row["delta"]
    pool = frozenset(counts) | SHARED
    cost = cost_fn([w for w, m in counts.items() for _ in range(m)])
    require(cost(start) == row["start"], "start")
    opt = cost(start)
    for n in range(5):
        for subset in combinations(SHARED, n):
            shared = frozenset(subset)
            buy = sorted(counts, key=lambda w: (cost(shared | {w}), w))
            opt = min(opt, cost(shared | set(buy[:7-n])))
    require(opt == row["best"], "endpoint")
    if opt == row["start"]:
        require(row["outcome"] == "no improvement", "false victory")
    elif row["outcome"] == "one spare works":
        prev = None
        for v, names in row["path"]:
            x = frozenset(names.split())
            require(x <= pool and len(x) <= 8 and cost(x) == v <= cost(start), "bad price")
            require(x == start if prev is None else max(len(prev-x), len(x-prev)) == 1, "move")
            prev = x
        require(len(prev) <= 7 and cost(prev) < cost(start), "path did not win")
    else:
        require(row["outcome"] == "blocked", "unknown result")
        cut = {frozenset(s.split()) for s in row["closed"]}
        require(start in cut, "start missing")
        for x in cut:
            require(x <= pool and len(x) <= 8 and cost(x) <= cost(start), "illegal state")
            require(len(x) > 7 or cost(x) == cost(start), "cheaper endpoint in cut")
            for a in [None, *x]:
                for b in [None, *(pool-x)]:
                    y = (x - {a}) | ({b} if b else set())
                    require(len(y) > 8 or y in cut or cost(y) > cost(start), "leaking cut")


def run(pilot=False):
    doc = json.loads((BASE/"instance.json").read_bytes())
    cases = [("", 0)] + [(w, d) for w in doc["old"] | doc["other"] for d in [-1, 1]]
    if pilot:
        cases = [cases[i] for i in (0, 1, 16, 24)]
    rows = []
    for w, d in cases:
        row = experiment(w, d)
        check(row)
        rows.append(row)
        print(w or "original", d, row["start"], row["best"], row["outcome"], flush=True)
    require(rows[0]["outcome"] == "blocked", "original")
    print(Counter(r["outcome"] for r in rows[1:]))
    return rows


if __name__ == "__main__":
    output = run("--pilot" in sys.argv)
    if len(sys.argv) > 1 and "--pilot" not in sys.argv:
        save(Path(sys.argv[1]), output)
    elif "--pilot" not in sys.argv:
        require(output == json.loads((BASE/"sensitivity.json").read_bytes()), "record mismatch")
