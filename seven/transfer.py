"""Independent, unprojected check of the seven-stamp job and fixed-total edits.

Read only instance.json for the calculation. With no arguments, compare the
result to the archived answer at the end. Pass --print to emit a fresh answer.
Python 3.10+, no project imports or solver.
"""
from collections import Counter, defaultdict
from itertools import combinations, permutations
import json
from math import comb
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
CAP = 8
LIMIT = 6  # Two unit edits can change a relative price by at most six.


def need(test, reason):
    if not test:
        raise ValueError(reason)


def subsets(values):
    values = sorted(values)
    for n in range(len(values) + 1):
        for choice in combinations(values, n):
            yield frozenset(choice)


def segmentations(word):
    for cuts in subsets(range(1, len(word))):
        ends = [0, *sorted(cuts), len(word)]
        yield len(ends) - 1, frozenset(word[i:j] for i, j in zip(ends, ends[1:]) if j-i > 1)


def menus(counts, start):
    """Fix the shared stamps. All remaining choices belong to disjoint words."""
    ways = {w: list(segmentations(w)) for w in counts}
    pieces = {w: frozenset().union(*(s for _, s in choices)) for w, choices in ways.items()}
    owners = Counter(p for group in pieces.values() for p in group)
    common = {p for p, n in owners.items() if n > 1}
    need(len(owners) == 115 and len(common) == 4, "stamp inventory")
    for shared in subsets(common):
        rows = []
        for w, n in counts.items():
            choices = []
            for private in subsets(pieces[w] - common):
                presses = min(k for k, req in ways[w] if req <= shared | private)
                diff = presses - (1 if w in start else 4)
                choices.append((private, diff, diff * n))
            rows.append(choices)
        yield shared, rows


def histogram(shared, rows):
    """Count every dictionary by size and relative bill, retaining multiplicity."""
    result = {len(shared): Counter({0: 1})}
    for row in rows:
        following = defaultdict(Counter)
        for (extra, cost), mult in Counter((len(x), v) for x, _, v in row).items():
            for k, bills in result.items():
                if k + extra <= CAP:
                    target = following[k + extra]
                    for bill, count in bills.items():
                        target[bill + cost] += mult * count
        result = following
    return result


def nearby(shared, rows):
    """Expand concrete dictionaries, pruning only by an exact suffix minimum."""
    minima = [[0] * (CAP + 1) for _ in range(len(rows) + 1)]
    for i in reversed(range(len(rows))):
        for room in range(CAP + 1):
            minima[i][room] = min(v + minima[i+1][room-len(x)]
                                  for x, _, v in rows[i] if len(x) <= room)

    def visit(i, box, diff, total):
        room = CAP - len(box)
        if room < 0 or total + minima[i][room] > LIMIT:
            return
        if i == len(rows):
            yield box, (total, diff)
        else:
            for x, d, v in rows[i]:
                yield from visit(i+1, box | x, diff + (d,), total + v)

    yield from visit(0, shared, (), 0)


def inventory(counts, start):
    hist = defaultdict(Counter)
    states = {}
    for shared, rows in menus(counts, start):
        for k, bins in histogram(shared, rows).items():
            hist[k].update(bins)
        states.update(nearby(shared, rows))
    for k in range(CAP + 1):
        need(hist[k].total() == comb(115, k), "incomplete inventory")
        actual = Counter(b for s, (b, _) in states.items() if len(s) == k)
        need(actual == {v: n for v, n in hist[k].items() if v <= LIMIT}, "nearby census")
    return hist, states


def graph(boxes):
    # Direct definition of a legal move. Integer masks are sets of vertices.
    edges = [0] * len(boxes)
    for j, y in enumerate(boxes):
        for i in range(j):
            x = boxes[i]
            if len(x-y) <= 1 and len(y-x) <= 1:
                edges[i] |= 1 << j
                edges[j] |= 1 << i
    return edges


def mask(indices):
    return sum(1 << i for i in indices)


def indices(bits):
    while bits:
        bit = bits & -bits
        yield bit.bit_length() - 1
        bits -= bit


def reach(edges, source, allowed):
    todo = allowed & (1 << source)
    reached = todo
    while todo:
        bit = todo & -todo
        new = edges[bit.bit_length()-1] & allowed & ~reached
        reached |= new
        todo = (todo ^ bit) | new
    return reached


def find_cut(edges, prices, a, b):
    # No internal vertex on either approach can go over budget even after
    # a total absolute weight change of two. Allow the two endpoints explicitly.
    low = mask(i for i, p in enumerate(prices) if p <= -LIMIT)
    left = reach(edges, a, low | (1 << a))
    right = reach(edges, b, low | (1 << b))
    need(not left & right and not any(edges[i] & right for i in indices(left)), "overlap")
    cut = {i for i, row in enumerate(edges) if row & left and row & right}
    other = reach(edges, a, ~mask(cut))
    need(not (other >> b & 1), "bypass")
    return cut, [x.bit_count() for x in (left, right, other)]


def study():
    doc = json.loads((HERE/"instance.json").read_text())
    counts = doc["old"] | doc["other"]
    names = list(counts)
    start, goal = frozenset(doc["old"]), frozenset(doc["destination"])
    need(len(start) == len(goal) == 7 and all(len(w) == 4 for w in counts), "job")
    need(min(counts.values()) > 2, "edit domain")
    hist, states = inventory(counts, start)
    boxes = list(states)
    prices, diff = zip(*states.values())
    a, b = boxes.index(start), boxes.index(goal)
    need(prices[a] == 0 and prices[b] == -1 and not any(diff[a]), "endpoints")
    need({s for s in states if len(s) <= 7} == {start, goal}, "third endpoint")
    edges = graph(boxes)
    safe = mask(i for i, p in enumerate(prices) if p <= 0)
    original = reach(edges, a, safe)
    need(not (original >> b & 1), "unmodified win")

    cut, sizes = find_cut(edges, prices, a, b)
    need(Counter(prices[i] for i in cut) == {1: 22, 2: 36}, "cut prices")
    def spread(i):
        return max(diff[i]) - min(diff[i])

    need(spread(b) == 4 and max(map(spread, cut)) == 5, "transfer bound")
    source, dest = names.index("BBCC"), names.index("abcd")
    need(any(prices[i] == 1 and diff[i][source]-diff[i][dest] == 5 for i in cut),
         "attainment")
    need(diff[b][source]-diff[b][dest] == 4, "reverse transfer")

    def trial(i, j):
        # A missing source or destination denotes a single copy addition or loss.
        after = [p + (v[j] if j is not None else 0) - (v[i] if i is not None else 0)
                 for p, v in zip(prices, diff)]
        active = mask(k for k, val in enumerate(after) if val <= 0)
        component = reach(edges, a, active)
        won = bool(component >> b & 1) and after[b] < 0
        crossing = min(after[k] for k in cut)
        need(won == (after[b] < 0 and crossing <= 0), "cut disagrees with reachability")
        status = "no gain" if after[b] >= 0 else "safe" if won else "blocked"
        return [names[i] if i is not None else "", names[j] if j is not None else "",
                after[b], crossing, component.bit_count(), status]

    singles = [trial(i, j) for k in range(len(names)) for i, j in ((None, k), (k, None))]
    transfers = [trial(i, j) for i, j in permutations(range(len(names)), 2)]
    blocked = [(names.index(i), names.index(j)) for i, j, *_, status in transfers
               if status == "blocked"]
    need(all(any(v[i] != v[j] for v in diff) for i, j in blocked), "unchanged neighborhood")
    changed = sum(any(diff[k][i] != diff[k][j] for k in cut) for i, j in blocked)
    summary = {
        "total_by_size": [hist[k].total() for k in range(CAP + 1)],
        "three_cheapest_levels_at_seven": sorted(hist[7].items())[:3],
        "nearby": len(states), "edges": sum(x.bit_count() for x in edges)//2,
        "start_component": original.bit_count(), "approaches_and_cut_remainder": sizes,
        "cut_prices": Counter(prices[k] for k in cut),
        "spread_six_at_one": sum(p == 1 and spread(i) == 6 for i, p in enumerate(prices)),
        "blocked_with_a_changed_crossing": changed,
        "single_edits": Counter(r[-1] for r in singles),
        "transfers": Counter(r[-1] for r in transfers),
    }
    return {"summary": summary, "columns": ["from", "to", "goal_minus_start",
            "least_crossing_minus_start", "reachable_count", "outcome"],
            "crossings": sorted([prices[k], " ".join(sorted(boxes[k]))] for k in cut),
            "single_edits": singles, "transfers": transfers}


def encode(doc):
    return json.dumps(doc, sort_keys=True, indent=2) + "\n"


if __name__ == "__main__":
    result = study()
    if sys.argv[1:] == ["--print"]:
        print(encode(result), end="")
    else:
        need(len(sys.argv) == 1, "use --print or no arguments")
        need(encode(result) == (HERE/"transfer.json").read_text(), "archived result differs")
        print(encode(result["summary"]), end="")
