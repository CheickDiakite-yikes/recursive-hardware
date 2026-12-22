"""Offline evidence for seven search studies. Times are simulated guest cycles.

Recalculate the Ring endpoint from archived run records. Other studies use
their checked tables. This does not rerun RTL or prove the underlying circuits.
"""
import csv
import json
import random
from hashlib import sha256
from itertools import accumulate
from math import ceil
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def _check(ok, source):
    if not ok:
        raise ValueError(f"Inconsistent search evidence in {source}")


def _rows(path):
    with (ROOT / path).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _data(path):
    return json.loads((ROOT / path).read_bytes())


def _main():
    paths = ["analysis/pairs.csv", "analysis/fixed.csv"]
    pairs = {x["case"]: x for x in _rows(paths[0]) if x["study"] == "adaptive"}
    fixed = _rows(paths[1])
    _check(len(pairs) == len(fixed) == 10 and all(
        (x["staged"], x["fixed6"]) == (pairs[x["case"]]["on"], pairs[x["case"]]["fixed"])
        for x in fixed), paths)
    total = [sum(int(x[k]) for x in fixed) for k in ("staged", "fixed6")]
    example = {k: int(pairs["p693_g1"][k]) for k in ("on", "off", "fixed", "deadline")}
    _check(total == [601247, 582603] and list(example.values()) == [117664, 183297, 112613, 180000]
           and pairs["p693_g1"]["accepted"] == "1" and pairs["p693_g2"]["accepted"] == "0", paths)
    return dict(paths=paths, adaptive_searches=len(fixed), staged=total[0], fixed6=total[1],
                p693_g1=example, p693_g2_accepted=False)


def _fork(archive, seed, budget):
    base = f"p{seed}/g1/"

    def read(name):
        return json.loads(archive.read(base + "search/" + name + ".json"))

    a = json.loads(archive.read(base + "admission.json"))
    parent, child = a["prefix"][0], a["proposal"]
    _check(a["seed"] == seed and a["prior_ok"] and a["budget"] == budget, base)
    before, after = (sum(v["cycles"][k] for v in a["validation"]) for k in ("parent", "child"))
    _check(len(a["validation"]) == 2 and a["loss"] <= min(a["second"], 512) and child != parent, base)
    reasons = ["nonunique"] if a["loss"] == a["second"] else []
    if 100 * after > 95 * before:
        reasons.append("gain")
    ok = not reasons
    _check(reasons == a["reasons"] and ok == a["eligible"], base)

    initial, on, off, bank = map(read, ("fork/initial", "fork/fixed_on", "fork/fixed_off", "bank/full"))
    _check(initial["hw"] == [parent] and on == read("fork/sham") and off["custom"] == 0
           and on["custom"] == a["issued"] == 11 + 3 * a["groups"], base)
    timed = list(map(read, ("fork/timed_on", "fork/timed_off", "bank/capped")))
    # Only the on/off pair shares the restored processor. The bank is a different build.
    _check(all(r["checkpoint"] == initial["checkpoint"] for r in [on, off, *timed[:2]]), base)
    row = dict(seed=seed, eligible=ok)
    for side, full, run in zip(("on", "off", "bank"), (on, off, bank), timed):
        cycles = row[side] = full["cycles"]
        _check(full["complete"] and full["winner"] == child and full["loss"] == a["loss"]
               and full["candidates"] == 256 and full["semantic"] == on["semantic"], base)
        _check(run["budget"] == budget and run["complete"] == (cycles <= budget)
               and run["cycles"] == min(cycles, budget) and run["checkpoint"] == full["checkpoint"]
               and run["winner"] == (child if run["complete"] else None), base)
        if run["complete"]:
            _check(run["semantic"] == full["semantic"] and run["candidates"] == 256, base)
        hit = ok and run["complete"]
        if side == "bank":
            _check(hit == a["bank_success"] and cycles == a["bank"], base)
        else:
            charge = row["C_" + side] = cycles if hit else budget
            _check(hit == a["success_" + side] and cycles == a["cycles_" + side]
                   and charge == a["C_" + side], base)
    detail = dict(**row, parent=parent, proposal=child, reasons=reasons, validation=[before, after],
                  checkpoint=on["checkpoint"], semantic=on["semantic"], issued=on["custom"],
                  off_issued=off["custom"], timed_candidates=[x["candidates"] for x in timed])
    return row, detail


def _deployment(path, pairs, summary):
    """Buy G1 for all 96 streams. Replay full searches at 25 MHz with zero switch delay."""
    table = _rows(path)
    _check([int(x["seed"]) for x in table] == [p["seed"] for p in pairs], path)
    setup = sum(float(x["setup_s"]) for x in table)
    saving = sum((p["off"] - p["on"]) / 25000000 for p in pairs)
    _check(setup == summary["setup_total_s"] and saving == summary["seconds_per_round"]
           and ceil(setup / saving) == summary["break_even"][0] == 3859, path)
    return dict(setup_s=setup, saving_per_round_s=saving, zero_delay_rounds=ceil(setup / saving))


def _ring():
    paths = ["ring/evidence/study.zip", "ring/protocol/confirm.json", "ring/tables/summary.json",
             "ring/tables/routes.csv", "ring/protocol/confirmatory.md", "ring/tables/deployment.csv"]
    cfg, summary = map(_data, paths[1:3])
    seeds, budget = cfg["lineages"], cfg["budgets"][1]
    _check(seeds == list(range(10001, 10097)) and budget == 500000 and cfg["draws"] == 20000, paths[1])
    pairs, chains, examples = [], [], {}
    digest = sha256()
    with (ROOT / paths[0]).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    _check(digest.hexdigest() == summary["sha"], paths[0])
    with ZipFile(ROOT / paths[0]) as archive:
        for seed in seeds:
            row, examples[seed] = _fork(archive, seed, budget)
            pairs.append(row)
            chain = [json.loads(archive.read(f"p{seed}/g{g}/admission.json")) for g in range(3)]
            _check(chain[0]["proposal"] == examples[seed]["parent"], seed)
            if all(x["eligible"] for x in chain):
                chains.extend(chain)
    deltas = [p["C_off"] - p["C_on"] for p in pairs]
    successes = {k: sum(p["eligible"] and p[k] <= budget for p in pairs) for k in ("on", "off", "bank")}
    rejected = sum(not p["eligible"] for p in pairs)
    late = sum(p["eligible"] and min(p["on"], p["off"]) > budget for p in pairs)
    wins, losses, ties = sum(d > 0 for d in deltas), sum(d < 0 for d in deltas), deltas.count(0)
    _check((wins, losses, ties, rejected, late) == (84, 0, 12, 5, 7) and sum(deltas) == 4628227
           and successes == dict(on=84, off=82, bank=88), paths[0])
    # Resample 96 whole assignments, retaining every failure and both sides of each pair.
    rng = random.Random(cfg["bootstrap_seed"])
    denom = len(pairs) * budget
    draws = sorted(sum(rng.choices(deltas, k=len(pairs))) for _ in range(cfg["draws"]))
    # Match the archived order of operations for the last bit of rounding.
    ci = [draws[i] / len(pairs) / budget for i in (499, 19499)]
    primary = summary["primary"]
    _check(ci == primary["ci"] and sum(deltas) / denom == primary["mean"], paths[2])
    totals = {k: sum(x[k] for x in chains) for k in ("cycles_on", "bank")}
    _check(len(chains) == 264 and all(x["bank"] < x["cycles_on"] for x in chains)
           and totals == dict(cycles_on=108576634, bank=82647507), paths[0])
    g3_saved = sum(x["cycles_off"] - x["cycles_on"] for x in chains if x["stage"] == 2)
    _check(g3_saved == summary["chains"]["g2_saving"] == 4954736, paths[0])
    all_routes = _rows(paths[3])
    routes = [r for r in all_routes if r["core"] == "all"]
    over = {r["core"] for r in all_routes if int(r["cells"]) > 2400}
    _check(len(over) == 3 and all(r["rule_count"] == "3" for r in all_routes if r["core"] in over)
           and all((r["fits"] == "True") == (int(r["cells"]) <= 2400) for r in all_routes), paths[3])
    _check(sorted(int(r["placement"]) for r in routes) == [7, 19, 41]
           and all(r["fits"] == "True" and int(r["cells"]) == 2398 for r in routes), paths[3])
    _check(examples[10012]["timed_candidates"] == [256, 221, 256]
           and examples[10008]["reasons"] == ["nonunique", "gain"], paths[0])
    return dict(paths=paths, budget=budget, n=len(pairs), wins=wins, losses=losses, ties=ties,
                rejected=rejected, both_late=late, successes=successes, saved=sum(deltas),
                mean=sum(deltas) / denom, ci=ci, bank_cells=2398, cap=2400, pairs=pairs,
                chains=dict(n=len(chains) // 3, bank_wins=len(chains), g3_saved=g3_saved, **totals),
                over_cap_g3=len(over), deployment=_deployment(paths[5], pairs, summary["deployment"]),
                fork=examples[10012], adverse=examples[10008])


def _drift():
    paths = ["drift/tables/primary.csv", "drift/tables/resident.csv", "drift/tables/early.json"]
    main, single = map(_rows, paths[:2])
    _check([s["seed"] for s in main] == [s["seed"] for s in single] and len(main) == 32
           and all(s["static"] == s["adaptive"] == s["lower"] and s["switches"] == "0" for s in main), paths)
    tied = sum(int(s["static"]) for s in main)
    fixed, online, changes = (sum(int(x[k]) for x in single) for k in ("static", "adaptive", "switches"))
    screen = _data(paths[2])["synthetic"]
    _check((tied, fixed, online, changes) == (2620832, 5849952, 5240672, 128)
           and (screen["changed"], screen["fixed"], screen["online"]) == (0, 1733935, 1744175), paths)
    return dict(paths=paths, streams=len(main), primary_cap=2260, tied_cycles=tied,
                resident_cap=2120, fixed=fixed, online=online, switches=changes,
                cycles_per_switch=(fixed - online) / changes, exploratory_screen=screen)


def _frontier():
    path = "frontier/results.json"
    hw = _data(path)["hardware"]
    cost = next(c for c in hw["costs"] if c["k"] == 4)
    for key, arm in (("staged", "enabled"), ("inactive", "disabled")):
        _check(hw["profile"] + sum(r[arm] for r in hw["rows"][:4]) == cost[key], path)
    _check((cost["staged"], cost["inactive"], cost["static"]) == (216227, 219999, 116843), path)
    return dict(paths=[path], staged=cost["staged"], disabled=cost["inactive"], joint=cost["static"])


def _self():
    path = "bootstrap/results.json"
    data = _data(path)
    first, ties = data["studies"][0], data["ties"]
    staged = sum(r["enabled"] + r["profile"] for r in first["table"][:3])
    over = sum(r["cells"] > 2400 for r in ties)
    _check(staged == first["costs"]["staged"] == 257322 and first["costs"]["fixed"] == 86075
           and len(ties) == 20 and over == 5, path)
    return dict(paths=[path], staged=staged, post_hoc_fixed=first["costs"]["fixed"],
                top_triples=len(ties), over_cap=over, cap=2400)


def _shared():
    paths = ["shared/results.json", "turning/results.json", "turning/boxes.json"]
    old, new, boxes = map(_data, paths)
    loop, first = old["loop"], new["steps"][:3]
    _check(loop["same"] and loop["plans"] == 56 and loop["cycles"] == [23085, 21677]
           and not loop["qualified"] and all(100 * c > 99 * p for _, p, c in loop["tests"].values()), paths[0])
    _check(sum(s["search"][1] for s in first) == new["staged"] == 20655
           and sum(s["software"] for s in first) == new["all_software"] == 21251
           and first[0]["search"][1] == 7957, paths[1])
    # Each single trade changes the number of shared stamps by at most one.
    minima = boxes["square"]["by_shared"]
    path = [s["presses"] for s in boxes["path"]]
    _check(min(minima[:-1]) == minima[0] == 223 and max(minima) == max(path) == 245
           and minima[-1] == path[-1] == 222 and len(path) == 16, paths[2])
    return dict(paths=paths, disabled=loop["cycles"][0], enabled=loop["cycles"][1],
                qualified=loop["qualified"], staged=new["staged"], all_software=new["all_software"],
                one_search=first[0]["search"][1], stamp_presses=[minima[0], max(path), path[-1]])


def _clocks():
    paths = ["unseen/lineages.csv", "unseen/costs.json", "unseen/results.json", "unseen/twins.json"]
    rows = [x for x in _rows(paths[0]) if x["name"].startswith("main-")]
    cost, results, twins = map(_data, paths[1:])
    _check(len(rows) == 64 and all(int(x["cold"]) - int(x["hot"]) == 433 for x in rows)
           and list(accumulate(cost["per_stage"])) == cost["cumulative"] == [-77, -34, 109, 433], paths)
    fixed = results["main"]["comparisons"]["programmable"]
    _check(fixed["v"] == 8 and fixed["ties"] == 64 and cost["programmable_saving"] == 0, paths)
    cases, witness = twins["cases"], twins["witness"]
    _check(len(cases) == 32 and all(c["comparisons"] == 26 and c["unequal"] == 0 for c in cases)
           and not any(twins["mismatches"].values()) and witness["final"] == [44, 40], paths[3])
    return dict(paths=paths, histories=len(rows), hot_vs_cold=cost["cumulative"],
                programmable_ties=fixed["ties"], engineered_pairs=len(cases),
                matched_counts=sum(c["comparisons"] for c in cases), final_ids=witness["final"])


def collect():
    """Return JSON-compatible evidence with paths relative to the checkout."""
    studies = dict(main=_main(), ring=_ring(), drift=_drift(), frontier=_frontier(),
                   self=_self(), shared=_shared(), clocks=_clocks())
    for name, study in studies.items():
        study["paper"] = f"output/pdf/{name}.pdf"
        for path in [study["paper"], *study["paths"]]:
            _check((ROOT / path).is_file(), path)
    return studies
