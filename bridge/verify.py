"""Pressure tests for the hand proof, pin certificates and the staging control."""
import argparse
from collections import Counter
from itertools import combinations, permutations
import json
from pathlib import Path
import zlib

from turning.boxes import cost_sum
from .maps import HERE, designs, dump, digest
from .math_check import require
from .check import initial, cost_fn, certify
from .pins import permute
from .longer import setup, path
from .storage import batch
from .study import variants


def load(name):
    return json.loads((HERE/(name+".json")).read_bytes())


def six():
    data = load("math")["six"]
    counts = data["rows"]
    private = set(data["private"])
    types = set(counts) | set("ABC DEF GHI JKL MNO PQR".split())
    curve = [1000]*7
    total = 0
    for stamps in combinations(sorted(types),6):
        total += 1
        score = cost_sum(counts,set(stamps))
        dist = len(private-set(stamps))
        curve[dist]=min(curve[dist],score)
    require(total==3003 and min(curve[:6])==158 and curve[-1]==156)
    return dict(subsets=total,minimum=curve)


def scratch(block,trace):
    """Add one fifth entry, swap one at a time, return to four live entries."""
    value=cost_fn(block)
    start,end=[frozenset(bytes.fromhex(x) for x in trace[i][1]) for i in (0,-1)]
    require(initial(block)==start and value(end)<value(start))
    for entering in permutations(sorted(end-start)):
        for leaving in permutations(sorted(start-end)):
            ds = start
            trial = [ds]
            for j,t in enumerate(entering):
                if j:
                    ds = ds-{leaving[j-1]}
                ds=ds|{t}
                trial.append(ds)
            trial.append(ds-{leaving[-1]})
            require(trial[-1]==end and max(map(len,trial))==5)
            if max(map(value,trial))<=value(start):
                return [[value(d),sorted(s.hex() for s in d)] for d in trial]
    return None


def greedy_ties(block):
    value = cost_fn(block)
    from .check import candidates
    pool = set(candidates(block))
    states={frozenset()}
    report=[]
    for t in range(4):
        next_states=set()
        for ds in states:
            choices=[ds|{x} for x in pool-ds]
            best=min(map(value,choices))
            next_states.update(q for q in choices if value(q)==best)
        states=next_states
        report.append([len(states),min(map(value,states)),max(map(value,states))])
    return report


def witness_check(streams):
    full = load("cover")
    expected=set()
    for p in permutations(range(5)):
        expected.add("".join(map(str,sorted(p[:3])+list(p[3:]))))
    require(len(expected)==20 and set(full)==expected)
    counts=Counter()
    for code,results in full.items():
        for length,entry in results.items():
            if entry is None:
                require((code,length)==("02431","64"))
                continue
            n,i,receipt=entry
            k=int(length)
            p=tuple(map(int,code))
            block=[permute(w,p) for w in streams[n]["primary"][k*i:k*(i+1)]]
            require(certify(block,receipt["path"])==receipt["check"])
            counts[k]+=1
    require(counts=={32:20,64:19,128:20})
    return dict(counts)


def negative_control(binary,streams):
    # No barrier in a single 64-cell pin class. Cross-check every optimum in C++.
    # A non-optimal start also needs a witness of a nonlosing path.
    blocks=[]
    for name in streams:
        seq=[permute(w,(0,2,4,3,1)) for w in streams[name]["primary"]]
        blocks.extend(seq[i:i+64] for i in range(0,len(seq)-63,64))
    seen=Counter()
    from .exact import residual, fragments
    for block,(best,_) in zip(blocks,batch(binary,blocks),strict=True):
        price = cost_fn(block)
        start=initial(block)
        if price(start)==best:
            seen["optimal"]+=1
            continue
        counts = Counter(block)
        weights = sorted(counts.values(),reverse=True)
        d=weights[3]
        heavy = {w for w in counts if counts[w]>d}
        tied = {w for w in counts if counts[w]==d}
        support = Counter(p for w in counts for p in fragments(w))
        for t,k in support.items():
            if k<2:
                continue
            order=lambda w:(-counts[w]*residual(w,{t}),w)
            chosen=heavy|set(sorted(tied,key=order)[:4-len(heavy)])
            ds=frozenset(sorted(chosen,key=order)[:3]+[t])
            if price(ds)<price(start):
                require(price(frozenset(chosen))==price(start) and len(ds-chosen)==1)
                seen["single_after_private_ties"]+=1
                break
        else:
            _,words,shared,quick=setup(block)
            peak,tour=path(words[:4],words+shared,quick)
            from .check import replay
            replay(block,tour)
            require(peak==0)
            seen["other_paths"]+=1
    require(sum(seen.values())==len(blocks)==2100)
    return dict(seen)


def verify(binary):
    streams={name:dict(variants(c)) for name,c in designs()}
    scratch_paths, tough = [],[]
    both=set()
    for n,v,k,i,status,trace in load("extensions")["witnesses"]:
        require((n,k,i) not in both and status=="barrier")
        both.add((n,k,i))
        block=streams[n][v][i*k:i*k+k]
        tour=scratch(block,trace)
        scratch_paths.append([n,v,k,i,tour])
        if (n,k,i,v) in (("log2",32,125,"primary"),("mem_ctrl",64,166,"reverse")):
            tough.append([n,v,k,i,greedy_ties(block)])
    require(len(scratch_paths)==39)
    pin=witness_check(streams)
    print("pin classes",pin,"one extra",sum(bool(t[-1]) for t in scratch_paths),"hard",tough,flush=True)
    anti=negative_control(binary,streams)
    print("64-cell negative control",anti,flush=True)
    return dict(six=six(),pins=pin,negative=anti,staging=scratch_paths,ties=tough)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("binary")
    p.add_argument("output",type=Path)
    args=p.parse_args()
    dump(args.output,verify(args.binary))
