"""Construct exact integer arrival intervals in the cold linear projection.

This exploratory strengthening follows inspection of the price blocks.
All counts are EXTRA batches. Prices and margins are integer nanoseconds.
The result concerns the 34 priced paths and resident batches. Large and
uneven jobs are projections. This code makes no assumption about how often
any job would arrive. Run journal.crosscheck first to verify the ledger.
"""

from argparse import ArgumentParser
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
import json
from math import ceil, floor
from pathlib import Path

BASE = Path("journal")
SOURCE = BASE / "comparison.json"
BOUNDS = BASE / "bounds.json"
OUTPUT = BASE / "intervals.json"
P = "PPPP"
WAIT = {"0000", "000P", "00PP", "0PPP", P}


def need(ok, *message):
    if not ok:
        raise ValueError(message)


def tables(source):
    def ns(value):
        need(abs(value-round(value)) < Decimal("0.0001"), "price precision")
        return round(value)

    for name in ("pen_optical", "pen_semeion"):
        blocks = source["cases"][name]["scenarios"]["cold"]
        need(len(blocks) == 5, name)
        for i, block in enumerate(blocks, 1):
            data = {p: (ns(b["total_s"]*10**9), [ns(s*1000) for s in b["extra_us"]])
                    for p, b in block["costs"].items()}
            need(len(data) == 34 and {p for p in data if set(p) <= set("0P")} == WAIT,
                 name, i, "schedule census")
            yield (name, i), data


def diff(a, b):
    return [x-y for x, y in zip(a, b, strict=True)]


def dot(a, b):
    return sum(x*y for x, y in zip(a, b, strict=True))


def margin(data, path, q):
    """A positive margin means path beats every one of its 33 competitors."""
    need(len(q) == 3 and all(type(x) is int and x >= 0 for x in q), "workload")
    costs = {p: a+dot(b, q) for p, (a, b) in data.items()}
    target = costs.pop(path)
    return min(costs.values()) - target


def ray(group, path, axis, start):
    """One winning path stays strictly cheapest as the chosen gap grows."""
    q = [start*int(j == axis) for j in range(3)]
    for data in group:
        need(data[path][1][axis] == min(b[axis] for a, b in data.values()), "slope")
    gap = min(margin(data, path, q) for data in group)
    need(gap > 0, path, "ray", q, gap)
    return dict(path=path, gap=axis+1, first=start, first_margin_ns=gap)


def staircase(group, points):
    """Each step changes exactly one count, upwards. Thus every integer total
    in the range occurs. Each pairwise price difference is affine on a step,
    so checking its two endpoints suffices even when the nearest rival changes.
    """
    for u, v in zip(points, points[1:]):
        d = diff(v, u)
        need(min(d) >= 0 and sum(k > 0 for k in d) == 1, "not an axis step", u, v)
    margins = [min(margin(data, P, q) for data in group) for q in points]
    need(min(margins) > 0, "waiting witness", points, margins)
    return dict(path=P, points=points, margins_ns=margins)


def lower(data):
    # To overcome its initial deficit against a waiting path, an early path
    # needs at least deficit / (largest possible saving per batch).
    limits = {}
    for p in set(data)-WAIT:
        a, b = data[p]
        cuts = [0]
        for rival in WAIT:
            c, d = data[rival]
            gain = max(diff(d, b))
            need(gain > 0, p, rival, "unexpected slope")
            cuts.append(ceil(Fraction(a-c, gain)))
        limits[p] = max(cuts)
    lo, path = min((n, p) for p, n in limits.items())
    axis, = [j for j in range(3) if margin(data, path, [lo*int(j == k) for k in range(3)]) > 0]
    return ray([data], path, axis, lo)


def other_wait_limit(data):
    """An upper bound on any waiting winner other than P."""
    c, d = data[P]
    cap = 0
    for p in WAIT-{P}:
        a, b = data[p]
        loss = min(diff(b, d))
        need(loss >= 0 and (loss > 0 or a > c), p, "cannot exclude alternative")
        if a <= c:
            cap = max(cap, (c-a)//loss)
    return cap


def constraint(data, p):
    """P optimal implies dot(weights_ns,q) <= cap_ns."""
    a, b = data[P]
    c, d = data[p]
    return dict(rival=p, weights_ns=diff(b, d), cap_ns=c-a)


def individual(data):
    """Use three nested necessary inequalities for P and match with a witness."""
    early = lower(data)
    lo = early["first"]
    gains = constraint(data, "0123")["weights_ns"]
    i, j, k = sorted(range(3), key=gains.__getitem__)
    need(min(gains) > 0 and k == 2, "rate order")
    rows = [constraint(data, p) for p in ("P1PP" if i == 0 else "PP2P", "P12P", "0123")]
    # These weights turn the three prefix inequalities into q1+q2+q3 <= U.
    a, b, c = [Fraction(1, gains[g]) for g in (i, j, k)]
    dual = [a-b, b-c, c]
    need(min(dual) >= 0 and all(dot(dual, axis) == 1 for axis in
         zip(*(r["weights_ns"] for r in rows), strict=True)), "prefix bound")
    hi = floor(dot(dual, [r["cap_ns"] for r in rows]))
    q = [0, 0, 0]
    for g, r in zip((i, j, k), rows, strict=True):
        q[g] = (r["cap_ns"] - dot(q, r["weights_ns"])) // gains[g]
    cap = other_wait_limit(data)
    need(sum(q) == hi and cap < hi, "inexact individual upper bound")
    x, y, z = q
    wait = staircase([data], [[0, 0, lo], [0, 0, z], [x, 0, z], q])
    return dict(first=lo, last=hi, early=early, waiting=wait, other_wait_limit=cap,
                inequalities=rows, multipliers=[str(v) for v in dual])


def common(tables_by_id, reports):
    """One pair of arrivals for each total, shared across both readers and all blocks."""
    group = list(tables_by_id.values())
    lo = max(r["first"] for r in reports.values())
    block_end = min(r["last"] for r in reports.values())
    early = ray(group, "0022", 1, lo)

    # Beyond the other waiting paths' limits, P must win in every block.
    # First bound each of q1 and q2 using a single-gap rival in any block.
    limits, proof = [], []
    for g, p in enumerate(("P1PP", "PP2P")):
        options = []
        for key, data in tables_by_id.items():
            r = constraint(data, p)
            w = r["weights_ns"]
            need(w[g] > 0 and sum(map(abs, w)) == w[g], "axis constraint")
            options.append((r["cap_ns"]//w[g], key))
        bound, key = min(options)
        limits.append(bound)
        proof.append(dict(case=key[0], block=key[1], **constraint(tables_by_id[key], p)))
    u, v = limits
    # Given a*q1+b*q2+c*q3 <= C and a,b <= c, the total is at most
    # floor((C+(c-a)*u+(c-b)*v)/c). Choose the tightest valid bound.
    candidates = []
    for key, data in tables_by_id.items():
        r = constraint(data, "0123")
        a, b, c = r["weights_ns"]
        need(0 < a <= c and 0 < b <= c, "sum constraint")
        candidates.append(((r["cap_ns"]+(c-a)*u+(c-b)*v)//c, key))
    hi, key = min(candidates)
    proof.append(dict(case=key[0], block=key[1], **constraint(tables_by_id[key], "0123")))
    need(max(r["other_wait_limit"] for r in reports.values()) < hi <= block_end,
         "scope of waiting upper bound")
    points = [[0, 0, lo], [0, 0, 100000], [u, 0, 100000], [u, v, 100000], [u, v, hi-u-v]]
    wait = staircase(group, points)

    # Simpler alternative if all arrivals must occur in a single gap.
    last_third = min((r["cap_ns"]-1)//r["weights_ns"][2]
                     for r in (constraint(data, "0003") for data in group))
    simple = staircase(group, [[0, 0, lo], [0, 0, last_third]])
    need(any(margin(data, "0003", [0, 0, last_third+1]) > 0 and
             data["0003"][1][2] == min(b[2] for a, b in data.values()) for data in group),
         "third-gap upper witness")
    return dict(first=lo, last=hi, count=hi-lo+1, early=early, waiting=wait,
                inequalities=proof, axis_caps=limits, block_dependent_last=block_end,
                gap_three_only=simple, gap_three_only_last=last_third,
                at_100000={p: dict(q=q, min_margin_ns=min(margin(d, p, q) for d in group))
                           for p, q in (("0022", [0, 100000, 0]), (P, [0, 0, 100000]))})


def collect():
    raw, prior = SOURCE.read_bytes(), BOUNDS.read_bytes()
    data = dict(tables(json.loads(raw, parse_float=Decimal)))
    reports = {key: individual(t) for key, t in data.items()}
    common_result = common(data, reports)
    old = json.loads(prior)
    need(old["source"] == sha256(raw).hexdigest(), "different price ledger")
    cases = {name: [] for name in old["cases"]}
    for (name, i), r in reports.items():
        prev = old["cases"][name][i-1]
        need(prev["least"] == r["first"] and prev["last_known"] == prev["upper"] == r["last"],
             name, i, "disagreement with volume proof")
        cases[name].append(dict(block=i, **r))
    return dict(comparison_sha256=sha256(raw).hexdigest(), bounds_sha256=sha256(prior).hexdigest(),
                units="extra 32-image batches, inclusive integer endpoints, cold projected costs",
                cases=cases, common=common_result)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="generate the certificate")
    args = parser.parse_args()
    result = collect()
    if args.write:
        OUTPUT.write_text(json.dumps(result, indent=2, sort_keys=True)+"\n")
    need(json.loads(OUTPUT.read_bytes()) == result, "interval certificate drift")
    print(json.dumps(result["common"], indent=2))
