"""Generate one integer infeasibility witness per remaining obstruction.

The verifier in upper.py uses neither these algorithms nor SMT.
"""
import json
import lzma
import math
from pathlib import Path
import sys
from tools.record import require, save


def bits(mask):
    while mask:
        bit = mask & -mask
        yield bit
        mask -= bit


def candidates(n, states):
    # Extend full schedules, then compute the minimal hitting sets by
    # distributing the product of their clauses and removing supersets.
    prefixes = [(0, 0)]
    for level in range(1, n-1):
        prefixes = [(s, p | (1 << i)) for prev, p in prefixes
                    for i, s in enumerate(states)
                    if (s >> n).bit_count() == level and (s & prev) == prev]
    require(prefixes, "no schedules")
    cuts = {0}
    for _, path in prefixes:
        keep = {x for x in cuts if x & path}
        additions = {x | b for x in cuts-keep for b in bits(path)}
        # Two new candidates can only be comparable if their added bits
        # agree. Their parents would have been comparable as well.
        cuts = keep | {y for y in additions if not any((k & y) == k for k in keep)}
    return sorted(cuts, key=lambda x: (x.bit_count(), x))


def witness(edges, states, cut):
    """Find nonnegative multipliers on the bad states in a proposed cut.

    Maximize sum x subject to sum_s (1 + charge_s[i] - covered_s[j]) x_s
    <= 1 for every row i and column j. Stop once the sum reaches 1.
    Use Bland pivoting and fraction-free integer tableau updates.
    """
    n = len(edges)
    variables = [b.bit_length()-1 for b in bits(cut)]
    ids = [states[k] for k in variables]
    m, h = n*n, len(ids)
    col = list(range(h))
    row = list(range(h, h+m))

    def entry(s, i, j):
        a, b = edges[i]
        charge = (s >> (n+i) & 1) * (3 - (s >> a & 1) - (s >> b & 1))
        return 1 + charge - (s >> j & 1)

    t = [[entry(s, i, j) for s in ids]+[1] for i in range(n) for j in range(n)]
    t.append([-1]*h+[0])
    den = 1
    for _ in range(2000):
        if t[-1][-1] >= den:
            weights = sorted((variables[b], t[i][-1]) for i, b in enumerate(row)
                             if b < h and t[i][-1] > 0)
            divisor = math.gcd(*(w for _, w in weights))
            return [[k, w//divisor] for k, w in weights]
        l = min((j for j in range(h) if t[-1][j] < 0), key=col.__getitem__)
        r = None
        for i, v in enumerate(t[:-1]):
            if v[l] <= 0:
                continue
            if r is None or (v[-1]*t[r][l], row[i]) < (t[r][-1]*v[l], row[r]):
                r = i
        require(r is not None, "unbounded")
        pivot = t[r][l]
        for i, v in enumerate(t):
            if i != r:
                t[i] = [(x*pivot - v[l]*y)//den for x, y in zip(v, t[r])]
                t[i][l] = -v[l]
        t[r][l] = den
        den = pivot
        row[r], col[l] = col[l], row[r]
    raise ValueError("pivot limit")


def construct(edges, core):
    n = len(edges)
    terms = {}
    for cut in candidates(n, core):
        if any((c & cut) == c for c in terms):
            continue
        weights = witness(edges, core, cut)
        support = sum(1 << k for k, _ in weights)
        terms[support] = weights
    return [edges, core, list(terms.values())]


def run(hints, root, sample=False):
    root.mkdir(exist_ok=True, parents=True)
    files = sorted(hints.glob("[3-6]-???.json"))
    require(sample or len(files) == 899, "incomplete hints")
    lines = []
    for i, src in enumerate(files):
        out = root / src.name
        if not out.exists():
            save(out, construct(**json.loads(src.read_bytes())))
        result = json.loads(out.read_bytes())
        lines.append(json.dumps(result, separators=(",", ":")))
        if sample or i % 50 == 0:
            print(src.name, len(result[1]), len(result[2]), flush=True)
    temp = root / "stage.tmp"
    temp.write_bytes(lzma.compress(("\n".join(lines)+"\n").encode(), preset=4))
    temp.replace(root / "layer.jsonl.xz")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), "--sample" in sys.argv)
