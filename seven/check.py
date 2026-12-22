"""Pure standard-library checker for the seven-entry lower and upper bounds.

This file imports neither the discovery program nor any of the other project code.
Run as python3 -B seven/check.py.
"""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


base = Path(__file__).resolve().parent


def verify(doc,cert):
    words=doc["old"] | doc["other"]
    start=frozenset(doc["old"])
    goal=frozenset(doc["destination"])
    need(len(words)==23 and len(start)==len(goal)==7 and not start & goal,"size")
    need(all(type(v)==int and v>0 and len(w)==4 for w,v in words.items()),"words")
    need(min(doc["old"].values())>max(doc["other"].values()),"private start")
    owners=Counter(s for w in words for s in {w[i:j] for i in range(4) for j in range(i+2,5)})
    pool=frozenset(owners)
    shared=sorted(s for s,n in owners.items() if n>1)
    need(len(pool)==115 and shared==["AA","BB","CC","DD"],"stamp universe")

    # Exhaustive closed form for length four. There are just three savings
    # levels below a purchased whole word. Confirm every printed length by DP.
    def length(w,x):
        if w in x:
            return 1
        if w[:3] in x or w[1:] in x or (w[:2] in x and w[2:] in x):
            return 2
        if w[:2] in x or w[1:3] in x or w[2:] in x:
            return 3
        return 4

    for w in words:
        parts=sorted(s for s in pool if s in w)
        for k in range(len(parts)+1):
            for p in combinations(parts,k):
                dp=[0]
                for i in range(1,5):
                    dp.append(1+min(dp[j] for j in range(i) if i-j==1 or w[j:i] in p))
                need(dp[-1]==length(w,p),"wrong segmentation")

    def cost(x):
        return sum(n*length(w,x) for w,n in words.items())

    initial=cost(start)
    need(initial==2082 and cost(goal)==2081,"endpoints")
    # With the shared pieces held fixed, upgrading each single-word piece
    # to that word never hurts. Every whole word still absent has positive gain.
    ceilings=[]
    for k in range(5):
        for p in combinations(shared,k):
            prizes=sorted(((length(w,p)-1)*n,w) for w,n in words.items())[::-1]
            j=7-k
            score=cost(p)-sum(x for x,w in prizes[:j])
            if score<initial:
                need(prizes[j-1][0]>prizes[j][0] and
                     frozenset(p)|{w for _,w in prizes[:j]}==goal,"alternative endpoint")
            ceilings.append(score)
    need(sorted(ceilings)[:2]==[2081,2082],"best other cost")
    # Actual uniqueness before projection. Each of the three selected whole
    # words costs one press, impossible if covered only by private fragments.
    need({s for s in goal if owners[s]==1}=={"abcd","efgh","ijkl"},"goal private")
    def read(s):
        x=frozenset(s.split())
        need(x<=pool and len(x)==len(s.split()),"illegal or repeated stamp")
        return x

    result=[]
    for q,row in zip(range(3),cert,strict=True):
        cap=7+q
        route=[read(s) for v,s in row["path"]]
        need(row["extra"]==q and route[0]==start and route[-1]==goal,"path endpoints")
        for a,b in zip(route,route[1:]):
            need(max(len(a-b),len(b-a))==1 and len(b)<=cap,"illegal transition")
        prices=[cost(x) for x in route]
        need(prices==[v for v,s in row["path"]] and max(prices)==row["peak"],"path price")
        if q==2:
            need(max(prices)==initial,"start bound")
            result.append((q,max(prices),0))
            continue
        closed=row["closed"]
        limit=row["peak"]-1
        states={read(s) for s in closed["component"]}
        need(start in states and closed["ceiling"]==limit,"missing start")
        need(len(states)==len(closed["component"]),"repeated state")
        need({str(k):v for k,v in Counter(map(len,states)).items()}==closed["size_histogram"],"sizes")
        # A cut certificate. Check all exits regardless of which order BFS
        # might have discovered them. Consider insertions, deletions and swaps.
        outside=set()
        links={}
        for x in states:
            val=cost(x)
            need(len(x)<=cap and val<=limit and (len(x)>7 or val>=initial),"bad state")
            link=set()
            for a in [None,*x]:
                sub=x if a is None else x-{a}
                for b in [None,*(pool-x)]:
                    nxt=sub if b is None else sub|{b}
                    if nxt==x or len(nxt)>cap:
                        continue
                    if nxt in states:
                        link.add(nxt)
                    else:
                        outside.add(nxt)
            links[x]=link
        active={start}
        while (more:=set.union(*(links[x] for x in active))-active):
            active.update(more)
        need(active==states,"disconnected pocket")
        need(len(outside)+len(states)==closed["tested"],"boundary size")
        need(min(map(cost,outside))==closed["boundary"]==limit+1,"unsealed boundary")
        result.append((q,max(prices),len(states)))
    return result


def main():
    print(verify(json.loads((base/"instance.json").read_bytes()),json.loads((base/"cert.json").read_bytes())))


if __name__=="__main__":
    main()
