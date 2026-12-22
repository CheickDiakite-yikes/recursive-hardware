"""Find small families of safe schedules. Z3 only suggests states to the checker."""
from collections import Counter
from functools import lru_cache
from itertools import combinations_with_replacement, combinations, groupby, permutations, product
import json
from pathlib import Path
import re
import subprocess
import sys
from tools.record import save

N = 7


def canonical(edges):
    # Refine by degrees and neighbor degrees before trying residual permutations.
    degree = Counter(v for e in edges for v in e)
    loops = Counter(i for i, j in edges if i == j)

    def signature(i):
        neighbors = sorted(-degree[j] for e in edges if i in e for j in e if j != i)
        return -degree[i], -loops[i], neighbors

    groups = [tuple(v) for _, v in groupby(sorted(degree, key=signature), key=signature)]
    best = None
    for order in product(*(permutations(v) for v in groups)):
        p = {v: i for i, v in enumerate(j for g in order for j in g)}
        rep = tuple(sorted((min(p[u], p[v]), max(p[u], p[v])) for u, v in edges))
        if best is None or rep < best:
            best = rep
    return best


def patterns():
    seen = {()}
    for _ in range(N):
        new = set()
        for e in seen:
            size = min(N, max((v for f in e for v in f), default=-1) + 3)
            for a, b in combinations_with_replacement(range(size), 2):
                if a == b or (a, b) not in e:
                    new.add(canonical(e + ((a, b),)))
        seen = new
    return sorted(seen)


@lru_cache(None)
def masks(t):
    return [sum(1 << i for i in x) for x in combinations(range(N), t)]


def formula(e, limit, keep=None):
    # Active columns precede all unused ones. Sort equal-edge removals by
    # increasing liability and give unused columns their mean bonus.
    opts = ['(set-option :produce-unsat-cores true)', '(set-option :smt.arith.solver 2)']
    if keep is not None:
        opts.append('(set-option :smt.core.minimize true)')
    opts.append('(set-logic QF_LRA)')

    def add(xs):
        return '(+ 0 ' + ' '.join(xs) + ')'

    k = max(max(a) for a in e) + 1
    keys = [f'd{i}' for i in range(N)] + [f'b{i}' for i in range(min(N, k+1))]
    for x in keys:
        opts.extend([f'(declare-const {x} Real)', f'(assert (>= {x} 0))'])
    b = add(f'b{min(i,k)}' for i in range(N))
    d = add(f'd{i}' for i in range(N))
    opts.append(f'(assert (>= {b} {d}))')
    for i in range(1, N):
        if e[i-1] == e[i]:
            opts.append(f'(assert (<= d{i-1} d{i}))')
    prior = {}
    for t in range(1, N-1):
        now = {}
        for r in masks(t):
            if any(r>>i&1 and not (r>>(i-1)&1) and e[i-1] == e[i] for i in range(1, N)):
                continue
            for s in masks(t+1):
                x = (r << N) | s
                if keep is not None and x not in keep:
                    continue
                if (s>>k) & ((s>>k)+1):
                    continue
                terms = [(3-((s>>u)&1)-((s>>v)&1), i) for i, (u, v) in enumerate(e) if r>>i&1]
                if sum(z-1 for z, i in terms) > limit:
                    continue
                prev = []
                for i in range(N):
                    if r >> i & 1:
                        for j in range(N):
                            p = x ^ (1 << (N+i)) ^ (1 << j)
                            if p in prior:
                                prev.append(prior[p])
                if t > 1 and not prev:
                    continue
                ready = '(or ' + ' '.join(prev) + ')' if prev else 'true'
                lhs = add(f'(* {z} d{i})' for z, i in terms)
                rhs = add(f'b{min(i,k)}' for i in range(N) if s>>i&1)
                now[x] = f'v{x}'
                opts.extend([f'(declare-const v{x} Bool)',
                             f'(assert (! (=> (and {ready} (<= {lhs} {rhs})) v{x}) :named c{x}))'])
        prior = now
    if prior:
        opts.append('(assert (not (or ' + ' '.join(prior.values()) + ')))')
    return '\n'.join(opts + ['(check-sat)', '(get-unsat-core)']) + '\n'


def hint(text):
    z = subprocess.run(['z3', '-in', '-T:15'], input=text, text=True, capture_output=True, timeout=20)
    if z.stdout.startswith('unsat'):
        return sorted(map(int, re.findall(r'c(\d+)', z.stdout)))
    if z.stdout.startswith(('sat', 'timeout')):
        return z.stdout.splitlines()[0]
    raise RuntimeError(z.stdout[:250])


def run(root):
    root.mkdir(parents=True, exist_ok=True)
    stats = Counter()
    for i, e in enumerate(patterns()):
        path = root / f'{i:04}.json'
        if not path.exists():
            attempts = []
            for h in [0, 1, 2, 4, 10]:
                p = hint(formula(e, h))
                if isinstance(p, str):
                    attempts.append(p)
                    continue
                q = hint(formula(e, h, set(p)))
                if isinstance(q, list):
                    save(path, [e, q, h, attempts])
                    break
            else:
                print('unresolved', i, e, attempts, flush=True)
                continue
        edges, states, h, _ = json.loads(path.read_bytes())
        if tuple(map(tuple, edges)) != e:
            raise ValueError('stale checkpoint')
        stats[h] += 1
        if i % 100 == 0 or len(states) > 38:
            print(i, len(states), dict(stats), flush=True)
    print(dict(stats), flush=True)
    if sum(stats.values()) != 1143:
        raise ValueError('incomplete')


if __name__ == '__main__':
    run(Path(sys.argv[1]))
