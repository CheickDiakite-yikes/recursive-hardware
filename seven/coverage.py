"""A check on weighted coverage alone, independently of the printing rules."""
from heapq import heappop, heappush
import json
import lzma
from itertools import chain
from seven.upper import verify
from pathlib import Path

HERE = Path(__file__).resolve().parent


def require(ok, condition):
    if not ok:
        raise ValueError(condition)


def solve(rows, bonus):
    # Sets 0..n-1 are old, sets n..2n-1 new. An item is (weight, owners).
    n = len(bonus)
    items = []
    for i, (w, a, b) in enumerate(rows):
        items.append((w, 1 << i))
        for j in a, b:
            items.append((w, (1 << i) | (1 << (n+j))))
    for j, credit in enumerate(bonus):
        if credit:
            items.append((credit, 1 << (n+j)))
    size = 1 << (2*n)
    cover = [sum(w for w, owners in items if mask & owners) for mask in range(size)]
    start, end = (1 << n)-1, ((1 << n)-1) << n
    wins = [s for s in range(size) if s.bit_count() <= n and cover[s] > cover[start]]
    require(end in wins, "target failed")
    def best(q):
        # Maximize the minimum covered weight, including start and end.
        labels = [-1]*size
        labels[start] = cover[start]
        todo = [(-cover[start], start)]
        while todo:
            minus, s = heappop(todo)
            if -minus < labels[s]:
                continue
            if s == end:
                return -minus
            drops = [1 << i for i in range(2*n) if s & (1 << i)]
            adds = [1 << i for i in range(2*n) if not s & (1 << i)]
            for drop in [0, *drops]:
                for add in [0, *adds]:
                    nxt = s ^ drop ^ add
                    floor = min(-minus, cover[nxt])
                    if nxt.bit_count() <= n+q and floor > labels[nxt]:
                        labels[nxt] = floor
                        heappush(todo, (-floor, nxt))
        raise ValueError("unreachable end")
    return dict(items=len(items), sets=2*n, subsets=size, start=cover[start],
                end=cover[end], better=len(wins), floors=[best(q) for q in range(3)])


def main():
    seven = [(97, 0, 1), (97, 1, 0), (97, 0, 2), (97, 2, 0),
             (78, 0, 3), (72, 1, 2), (108, 1, 3)]
    data = solve(seven, [48, 48, 48, 71, 144, 144, 144])
    require(data["better"] == 1, "second destination")
    paths = json.loads((HERE/"cert.json").read_text())
    require(data["floors"] == [1938 - (r["peak"] - 2082) for r in paths], "disagreement")
    six = [(15, 0, 1)]*3 + [(15, 0, 2)]*2 + [(11, 1, 2)]
    results = [solve([(4, 0, 1)]*5, [0, 0, 7, 7, 7]),
               solve(six, [7, 7, 7, 22, 22, 22]), data]
    with (lzma.open(HERE/"layer.jsonl.xz") as original,
          lzma.open(HERE/"extra.jsonl.xz") as extra):
        proof = verify(chain(original, extra), extended=True)
    return {"examples": results, "combined": {str(k): v for k, v in proof.items()}}


if __name__ == "__main__":
    result = main()
    require(result == json.loads((HERE/"coverage.json").read_bytes()), "stale coverage record")
    print(json.dumps(result, indent=2))
