"""Extend the finite upper proof for weighted coverage with more repetitions."""
from collections import Counter
from itertools import combinations_with_replacement as multi, permutations
import json
import lzma
from pathlib import Path
import sys

from .generate import construct
from .hints import hint
from tools.record import save


def extras(n):
    seen = set()
    for pattern in multi(multi(range(n), 2), n):
        if pattern in seen:
            continue
        largest = max((v for (a, b), v in Counter(pattern).items() if a != b), default=0)
        if 3 <= largest <= 4:
            for p in permutations(range(n)):
                seen.add(tuple(sorted(tuple(sorted((p[a], p[b]))) for a, b in pattern)))
            yield pattern


def run(root):
    root.mkdir(exist_ok=True, parents=True)
    lines = []
    for n in (3, 4, 5):
        for i, e in enumerate(extras(n)):
            path = root / f"{n}-{i}.json"
            if not path.exists():
                save(path, construct(e, hint(e, hint(e))))
            result = json.loads(path.read_bytes())
            lines.append(json.dumps(result, separators=(",", ":")))
            print(n, i, len(result[1]), len(result[2]), flush=True)
    temp = root/"proof.tmp"
    temp.write_bytes(lzma.compress(("\n".join(lines)+"\n").encode(), preset=4))
    temp.replace(root/"extra.jsonl.xz")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
