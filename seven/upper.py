"""Check all charge patterns for three through six replacements. Only integers required.

Each line is [edges, states, conflicts]. A state encodes removed rows R in
the high n bits and installed columns S in the low n. Conflict terms index
these states from zero. No SMT solver, search routines or project imports.
"""
from collections import Counter
from itertools import permutations, product
import json
import lzma
from pathlib import Path


def need(ok, message):
    if not ok:
        raise ValueError(message)


def check_case(edges, states, conflicts, cap=2):
    n = len(edges)
    need(3 <= n <= 6, "unexpected order")
    need(all(type(i) is int and 0 <= i < n for e in edges for i in e), "column")
    counts = Counter((a, b) for a, b in edges)
    need(all(a == b or (a < b and count <= cap) for (a, b), count in counts.items()),
         "illegal pair")
    layers = [[] for _ in range(n-2)]
    rows, cols = [], []
    for k, state in enumerate(states):
        need(type(state) is int and 0 < state < 1 << (2*n), "mask")
        r, s = divmod(state, 1 << n)
        t = r.bit_count()
        need(1 <= t <= n-2 and s.bit_count() == t+1, "capacity")
        layers[t-1].append(k)
        rows.append([1 + sum(not (s & (1 << j)) for j in e) if r & (1 << i) else 0
                     for i, e in enumerate(edges)])
        cols.append([int(bool(s & (1 << j))) for j in range(n)])
    need(len(states) == len(set(states)), "duplicate state")

    # If all states of one conflict were unsafe, a positive combination
    # of their losses would be positive. Its coefficient bound forbids this.
    impossible = []
    for terms in conflicts:
        need(terms and all(type(k) is int and 0 <= k < len(states) and
                           type(w) is int and w > 0 for k, w in terms), "bad term")
        mask = 0
        for k, _ in terms:
            mask |= 1 << k
        def total(matrix, i):
            return sum(w * matrix[k][i] for k, w in terms)
        need(max(total(rows, i) for i in range(n)) <= min(total(cols, j) for j in range(n)),
             "invalid multiplier inequality")
        impossible.append(mask)

    # List only paths described by the supplied states. A path contains
    # one state in each layer, with both masks growing by one bit per step.
    paths = []
    for path in product(*layers):
        if all((states[i] | states[j]) == states[j] for i, j in zip(path, path[1:])):
            paths.append(sum(1 << i for i in path))
    need(paths, "no schedule")
    def exclude(bad, good):
        # If all but one member of a conflict are bad, the other must be
        # safe. A complete conflict refutes this branch immediately.
        for c in impossible:
            rest = c & ~bad
            if not rest:
                return True
            if rest.bit_count() == 1:
                good |= rest
        pending = [p & ~good for p in paths if not (p & bad)]
        if not pending:
            return False
        # Every failing schedule has a first bad state in any fixed order.
        # Branch on this choice for a schedule with no failure assigned yet.
        options = min(pending, key=int.bit_count)
        while options:
            b = options & -options
            if not exclude(bad | b, good):
                return False
            good |= b
            options ^= b
        return True  # includes a path consisting entirely of safe states

    need(exclude(0, 0), "uncovered obstruction")
    return len(paths), len(conflicts)


def expected(n, cap=2):
    # Count independently by assigning multiplicities to each unordered
    # edge in turn, unrestricted for loops and at most cap for other edges.
    count = [1] + [0]*n
    for a in range(n):
        for b in range(a, n):
            limit = n if a == b else cap
            count = [sum(count[max(0, i-limit):i+1]) for i in range(n+1)]
    return count[n]


def verify(lines, *, extended=False):
    seen = {n: set() for n in range(3, 7)}
    stats = {n: Counter() for n in seen}
    caps = {n: (4 if extended and n <= 5 else 2) for n in seen}
    for line in lines:
        edges, states, conflicts = json.loads(line)
        paths, count = check_case(edges, states, conflicts, caps[len(edges)])
        n = len(edges)
        # Encode each edge by one byte, with its smaller endpoint first.
        # Sorting forgets the names of rows. Renaming all columns expands
        # the representative to labeled graphs without trusting its orbit size.
        orbit = set()
        for p in permutations(range(n)):
            codes = [n*min(p[i], p[j]) + max(p[i], p[j]) for i, j in edges]
            orbit.add(bytes(sorted(codes)))
        need(seen[n].isdisjoint(orbit), "repeated graph")
        seen[n].update(orbit)
        stats[n].update(classes=1, labeled=len(orbit), schedules=paths, inequalities=count)
    for n in seen:
        need(len(seen[n]) == expected(n, caps[n]), "missing graph")
    return {n: dict(row) for n, row in stats.items()}


if __name__ == "__main__":
    with lzma.open(Path(__file__).with_name("layer.jsonl.xz"), "rt") as file:
        print(verify(file))
