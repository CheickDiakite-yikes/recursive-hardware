"""Independent check of the cold 25 MHz, 10 MB/s comparison.

Run from the repository root. No simulator or price-analysis imports.
At these rates one tick costs 40 ns and one transferred byte costs 100 ns.
Use decimal source prices and integer nanoseconds for all comparisons.
"""
from argparse import ArgumentParser
from decimal import Decimal
from itertools import combinations, product
import json
from pathlib import Path

NS = 10**9
LOAD = 8193
PHASES = {"proof", "mutant", "traffic-build", "traffic", "synth", "pnr7", "pack7"}
NO_EARLY = {"0000", "000P", "00PP", "0PPP", "PPPP"}
DEMAND = {"uniform": (1, 1, 1), "first": (1, 0, 0),
          "second": (0, 1, 0), "third": (0, 0, 1)}


def read(path):
    return json.loads(Path(path).read_bytes(), parse_float=Decimal)


def check(ok, *context):
    if not ok:
        raise ValueError(context)


def partitions():
    """Cut a four-round strip into launches, then assign each launch a board."""
    for flags in range(8):
        cuts = [0] + [i+1 for i in range(3) if flags & (1 << i)] + [4]
        for types in product("PW", repeat=len(cuts)-1):
            if "PP" in "".join(types):
                continue
            path, launches = "", []
            for device, start, stop in zip(types, cuts[:-1], cuts[1:], strict=True):
                span = stop-start
                h = "P" if device == "P" else str(start)
                key = f"s-{start}-{span}" if h == "P" else f"w-{start}-{start}-{span}"
                launches.append((h, key))
                path += h * span
            yield path, launches


def measurements(row):
    """Recover per-gap rates from successive emission times in *each* launch.

    Check against both whole-launch differences and the single-round records.
    The loader is already inside the launch, including when P is reloaded.
    """
    runs = row["runs"]
    keys = {k for _, pieces in partitions() for _, k in pieces}
    keys |= {f"w-{g}-{h}-1" for g in range(1, 4) for h in range(g)}
    check(not row["mismatches"] and set(runs) == keys | {"serial"} and
          runs["serial"] == runs["s-0-4"], "interval coverage")
    rates = {}
    for key in sorted(keys):
        kind, g, *middle, span = key.split("-")
        h = "P" if kind == "s" else middle[0]
        steps = range(int(g), int(g)+int(span))
        samples = runs[key]
        check(len(samples) == 3, key, "repeats")
        for n, run in enumerate(samples, 1):
            rounds = run["rounds"]
            check([r["g"] for r in rounds] == list(steps) and
                  all(len(r["service"]) == len(r["starts"]) == (n if r["g"] else 1)
                      for r in rounds), key, "rounds")
            check(LOAD + run["boot"] < rounds[0]["begin"] and
                  run["ticks"] > rounds[-1]["emit"] + rounds[-1]["install"], key, "launch")
        for short, long in zip(samples, samples[1:]):
            delta = 0
            for a, b in zip(short["rounds"], long["rounds"], strict=True):
                j = a["g"]
                step = b["emit"] - a["emit"] - delta
                check(b["begin"] - a["begin"] == delta and
                      a["install"] == b["install"], key, "setup changed", j)
                if j:
                    slot = f"s-{j}-1" if h == "P" else f"w-{j}-{h}-1"
                    check(step > 0 and rates.setdefault(slot, step) == step and
                          all(y-x == step for x, y in zip(b["starts"], b["starts"][1:])),
                          key, "nonconstant rate", j)
                else:
                    check(step == 0, key, "first round repeated")
                delta += step
            check(delta == long["ticks"] - short["ticks"], key, "launch difference")
    check(rates == row["slopes"], "reported rates")
    plans = {}
    for path, launches in partitions():
        ticks, extra = {}, []
        for h, key in launches:
            base = runs[key][0]
            ticks[h] = ticks.get(h, 0) + base["ticks"]
            for r in base["rounds"]:
                j = r["g"]
                if j:
                    extra.append(rates[f"s-{j}-1" if h == "P" else f"w-{j}-{h}-1"])
        plans[path] = dict(intervals=[k for h, k in launches], ticks=ticks, extra=extra,
                           loads="".join(h for h, k in launches), path=path)
    check(len(plans) == 34 and {p for p in plans if set(p) <= {"0", "P"}} == NO_EARLY,
          "path census")
    return plans


def winners(lines, n):
    totals = {p: a + b*n for p, (a, b) in lines.items()}
    cheapest = min(totals.values())
    return sorted(p for p, v in totals.items() if v == cheapest)


def sweep(lines):
    """Probe either side of every real crossing and retain all integer ties.

    Between probes the order cannot change. At an exact integer crossing
    its successor is also a probe, isolating ties that last just one point.
    """
    probes = {0}
    for (a, b), (c, d) in combinations(lines.values(), 2):
        if b != d:
            q = (c-a) // (b-d)
            if q >= 0:
                probes.update((q, q+1))
    spans = {}
    points = sorted(probes)
    for index, lo in enumerate(points):
        hi = points[index+1]-1 if index+1 < len(points) else None
        best = winners(lines, lo)
        if hi is None:
            tail = min((b, a) for a, b in lines.values())
            check(best == sorted(p for p, (a, b) in lines.items() if (b, a) == tail), "tail")
        for p in best:
            if p in spans:
                check(spans[p]["last"] == lo-1, "disconnected minimum", p)
                spans[p]["last"] = hi
            else:
                spans[p] = dict(path=p, first=lo, last=hi)
    return sorted(spans.values(), key=lambda r: (r["first"], r["path"]))


def thresholds(lines, result, label):
    spans = sweep(lines)
    check(spans == result["curves"][label], label, "boundary", spans)
    # Directly compare all early paths against the five wait-only paths.
    # Their pairwise ordering changes only at the two integer neighbors.
    candidates = {0}
    waiting = {k: lines[k] for k in NO_EARLY}
    for path, (a, b) in lines.items():
        if path not in waiting:
            for c, d in waiting.values():
                if b != d:
                    q = (c-a) // (b-d)
                    candidates.update(x for x in (q, q+1) if x >= 0)
    first = next((n for n in sorted(candidates)
                  if min(a+n*b for p, (a, b) in lines.items() if p not in waiting)
                  <= min(c+n*d for c, d in waiting.values())), None)
    check(first == result["first_early"][label], label, "threshold", first)
    if first is not None:
        check(not first or set(winners(lines, first-1)) <= NO_EARLY, label, "predecessor")
        check(set(winners(lines, first)) - NO_EARLY, label, "crossover")
    # Check all claimed start and end ties, even among wait-only paths.
    for n in {s[k] for s in spans for k in ("first", "last") if s[k] is not None}:
        active = sorted(s["path"] for s in spans if s["first"] <= n and
                        (s["last"] is None or s["last"] >= n))
        check(active == winners(lines, n), label, "tie", n)
    return first


def ledger(row, plans, block, fw, terminal, verdict):
    ids = {"P": "serial", **{str(h): f"wired-{m:02x}" for h, m in enumerate(row["history"])}}
    prices = {}
    for name, board in block["boards"].items():
        parts = board["stages_s"]
        check(set(parts) == PHASES and min(parts.values()) > 0, name, "phases")
        amount = round(board["generate_ns"] + sum(parts.values())*NS)
        check(amount == round(block["seconds"][name]*NS), name, "build price")
        prices[name] = amount
    check(set(verdict["costs"]) == set(plans), "cold path coverage")
    costs = {}
    for p, plan in plans.items():
        paid = set()
        build = volume = 0
        for h in plan["loads"]:
            key = ids[h]
            if key not in paid:
                build += prices[key]
                paid.add(key)
            volume += block["boards"][key]["bytes"]
        work = 40*sum(plan["ticks"].values())
        total = fw + build + 100*volume + work
        initial = ids[p[0]]
        startup = fw + prices[initial] + 100*block["boards"][initial]["bytes"] + 40*LOAD
        rates = [40*x for x in plan["extra"]]
        costs[p] = total, rates
        bill = verdict["costs"][p]
        check(bill["transfer_bytes"] == volume and
              [round(x*1000) for x in bill["extra_us"]] == rates, p, "transfer or slope")
        for field, value in dict(builds_s=build, transfer_s=100*volume, execution_s=work,
                                 startup_s=startup, after_start_s=total-startup,
                                 total_s=total, with_final_s=total+terminal).items():
            check(round(bill[field]*NS) == value, p, field, value)
    check(round(verdict["final_s"]*NS) == terminal, "common final image")
    base = {p: (v[0], 0) for p, v in costs.items()}
    best = winners(base, 0)
    early = winners({p: v for p, v in base.items() if p not in NO_EARLY}, 0)
    check(best == verdict["winner"] and early == verdict["best_early"] and
          round(verdict["premium_s"]*NS) == base[early[0]][0]-base[best[0]][0], "baseline")
    answers = {}
    for label, pattern in DEMAND.items():
        lines = {p: (a, sum(x*y for x, y in zip(d, pattern, strict=True)))
                 for p, (a, d) in costs.items()}
        answers[label] = thresholds(lines, verdict, label)
    return answers


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--launches", help="check launch records alone, including a partial file")
    args = parser.parse_args()
    # One-integer tie, coincident lines, and a crossover beyond the tie.
    check(sweep({"0000": (0, 4), "PPPP": (0, 4), "0123": (3, 1), "0111": (2, 2)}) ==
          [dict(path=p, first=a, last=b) for p, a, b in
           [("0000", 0, 1), ("PPPP", 0, 1), ("0111", 1, 1), ("0123", 1, None)]],
          "sweep control")
    data = read(args.launches or "journal/device/results.json")
    jobs = {name: measurements(row) for name, row in data["cases"].items()}
    check(jobs, "no cases")
    if args.launches:
        print("Launch checks only, 34 paths per case", sorted(jobs))
        return
    prices, archived = read("journal/prices/results.json"), read("edgepulse/results.json")
    report = read("journal/comparison.json")
    fw = round(data["firmware_s"] * NS)
    check(fw == report["firmware_ns"] > 0 and prices["seed"] == 7 and
          [b["pass"] for b in prices["passes"]] == list(range(1, 6)), "cold inputs")
    for name in ("pen_optical", "pen_semeion"):
        row = data["cases"][name]
        case = report["cases"][name]
        check(case["plans"] == jobs[name] and case["history"] == row["history"] ==
              archived["data"][name[4:]]["history"], name, "paths or history")
        key = f'wired-{row["history"][-1]:02x}'
        board = archived["boards"][key]
        seed7, = (r for r in board["routes"] if r["seed"] == 7)
        fee = round(sum(board["parts_s"][s] for s in PHASES | {"generation"})*NS)
        check(fee == round(prices["terminal_s"][key]*NS), key, "final build")
        terminal = fee + 100*seed7["bytes"] + 40*LOAD
        for block, verdict in zip(prices["passes"], case["scenarios"]["cold"], strict=True):
            answers = ledger(row, jobs[name], block, fw, terminal, verdict)
            print(name, block["pass"], answers)
    print("Verified 340 primary cold bills and 40 integer envelopes, including ties.")


if __name__ == "__main__":
    main()
