"""Standalone second verifier for the two integer proof tables in the PDF.

Python 3.10+. Run beside layer.jsonl.xz and proof.jsonl.xz or pass both paths.
No project imports. Fractions, all vertex permutations and clause simplification.
"""
from collections import Counter
from fractions import Fraction
from itertools import permutations
from math import comb
from pathlib import Path
import json
import lzma
import sys


def require(ok):
    if not ok:
        raise ValueError("certificate rejected")


def inconsistent(clauses):
    """A positive literal says that a state is bad. No truth assignment may work."""
    if not clauses:
        return False
    shortest = min(clauses, key=len)
    if not shortest:
        return True
    x = next(iter(shortest))
    if len(shortest)>1:
        freq = Counter(i for clause in clauses for i in clause)
        x = max(freq,key=lambda i: freq[i]*freq[-i])
    for literal in ([x] if len(shortest)==1 else [x, -x]):
        reduced = [c - {-literal} if -literal in c else c for c in clauses if literal not in c]
        if not inconsistent(reduced):
            return False
    return True


def verify(edges, states, lists):
    n = len(edges)
    require(3 <= n <= 7)
    indices = range(n)
    for a,b in edges:
        require(type(a)==type(b)==int and 0 <= a <= b < n)
        require(a==b or edges.count([a,b]) <= (1 if n==7 else 2))
    row = [tuple(e) for e in edges]
    col = [j if any(j in e for e in edges) else -1 for j in indices]
    if n<7:
        row = col = list(indices)

    def groups(keys):
        return [[j for j in indices if keys[j]==k] for k in set(keys)]

    def select(mask, keys):
        taken = {j for j in indices if mask >> j & 1}
        for g in groups(keys):
            require([j for j in g if j in taken]==g[:len(taken.intersection(g))])
        return taken

    values = []
    paths = [()]
    for depth in range(1,n-1):
        layer = []
        for i,s in enumerate(states,1):
            require(type(s)==int and 0 < s < 4**n)
            r,a = divmod(s, 2**n)
            require(1 <= r.bit_count() <= n-2 and a.bit_count()==r.bit_count()+1)
            if r.bit_count()!=depth:
                continue
            gone, live = select(r,row), select(a,col)
            loss = [3-sum(v in live for v in edges[j]) if j in gone else 0 for j in indices]
            values.append((i, loss, [int(j in live) for j in indices]))
            layer.append(i)
        paths = [p+(i,) for p in paths for i in layer
                 if not p or states[p[-1]-1] | states[i-1] == states[i-1]]
    require(paths and len(set(states))==len(states))
    data = {i:(u,v) for i,u,v in values}
    clauses = [set(p) for p in paths]
    for terms in lists:
        require(terms and all(type(i)==type(w)==int and i+1 in data and w>0 for i,w in terms))

        def means(keys, side):
            for g in groups(keys):
                total = sum(w*data[i+1][side][j] for i,w in terms for j in g)
                yield Fraction(total,len(g))

        require(max(means(row,0)) <= min(means(col,1)))
        clauses.append({-i-1 for i,w in terms})
    require(inconsistent(clauses))
    return len(paths)


def translations(n):
    # Encode an undirected edge as a base-n digit pair. Relabel both digits.
    return [bytes([min(p[i],p[j])*n+max(p[i],p[j]) for i in range(n) for j in range(n)])
            .ljust(256,b'\0') for p in permutations(range(n))]


def main(files):
    for n in range(3,8):
        rules = translations(n)
        seen = set()
        graphs = paths = lists = 0
        with lzma.open(files[int(n==7)]) as f:
            for line in f:
                edges, states, terms = json.loads(line)
                if len(edges)!=n:
                    continue
                paths += verify(edges, states, terms)
                lists += len(terms)
                code = bytes(a*n+b for a,b in edges)
                images = {bytes(sorted(code.translate(p))) for p in rules}
                require(min(images) not in seen)
                seen.add(min(images))
                graphs += len(images)
        # Choose doubles, then singles among nonloops. Distribute leftover loops.
        m = comb(n,2)
        count = sum(comb(m,d)*comb(m-d,s)*comb(2*n-2*d-s-1,n-1)
                    for d in range(1 if n==7 else n//2+1) for s in range(n-2*d+1))
        require(graphs==count)
        print(n, len(seen), graphs, paths, lists, flush=True)


if __name__ == '__main__':
    main(sys.argv[1:] or [Path(__file__).with_name(f) for f in ('layer.jsonl.xz','proof.jsonl.xz')])
