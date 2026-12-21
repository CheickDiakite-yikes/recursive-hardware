"""Offline replay of the frozen census and clearly marked tie diagnostic."""
import argparse
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
import random
import sys
import zlib

from .codec import N, K, encode, decode
from .exact import solve, tie_exit
from .maps import CONF, HERE, designs, digest, dump, atomic


@lru_cache(None)
def reverse(w):
    v = int.from_bytes(w, "little")
    out = 0
    for i in range(32):
        out |= ((v >> i) & 1) << int(f"{i:05b}"[::-1], 2)
    return out.to_bytes(4, "little")


def variants(cells):
    seq = [w for _, w in cells]
    yield "primary", seq
    rev = [reverse(w) for w in seq]
    if [reverse(w) for w in rev] != seq:
        raise ValueError("pin map")
    yield "reverse", rev
    yield "five_only", [w for n, w in cells if n == 5]
    shuffled = seq.copy()
    random.Random(CONF["shuffle_seed"]).shuffle(shuffled)
    yield "shuffled", shuffled


def check_cost(block, ds, presses):
    bits = encode(block, ds, presses)
    if decode(bits) != block:
        raise ValueError("round trip")
    return len(bits)


def census(name, cells):
    metrics, rows, examples = {}, [], []
    primary = []
    for variant, seq in variants(cells):
        tally = Counter()
        nblocks, tail = divmod(len(seq), N)
        bits0 = bits1 = tail*32
        for i in range(nblocks):
            block = seq[N*i:N*(i+1)]
            r, private, opt, path = solve(block, K)
            radius = r["radius"]
            barrier = r["barrier"]
            easy = radius == 1 or (bool(radius) and tie_exit(block, K))
            if easy and barrier:
                raise ValueError("tie path missing")
            r["tie_exit"] = easy
            rows.append([name, variant, i, *r.values()])
            tally["blocks"] += 1
            tally["presses_start"] += r["start"]
            tally["presses_best"] += r["optimum"]
            tally["tied_exit"] += int(easy and radius > 1)
            tally["no_single_even_after_ties"] += int(bool(radius) and not easy)
            tally["radius_" + str(radius or 0)] += 1
            tally["positive_barriers"] += int(bool(barrier))
            tally["support_le_two"] += int(r["support"] <= 2)
            tally["support_three"] += int(r["support"] == 3)
            tally["support_three_hard"] += int(r["support"] == 3 and (radius or 0) > 2)
            tally["uniform"] += int(len(set(Counter(block).values())) == 1)
            if variant == "primary":
                primary.append(r)
                bits0 += check_cost(block, private, r["start"])
                bits1 += check_cost(block, opt, r["optimum"])
            if variant == "reverse":
                a = primary[i]
                tally["both_nonlocal"] += int((a["radius"] or 0) > 1 and (radius or 0) > 1)
                tally["both_improve"] += int(bool(radius and a["radius"]))
                tally["both_barriers"] += int(bool(barrier and a["barrier"]))
            if barrier or radius == 4 or (radius and not easy):
                examples.append(dict(name=name, variant=variant, block=i,
                                     words=[w.hex() for w in block], trace=path, **r))
        tally["tail"] = tail
        if variant == "primary":
            tally.update({"raw_bytes": 4*len(seq),
                          "zlib_bytes": len(zlib.compress(b"".join(seq), 9)),
                          "native_bytes": (sum(1 << n for n, _ in cells)+7)//8,
                          "private_bytes": (bits0+7)//8, "best_bytes": (bits1+7)//8})
        metrics[variant] = dict(tally)
    return metrics, rows, examples


def report(folder):
    progress = folder / "checkpoints"
    progress.mkdir(parents=True, exist_ok=True)
    signature = digest(b"".join((HERE / f).read_bytes() for f in
                       ["study.py", "exact.py", "codec.py", "maps.py", "protocol.json", "cells.zlib"]))
    totals = {v: Counter() for v in ["primary"] + CONF["controls"]}
    summary, records, exemplars = {}, [], []
    for name, cells in designs():
        checkpoint = progress / (name + "-" + signature[:16] + ".json")
        if not checkpoint.exists():
            data = census(name, cells)
            dump(checkpoint, data)
        result, rows, examples = json.loads(checkpoint.read_bytes())
        summary[name] = result
        records.extend(rows)
        exemplars.extend(examples)
        for v, values in result.items():
            totals[v].update(values)
        print(name, len(rows), "complete", flush=True)
    columns = ["design", "variant", "block", "support", "squares", "distinct", "start",
               "optimum", "radius", "barrier", "tie_exit"]
    raw = json.dumps([columns, *records], separators=(",", ":")).encode()
    atomic(folder / "blocks.zlib", zlib.compress(raw, 9))
    dump(folder / "witnesses.json", exemplars)
    dump(folder / "counts.json", dict(totals=totals, designs=summary, rows_sha256=digest(raw)))
    print(json.dumps(totals, sort_keys=True))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("out", type=Path)
    args = p.parse_args()
    report(args.out)
