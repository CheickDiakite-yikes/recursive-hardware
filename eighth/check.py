"""Standalone proof checker. Only Python integers, no solver or project imports."""
from collections import Counter
from itertools import permutations, product
from math import comb, factorial
from pathlib import Path
import json
import lzma
import sys

N = 7
HERE = Path(__file__).resolve().parent


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def orbit(edges):
    """Canonicalize an edge multiset by degrees alone, count its stabilizer."""
    degree = Counter(v for pair in edges for v in pair)
    blocks = [[v for v in range(N) if degree[v] == d]
              for d in sorted({degree[i] for i in range(N)})]
    images = Counter()
    for groups in product(*(permutations(g) for g in blocks)):
        order = [i for group in groups for i in group]
        rank = {v: i for i, v in enumerate(order)}
        image = tuple(sorted(tuple(sorted((rank[a], rank[b]))) for a, b in edges))
        images[image] += 1
    key = min(images)
    return key, factorial(N) // images[key]


def bits(x):
    while x:
        bit = x & -x
        yield bit.bit_length() - 1
        x -= bit


def impossible(paths, rules, n):
    """Refute the CNF 'each path has a bad state, each rule a good state'.

    A bit indexes a clause, not a variable. The two banks of clauses have
    opposite signs. Propagate unit clauses to a fixed point before splitting
    on a Boolean variable. No assumptions on the order of state failures.
    """
    pos, neg = [0]*n, [0]*n
    for bank, clauses in ((pos, paths), (neg, rules)):
        for k, members in enumerate(clauses):
            for i in members:
                bank[i] |= 1 << k

    joint = [a | (b << len(paths)) for a,b in zip(pos,neg)]

    def refute(open_pos, open_neg, free):
        while True:
            seen = twice = 0
            for i in bits(free):
                here = joint[i]
                twice |= seen & here
                seen |= here
            todo = open_pos | (open_neg << len(paths))
            if todo & ~seen:
                return True
            if not open_pos or not open_neg:
                return False
            lone = todo & ~twice
            if not lone:
                break
            for i in bits(free):
                bad = lone & pos[i]
                good = (lone >> len(paths)) & neg[i]
                if bad and good:
                    return True
                if bad or good:
                    free ^= 1 << i
                    if bad:
                        open_pos &= ~pos[i]
                    else:
                        open_neg &= ~neg[i]
        # Prefer a variable occurring often with both signs.
        i = max(bits(free), key=lambda j: ((open_pos & pos[j]).bit_count() *
                                           (open_neg & neg[j]).bit_count()))
        rest = free ^ (1 << i)
        return (refute(open_pos & ~pos[i], open_neg, rest) and
                refute(open_pos, open_neg & ~neg[i], rest))

    return refute((1 << len(paths))-1, (1 << len(rules))-1, (1 << n)-1)


def case(edges, states, conflicts):
    need(len(edges) == N and all(len(e) == 2 and all(type(x) is int and 0 <= x < N
         for x in e) and e[0] <= e[1] for e in edges), 'edge')
    classes = {}
    for i, (u, v) in enumerate(edges):
        classes.setdefault((u, v), []).append(i)
    need(all(u == v or len(g) == 1 for (u, v), g in classes.items()), 'repeated pair')
    active = set(x for e in edges for x in e)
    idle = sorted(set(range(N)) - active)
    cols = [[i] for i in active] + ([idle] if idle else [])
    layers = [[] for _ in range(N-2)]
    charges, bonuses = [], []
    need(len(set(states)) == len(states), 'duplicate state')
    worst = 0
    for k, s in enumerate(states):
        need(type(s) is int and 0 < s < 1 << (2*N), 'state')
        r, c = divmod(s, 1 << N)
        removed, added = set(bits(r)), set(bits(c))
        t = len(removed)
        need(1 <= t <= N-2 and len(added) == t+1, 'capacity')
        for g in classes.values():
            need([i for i in g if i in removed] == g[:len(removed.intersection(g))], 'row prefix')
        need([i for i in idle if i in added] == idle[:len(added.intersection(idle))], 'column prefix')
        u = [1 + sum(v not in added for v in e) if i in removed else 0
             for i, e in enumerate(edges)]
        worst = max(worst, sum(u)-t)
        need(worst <= 1, 'more than one missing endpoint')
        charges.append(u)
        bonuses.append([int(j in added) for j in range(N)])
        layers[t-1].append(k)
    rules = []
    for terms in conflicts:
        need(terms and all(type(i) is int and 0 <= i < len(states) and type(w) is int
                            and w > 0 for i, w in terms), 'bad term')
        need(len(set(i for i, w in terms)) == len(terms), 'repeated term')
        u, v = [0]*N, [0]*N
        for k, w in terms:
            for i in range(N):
                u[i] += w*charges[k][i]
                v[i] += w*bonuses[k][i]
        # Bound the weighted sum of losses with all weights in a class
        # replaced by their mean. No division, including in tied cases.
        loads = [(sum(u[i] for i in g), len(g)) for g in classes.values()]
        for group in cols:
            credit = sum(v[i] for i in group)
            need(all(x*len(group) <= credit*y for x, y in loads), 'invalid inequality')
        rules.append([i for i, w in terms])
    # Work backwards from the penultimate swap. Each layer adds one bit
    # in each half, so inclusion is exactly a legal transition.
    paths = [(i,) for i in layers[-1]]
    for layer in reversed(layers[:-1]):
        paths = [(i,) + path for path in paths for i in layer
                 if not states[i] & ~states[path[0]]]
    need(paths and impossible(paths, rules, len(states)), 'uncovered obstruction')
    return len(paths), len(rules), worst


def verify(lines):
    seen = set()
    totals = Counter()
    for line in lines:
        edges, states, rules = json.loads(line)
        paths, clauses, cap = case(edges, states, rules)
        key, count = orbit(edges)
        need(key not in seen, 'duplicate orbit')
        seen.add(key)
        totals.update(classes=1, labeled=count, schedules=paths, states=len(states),
                      inequalities=clauses, classes_with_one_missing=cap)
    expected = sum(comb(comb(N, 2), j)*comb(N-j+N-1, N-1) for j in range(N+1))
    need(totals['labeled'] == expected, 'incomplete pattern cover')
    return dict(totals)


if __name__ == '__main__':
    with lzma.open(sys.argv[1] if len(sys.argv) > 1 else HERE/'proof.jsonl.xz') as f:
        print(json.dumps(verify(f), sort_keys=True))
