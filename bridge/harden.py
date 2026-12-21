"""Certificates for a family on which every forward greedy run is trapped."""
from collections import Counter
from itertools import combinations
from pathlib import Path
import random
import sys
from .maps import dump
from .math_check import require, support
from turning.boxes import cost_sum


def cycle(n, seed):
    vertices = list(range(n))
    random.Random(seed).shuffle(vertices)
    return [(i,(i+1)%n) for i in range(n)] + list(zip(vertices[::2],vertices[1::2]))


def certificate(n,edges,power=256):
    """Compute trace A^m by walking from each vertex. No floating point."""
    require(power>0 and power%2==0)
    graph = [[] for _ in range(n)]
    for i,j in edges:
        require(0<=i<n and 0<=j<n and i!=j)
        graph[i].append(j)
        graph[j].append(i)
    require(all(len(r)==3 for r in graph))
    # Symmetry gives (A^m)[i,i] as a squared Euclidean norm.
    trace = 0
    for i in range(n):
        v = [int(j==i) for j in range(n)]
        for _ in range(power//2):
            v = [v[a]+v[b]+v[c] for a,b,c in graph]
        trace += sum(x*x for x in v)
    return dict(trace=trace, power=power,
                passes=(trace-3**power)*25**power < 71**power)


def instance(n,edges,discount_all=False):
    next_index = Counter()
    main, bonus = {},0
    unit = 400
    for j,(a,b) in enumerate(edges,n):
        high = 708 + 4*next_index[a]
        low = 428 + 4*next_index[b]
        next_index[a]+=1
        next_index[b]+=1
        discount = int(j==n or discount_all)
        loop = 4*unit-high-low-discount
        bonus += discount
        require(708<=high<=716 and 428<=low<=436 and 447<=loop<=464)
        require(3*high>high+low+2*loop and loop>low)
        main[a,a,j,j]=high
        main[b,b,j,j]=low
        main[j,j,j,j]=loop
    require(len(next_index)==n and set(next_index.values())=={3})
    spares={tuple(range(10*n+4*i,10*n+4*i+4)):unit for i in range(2*n)}
    allwords = main | spares
    require(support(allwords)==3)
    pairs = [(i,i) for i in range(n+len(edges))]
    # Verify strict dominance of each shared entry after every local history.
    local = 0
    for p in pairs:
        occurrences = [(w,allwords[w]) for w in main if p in (w[:2],w[2:])]
        require(len(occurrences)==3)
        for mask in range(1,8):
            subset = [(w,v) for i,(w,v) in enumerate(occurrences) if mask>>i&1]
            shared = sum(v*((w[:2]==p)+(w[2:]==p)) for w,v in subset)
            require(shared < max(3*v for _,v in subset))
            local+=1
    start = cost_sum(allwords,set(main))
    goal = cost_sum(allwords,set(pairs)|set(spares))
    require(start == 5600*n-bonus and goal == start-bonus)
    proof = dict(k=len(main),start=start,goal=goal,local_comparisons=local)
    if n<=6:
        levels = [-10**6]*(n+1)
        winners = 0
        for mask in range(1<<len(pairs)):
            active = {p for i,p in enumerate(pairs) if mask>>i&1}
            gains = []
            for w,v in allwords.items():
                gain = (3-int(w[:2] in active)-int(w[2:] in active))*v
                gains.append((gain,w))
            ds = active | {w for _,w in sorted(gains,reverse=True)[:len(main)-len(active)]}
            actual = cost_sum(allwords,ds)
            c = sum((w[:2] in active)!=(w[2:] in active) for w in main)
            x = len(active.intersection(pairs[:n]))
            y = len(active)-x
            require(start-actual <= (y if discount_all else 1)-28*c)
            levels[x]=max(levels[x],start-actual)
            winners+=int(actual<start)
        if not discount_all:
            require(winners==1)
        proof.update(max_gain_by_x=levels,winning_selections=winners,selections=1<<len(pairs))
    return proof


def main():
    n,seed = 320,0
    edges = cycle(n,seed)
    proof = certificate(n,edges)
    print(proof,flush=True)
    require(proof["passes"])
    rows=[]
    for order,graph in [(4,list(combinations(range(4),2))),(4,cycle(4,0)),(n,edges)]:
        rows.append(dict(vertices=order, edges=graph, single=instance(order,graph),
                         proportional=instance(order,graph,True)))
    return dict(graphs=rows, walk=proof, cycle_matching_seed=seed)


if __name__=="__main__":
    dump(Path(sys.argv[1]),main())
