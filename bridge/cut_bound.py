"""Exact cut and loss bounds for the pinned 320-point graph. See CUT_BOUND.md."""
from fractions import Fraction
from hashlib import sha256
import json
from math import ceil
from pathlib import Path


SOURCE = Path(__file__).with_name('hardened.json')
ORDERED_EDGES = 'db9c68d043cc05006d156d55ee157cada819378334c8fb6fcbfa6383f06a7620'
N = 320
LIMIT = Fraction(14, 5)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned_graph(edges):
    """Orientation and order affect the copy counts, even for the same graph."""
    require(len(edges) == 3*N//2, 'edge count')
    require(all(type(v) is int and 0 <= v < N for e in edges for v in e), 'point')
    require(edges[:N] == [[i, (i+1) % N] for i in range(N)], 'directed cycle')
    require(sorted(v for e in edges[N:] for v in e) == list(range(N)), 'matching')
    compact = json.dumps(edges, separators=(',', ':')).encode()
    require(sha256(compact).hexdigest() == ORDERED_EDGES, 'different ordered edges')
    graph = [[] for _ in range(N)]
    for a, b in edges:
        graph[a].append(b)
        graph[b].append(a)
    return graph


def polynomial(z, degree):
    a, b = 1, 200*z + 21
    for _ in range(1, degree):
        a, b = b, 2*(200*z + 21)*b - 579**2*a
    return b


def residual(graph, degree=50):
    """Sum squared columns of the polynomial, excluding the constant direction."""
    total = 0
    for i in range(len(graph)):
        a = [0]*len(graph)
        a[i] = 1
        b = [200*(a[j]+a[k]+a[l]) + 21*v for v, (j,k,l) in zip(a, graph)]
        for _ in range(1, degree):
            a, b = b, [400*(b[j]+b[k]+b[l]) + 42*v - 579**2*u
                       for u, v, (j,k,l) in zip(a, b, graph)]
        total += sum(v*v for v in b)
    return total - polynomial(3, degree)**2


def cut_floor(x):
    """Five-step walks that cannot immediately reverse an edge. Round up by parity."""
    p5 = LIMIT**5 - 9*LIMIT**3 + 16*LIMIT
    lower = (48 - p5)*x*(N-x)/(80*N)
    cut = ceil(lower)
    return cut + (3*x-cut) % 2


def few_intervals(matching, x):
    """Minimum crossing matching edges for one or two circular runs of x points."""
    n = 2*len(matching)
    require(2 <= x < n, 'interval size')
    masks = [0]*n
    for i, (a, b) in enumerate(matching):
        masks[a] = masks[b] = 1 << i
    prefix = [0]
    for m in masks*2:
        prefix.append(prefix[-1] ^ m)
    best = n
    # The first run is no longer than the second. Zero gap includes one run.
    for length in range(1, x//2+1):
        other = x-length
        for start in range(n):
            end = start+length
            first = prefix[end] ^ prefix[start]
            for t in range(end, end+n-x):
                b = (first ^ prefix[t] ^ prefix[t+other]).bit_count()
                if b < best:
                    best = b
    return best


def charges(edges):
    """Check every placement of the marker for each crossing orientation."""
    degree = [0]*N
    for i, (u, v) in enumerate(edges):
        high, low = 708 + 4*degree[u], 428 + 4*degree[v]
        degree[u] += 1
        degree[v] += 1
        # Point selected alone, or marker selected alone, respectively.
        def penalties(w):
            credit = max(0, 1200 - 2*w)
            return 400-credit, 800-w-credit
        hp, hm = penalties(high)
        lp, lm = penalties(low)
        if i >= N:
            require(min(hp, hm, lp, lm) >= 36, 'matching charge')
        else:
            require(min(hp, lm) >= 28, 'leaving charge')
            require(min(lp, hm) >= 56, 'entering charge')
            require(min(lp+1, hm) >= 57, 'entering charge with discount')
            require(min(hp+lp, hm+lm) >= 72, 'two mismatches')


def verify():
    row, = [r for r in json.loads(SOURCE.read_bytes())['graphs'] if r['vertices'] == N]
    edges = row['edges']
    graph = pinned_graph(edges)
    charges(edges)
    require(0 <= residual(graph) < polynomial(LIMIT, 50)**2, 'spectral certificate')
    # Neither order admits any improvement until more than half the points are held.
    for x in range(1, N//2+1):
        c = cut_floor(x)
        require(28*c > (3*x+c)//2, 'early improvement')
    single_x, prop_x = 160, 136
    require(cut_floor(single_x) == cut_floor(prop_x) == 30, 'cut bound')
    tight = 30
    minimum = [few_intervals(edges[N:], x) for x in (single_x, prop_x)]
    # At most four cycle crossings would force a much larger cut.
    require(min(minimum) > tight, 'few intervals')
    # If there are at least six cycle crossings, add 6 or 6.5 per crossing.
    # Otherwise use the matching alone as a lower bound on all mismatches.
    single = min(36*tight + 6*6, 36*minimum[0]) - 1
    prop = min(36*tight + 13*3 - (3*prop_x+tight)//2,
               36*minimum[1] - (3*prop_x+minimum[1])//2)
    return dict(single_x=single_x, proportional_x=prop_x,
                cut_min=tight, cycle_min_if_tight=6,
                few_intervals_matching_min=minimum,
                single_loss_min=single, proportional_loss_min=prop)


if __name__ == '__main__':
    print(json.dumps(verify(), indent=2))
