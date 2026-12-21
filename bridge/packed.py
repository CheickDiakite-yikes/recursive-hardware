"""Exact reachability at a bit ceiling with four or five live stamps."""
from collections import Counter, deque
from itertools import combinations
from pathlib import Path
import signal
import sys

from tools.record import require
from .check import candidates, initial, cost_fn
from .exact import residual
from .longer import setup, stop
from .maps import designs, dump
from .study import variants
from .verify import load


def price(n, slots, presses):
    return min(1+32*n, 2+34*slots+9*presses)


def best_four(block):
    """Raw starts admit every state. Maximize the gain over four whole words."""
    counts, words, shared, cost = setup(block)
    best = (cost(frozenset(words[:4])),words[:4])
    # Overcredit each stamp by its isolated contribution, ignoring collisions.
    bounds = {s:sum(v*(3-residual(w,{s})) for w,v in counts.items()) for s in shared}
    for m in range(1,5):
        target = 4*len(block)-3*sum(counts[w] for w in words[:4-m])
        for combo in combinations(shared,m):
            if target-sum(bounds[t] for t in combo) >= best[0]:
                continue
            fs = frozenset(combo)
            ds = list(combo)+sorted(words,key=lambda w:-residual(w,fs)*counts[w])[:4-m]
            best = min(best,(cost(frozenset(ds)),ds))
    return best


def search(block):
    n = len(block)
    start = initial(block)
    pool = candidates(block)
    value = cost_fn(block)
    def bits(state):
        return price(n,len(state),value(state))
    bound = bits(start)
    def record(state):
        return [bits(state),value(state),sorted(s.hex() for s in state)]
    if bound == 1+32*n:
        presses, ds = best_four(block)
        require(value(frozenset(ds)) == presses, "raw optimizer")
        result = dict(status="raw_optimal",best=record(frozenset(ds)),start=record(start))
        if bits(frozenset(ds)) < bound:
            # All intermediate states fit in raw mode, so direct replacement works.
            series = [start]
            for a,b in zip(sorted(start-set(ds)),sorted(set(ds)-start),strict=True):
                series.append(series[-1]-{a}|{b})
            result.update(status="raw_open",path=list(map(record,series)))
        return result

    prev = {start:None}
    seen = {start}
    todo = deque([start])
    def moves(state):
        for t in sorted(state):
            if len(state)==5:
                yield state-{t}
            for x in pool:
                if x not in state:
                    yield (state-{t})|{x}
        if len(state)==4:
            for x in pool:
                if x not in state:
                    yield state|{x}
    while todo:
        state = todo.popleft()
        for nxt in moves(state):
            if nxt in seen:
                continue
            seen.add(nxt)
            if bits(nxt)>bound:
                continue
            prev[nxt]=state
            if len(nxt)==4 and bits(nxt)<bound:
                tour=[]
                while nxt is not None:
                    tour.append(record(nxt))
                    nxt=prev[nxt]
                # At four slots the previously certified barrier rules out improvement.
                require(any(len(s)==5 for _,_,s in tour),"four-slot contradiction")
                return dict(status="open",path=tour[::-1])
            todo.append(nxt)
    return dict(status="blocked",start=record(start),component=len(prev),tested=len(seen))


def main(output):
    streams={n:dict(variants(c)) for n,c in designs()}
    signal.signal(signal.SIGALRM,stop)
    records=[]
    for r in load("certificates"):
        n,v,k,i = (r[x] for x in ("design","variant","length","block"))
        block=streams[n][v][k*i:k*(i+1)]
        try:
            signal.alarm(30)
            result=search(block)
        except TimeoutError:
            result=dict(status="unresolved")
        finally:
            signal.alarm(0)
        records.append(dict(name=n,variant=v,length=k,index=i,**result))
        print(n,k,i,result["status"],result.get("component",""),flush=True)
        dump(output,records)
    print(Counter(x["status"] for x in records))


if __name__=="__main__":
    main(Path(sys.argv[1]))
