"""Secondary tests, specified after the primary outcomes. See FOLLOWUP.md."""
from collections import Counter
from functools import lru_cache
from heapq import heappush, heappop
from itertools import combinations
import json
from pathlib import Path
import signal
import sys
import zlib

from .maps import HERE, designs, atomic, dump
from .study import variants
from .exact import solve, fragments, residual, path, tie_exit


def setup(block):
    counts = Counter(block)
    words = sorted(counts, key=lambda w: (-counts[w], w))
    f = Counter(p for w in words for p in fragments(w))
    shared = sorted(p for p, c in f.items() if c > 1)
    @lru_cache(maxsize=20000)
    def cost(ds):
        return len(block)+sum(n*residual(w, ds) for w,n in counts.items() if w not in ds)
    return counts, words, shared, cost


def reach(block, goal, full=False, monotone=True):
    """Find a certificate, including all private fragments when full is set."""
    counts, words, shared, cost = setup(block)
    options = words + (sorted(set.union(*(fragments(w) for w in words))) if full else shared)
    start = frozenset(words[:4])
    initial = cost(start)
    queue = [(initial, 0, start)]
    parent = {start: None}
    ceilings = {}
    while queue:
        v, _, cur = heappop(queue)
        if v == goal:
            trace = []
            while cur is not None:
                trace.append([cost(cur), sorted(x.hex() for x in cur)])
                cur = parent[cur]
            return trace[::-1]
        ceiling = v if monotone else initial
        for t in sorted(cur):
            face = cur-{t}
            if ceilings.get(face, -1) >= ceiling:
                continue
            ceilings[face] = ceiling
            for p in options:
                if p in cur:
                    continue
                nxt = face|{p}
                if nxt not in parent and (c := cost(nxt)) <= ceiling:
                    parent[nxt] = cur
                    heappush(queue, (c, len(parent), nxt))
    return None


def optimum(block, goal):
    trace = reach(block, goal)
    if trace:
        return "monotone", trace
    trace = reach(block, goal, full=True)
    if trace:
        return "monotone_full", trace
    trace = reach(block, goal, monotone=False)
    if trace:
        return "needs_rise", trace
    # First reach of the global optimum instead of just any strict win.
    _,words,shared,cost = setup(block)
    def lift(ds):
        return goal if cost(ds) == goal else max(cost(ds), cost(frozenset(words[:4])))
    peak, trace = path(words[:4], words+shared, lift)
    return "excess_"+str(peak), [[cost(frozenset(bytes.fromhex(x) for x in row)), row] for _,row in trace]


def larger(block):
    counts, words, shared, cost = setup(block)
    if len(words) <= 4:
        return "optimal", []
    if tie_exit(block):
        return "tie_or_single", []
    start = words[:4]
    base = cost(frozenset(start))
    # Upper bound: allocate the whole-word slots independently and credit each
    # purchased stamp its full in-isolation saving, even on covered words.
    cap = {p: sum(v*(3-residual(w, {p})) for w,v in counts.items()) for p in shared}
    ranked = sorted(shared, key=lambda p:-cap[p])
    for size in range(1,min(len(shared),4)+1):
        maximum = sum(cap[p] for p in ranked[:size])
        required = 3*sum(counts[w] for w in start[4-size:])
        if maximum <= required:
            continue
        for picks in combinations(ranked, size):
            if sum(cap[p] for p in picks) <= required:
                continue
            chosen = frozenset(picks)
            prizes = sorted((residual(w, chosen)*counts[w] for w in words), reverse=True)
            if len(block)+sum(prizes[4-size:]) < base:
                peak, trace = path(start, words+shared, cost)
                return ("barrier" if peak else "plateau"), trace
    return "optimal", []


def stop(*args):
    raise TimeoutError


def main(root):
    root.mkdir(exist_ok=True, parents=True)
    signal.signal(signal.SIGALRM, stop)
    _, *rows = json.loads(zlib.decompress((HERE/"blocks.zlib").read_bytes()))
    goals = {(n,i):opt for n,v,i,d,s,m,b,opt,r,_,_ in rows if v=="primary" and r}
    summary, witnesses, raw = {}, [], []
    for name, cells in designs():
        checkpoint = root/(name+".json")
        if not checkpoint.exists():
            answers = []
            for v, seq in variants(cells):
                if v not in ("primary","reverse"):
                    continue
                for length in ([16,32,64,128] if v == "primary" else [32,64,128]):
                    for i in range(len(seq)//length):
                        block = seq[i*length:(i+1)*length]
                        if length == 16 and (name,i) not in goals:
                            continue
                        try:
                            signal.alarm(30)
                            if length == 16:
                                status, trace = optimum(block,goals[name,i])
                            else:
                                status, trace = larger(block)
                        except TimeoutError:
                            status, trace = "unresolved", []
                        finally:
                            signal.alarm(0)
                        answers.append([name,v,length,i,status,trace])
            dump(checkpoint, answers)
        for n,v,length,i,status,trace in json.loads(checkpoint.read_bytes()):
            summary.setdefault(v+"_"+str(length),Counter())[status] += 1
            raw.append([n,v,length,i,status,trace])
            if status in ("barrier","needs_rise","unresolved") or status.startswith("excess"):
                witnesses.append(raw[-1])
        print(name, len(witnesses), flush=True)
    dump(root/"extensions.json",dict(summary=summary, witnesses=witnesses))
    atomic(root/"paths.zlib",zlib.compress(json.dumps(raw, separators=(",", ":")).encode(),9))
    print(summary)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
