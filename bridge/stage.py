"""Use the proof to install a specified optimum. Independently price every step."""
from collections import Counter
from itertools import combinations, permutations
from pathlib import Path
import json
import sys
import zlib

from tools.record import require
from .check import initial, cost_fn
from .codec import tokens
from .maps import designs, HERE, atomic, dump, digest
from .pins import permute
from .storage import solutions


def plan(block, start, goal):
    require(len(start)==len(goal) and all(len(w)==4 for w in start), "whole start")
    incoming = sorted(goal-start)
    r = len(incoming)
    require(r<=4, "outside hand proof")
    if not r:
        return [start]
    counts, b, c = Counter(block),Counter(),{}
    for w,freq in counts.items():
        if w in start and w in goal:
            continue
        row = c.setdefault(w,Counter()) if w in start else b
        for t in tokens(w,incoming):
            if t>=256:
                j = incoming[t-256]
                row[j] += (len(j)-1)*freq
    d = {w:3*counts[w]-sum(row.values()) for w,row in c.items()}
    require(sum(b.values())>=sum(d.values()) and set(d)==start-goal, "destination")
    old = sorted(d,key=lambda w:(d[w],w))
    if r>=3:
        one=old[0]
        def ready(pair):
            return sum(b[j]+c[one][j] for j in pair)>=3*counts[one]
        last=set(incoming)
        if r==4:
            two=old[1]
            last={j for j in incoming if
                  b[j]+c[one][j]+c[two][j]<=sum(b.values())-d[one]-d[two]}
        pair=next(p for p in combinations(incoming,2) if ready(p) and last-set(p))
        end=min(last-set(pair))
        incoming=list(pair)+sorted(set(incoming)-set(pair)-{end})+[end]
    route=[start,start|{incoming[0]}]
    for w,j in zip(old[:-1],incoming[1:],strict=True):
        route.append((route[-1]-{w})|{j})
    route.append(route[-1]-{old[-1]})
    require(route[-1]==goal, "wrong endpoint")
    return route


def check(block, optimum, ds):
    start = initial(block,len(ds))
    goal = frozenset(ds)
    route = plan(block,start,goal)
    # Use an independent eight-segmentation price for all nontrivial paths.
    if start==goal:
        require(optimum==4*len(block)-3*sum(w in start for w in block),"zero change")
        return [[optimum,sorted(s.hex() for s in start)]]
    price=cost_fn(block)
    for left,right in zip(route,route[1:]):
        require(len(left-right)<=1 and len(right-left)<=1 and left!=right and
                len(right)<=len(start)+1 and price(right)<=price(start),"ceiling or move")
    require(price(goal)==optimum,"optimum")
    return [[price(d),sorted(s.hex() for s in d)] for d in route]


def main(binary,root):
    ledger = json.loads(zlib.decompress((HERE/"storage.zlib").read_bytes()))
    counts = Counter()
    all_paths=[]
    offset=0
    for name,seq in designs():
        n = len(seq)//32
        inputs=[]
        for a,b in permutations(range(5),2):
            p=tuple(i for i in range(5) if i not in (a,b))+(a,b)
            code="".join(map(str,p))
            if code=="23410":
                p=(4,3,2,1,0)
            words=[permute(w,p) for _,w in seq[:n*32]]
            for i in range(n):
                require(ledger[offset+len(inputs)][:3]==[name,code,i],"index")
                inputs.append(words[32*i:32*i+32])
        for block,(cost,ds) in zip(inputs,solutions(binary,inputs),strict=True):
            require(cost==ledger[offset][3] and len(ds)==min(len(set(block)),4),"price changed")
            tour=check(block,cost,ds)
            counts[len(initial(block)-set(ds))]+=1
            if len(tour)>1:
                all_paths.append([offset,tour])
            offset+=1
        print(name,offset,flush=True)
    require(offset==len(ledger)==84160,"incomplete census")
    raw=json.dumps(all_paths,separators=(",",":")).encode()
    atomic(root/"install.zlib",zlib.compress(raw,9))
    summary=dict(cases=offset,changes=counts,saved=len(all_paths),sha256=digest(raw))
    print(summary)
    dump(root/"install.json",summary)


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
