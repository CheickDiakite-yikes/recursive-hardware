"""Suggest small schedule families. The integer checker never executes this module."""
from itertools import combinations
from pathlib import Path
import re
import subprocess
import sys
import time

from bridge.stage_solver import formula, orbits
from tools.record import require, save


def states(n):
    def mask(s):
        return sum(1 << i for i in s)
    for t in range(1, n-1):
        for r in combinations(range(n), t):
            for s in combinations(range(n), t+1):
                yield (mask(r) << n) | mask(s)


def hint(edges, restrict=None):
    # On a second pass, freeze every state outside the first core as
    # unavailable. This substantially reduces the cost of minimizing.
    ids = states(len(edges))
    lines = ["(set-option :produce-unsat-cores true)", "(set-option :smt.arith.solver 2)"]
    if restrict:
        lines.append("(set-option :smt.core.minimize true)")
    for line in formula(edges, False):
        if line.startswith("(assert (=> (and"):
            k = next(ids)
            if restrict and k not in restrict:
                continue
            line = "(assert (! " + line[8:-1] + f" :named c{k}))"
        lines.append(line)
    lines.append("(get-unsat-core)")
    answer = subprocess.check_output(["z3", "-in"], input="\n".join(lines)+"\n",
                                     text=True, timeout=90)
    require(answer.startswith("unsat\n("), answer)
    return sorted(map(int, re.findall(r"c(\d+)", answer)))


def run(root, sample=False):
    root.mkdir(exist_ok=True, parents=True)
    for n in range(3, 7):
        for i, (edges, _) in enumerate(orbits(n)):
            if sample and i not in {0, 120, 227, 427, 637, 661, 664}:
                continue
            path = root / f"{n}-{i:03}.json"
            if path.exists():
                continue
            start = time.monotonic()
            guess = hint(edges)
            core = hint(edges, guess)
            save(path, dict(edges=edges, core=core))
            print(n, i, len(guess), len(core), round(time.monotonic()-start, 3), flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]), "--sample" in sys.argv)
