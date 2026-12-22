"""Post-hoc sensitivity of the two Figure 1 jobs to the programmable reading rate.

Run python3 -B -m journal.layout from the repository root. No new simulations.
Durations are integer nanoseconds except where explicitly expressed in ticks.
"""
from collections import Counter
from decimal import Decimal
from zipfile import ZipFile

from .crosscheck import NS, check, measurements, read

TICK, COUNT = 40, 100_000
STEP = TICK * COUNT
METHODS = ("direct", "pack4", "pack24")
EXPECTED = {2: "0022", 3: "PPPP"}


def isolated():
    """Retime markers 3 through 8 from both restores of each old service trace."""
    saved = read("flagship/matched/results.json")
    check(saved["order"] == ["wired", "serial"], "port order")
    ticks = saved["ticks"]
    check(set(ticks) == {f"{c}-{g}" for c in ("optical", "semeion", "zero")
                         for g in range(1, 4)}, "batch coverage")
    with ZipFile("flagship/matched/traces.zip") as traces:
        for batch, row in ticks.items():
            for method in METHODS:
                for port, elapsed in zip(saved["order"], row[method], strict=True):
                    name = f"{batch}-{method}-{port}.out"
                    lines = traces.read(name).decode().splitlines()
                    marks = [(int(x.split()[1]), int(x.split()[3])) for x in lines
                             if x.startswith(("E 3 ", "E 8 "))]
                    check([j for j, _ in marks] == [3, 8, 3, 8] and
                          all(marks[i+1][1]-marks[i][1] == elapsed for i in (0, 2)),
                          name, "duration")
            for j, best in enumerate(("direct", "pack24")):
                check(row["best"][j] == row[best][j] <
                      min(row[m][j] for m in METHODS if m != best), batch, best)
    differences = {}
    for method in (*METHODS, "best"):
        pairs = [row[method] for row in ticks.values()]
        delta = [p-w for w, p in pairs]
        print(method, "Optical 2 wired/P", *ticks["optical-2"][method],
              "P minus wired range", min(delta), max(delta))
        if method == "best":
            check((min(delta), max(delta)) == (1153, 1220), method)
        else:
            differences[method], = set(delta)
    check(differences == dict(direct=1604, pack4=2884, pack24=-1596), "layout deltas")
    return differences


def jobs():
    """Rebuild base costs, including repeated transfers but only one build per file."""
    device = read("journal/device/results.json")
    prices = read("journal/prices/results.json")
    paper = read("journal/comparison.json")
    check([b["pass"] for b in prices["passes"]] == list(range(1, 6)), "blocks")
    fw = round(device["firmware_s"] * NS)
    check(fw == paper["firmware_ns"], "firmware")
    for name in ("pen_optical", "pen_semeion"):
        row = device["cases"][name]
        plans = measurements(row)
        ids = {"P": "serial", **{str(i): f"wired-{m:02x}" for i, m in enumerate(row["history"])}}
        report = paper["cases"][name]
        check(plans == report["plans"], name, "launches")
        for block, ref in zip(prices["passes"], report["scenarios"]["cold"], strict=True):
            check(set(ref["costs"]) == set(plans), "path coverage")
            base = {}
            for p, plan in plans.items():
                build = sum(round(block["seconds"][ids[h]] * NS) for h in set(p))
                volume = sum(block["boards"][ids[h]]["bytes"] for h in plan["loads"])
                base[p] = fw + build + 100*volume + TICK*sum(plan["ticks"].values())
                entry = ref["costs"][p]
                check(base[p] == round(entry["total_s"]*NS) and
                      [TICK*r for r in plan["extra"]] == [round(t*1000) for t in entry["extra_us"]],
                      name, block["pass"], p, "bill")
            for g in EXPECTED:
                current, = {v["extra"][g-1] for p, v in plans.items() if p[g] == str(g)}
                actual, = {v["extra"][g-1] for p, v in plans.items() if p[g] == "P"}
                # For P in the active gap, use the current wired rate plus d ticks.
                # Other gaps have no extras. All basic rounds keep their original bills.
                lines = {p: (base[p] + STEP*(current if p[g] == "P" else v["extra"][g-1]),
                             STEP if p[g] == "P" else 0) for p, v in plans.items()}
                yield (name, block["pass"], g), (lines, actual-current)


def rank(lines, d):
    first, second, *_ = sorted((a+b*d, p) for p, (a, b) in lines.items())
    check(first[0] < second[0], "tie", d, first, second)
    return first[1], second[0]-first[0]


def main():
    differences = isolated()
    tables = dict(jobs())
    check(len(tables) == 20, "job coverage")
    bounds = {2: [], 3: []}
    for key, (lines, actual) in tables.items():
        g = key[2]
        check(rank(lines, actual)[0] == EXPECTED[g], key, "primary winner")
        # All plans using P in this gap have the same derivative. The others are flat.
        fixed = sorted((a, p) for p, (a, b) in lines.items() if b == 0)
        moving = sorted((a, p) for p, (a, b) in lines.items() if b == STEP)
        for group, winner in ((fixed, "0022" if g == 2 else "0003"), (moving, "PPPP")):
            check(group[0][1] == winner and group[0][0] < group[1][0], key, "group winner")
        bounds[g].append((Decimal(fixed[0][0]-moving[0][0])/STEP, key))
    low, high = max(bounds[2]), min(bounds[3])
    print("Strict lower and upper bounds", low, high)
    check(low == (Decimal("1001.8618325"), ("pen_optical", 5, 2)) and
          high == (Decimal("2315.992181"), ("pen_optical", 2, 3)), "limits")

    # Independently compare all 34 totals throughout the proposed integer interval
    # and just outside it. Strict ties would invalidate a claim of unique winners.
    for d in range(1001, 2317):
        results = [rank(lines, d)[0] == EXPECTED[k[2]] for k, (lines, _) in tables.items()]
        check(all(results) == (1002 <= d <= 2315), "interval", d)
    for method, d in differences.items():
        counts = {g: Counter(rank(t[0], d)[0] for k, t in tables.items() if k[2] == g)
                  for g in EXPECTED}
        print(method, "d =", d, "winners by gap", counts)
        check(counts == {"direct": {2: {"0022": 10}, 3: {"PPPP": 10}},
                         "pack4": {2: {"0022": 10}, 3: {"PPPP": 7, "0003": 3}},
                         "pack24": {2: {"PPPP": 10}, 3: {"PPPP": 10}}}[method], method)

    lines, actual = tables["pen_optical", 5, 2]
    check(actual == 1181, "original rate difference")
    for saving, want, margin in ((0, "0022", 716552670), (179, "0022", 552670),
                                 (180, "PPPP", 3447330)):
        result = rank(lines, actual-saving)
        check(result == (want, margin), "changed margin", saving)
        print("Optical 5 gap 2, P saves", saving, "ticks, d =", actual-saving,
              "winner", want, "lead in ns", margin)


if __name__ == "__main__":
    main()
