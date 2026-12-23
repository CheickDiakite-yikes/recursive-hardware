"""Recheck the two finite examples in bridge/HARD.md with integer arithmetic.

The certificate supplies the oriented edges in order. A repeated edge gets its
own marker. The proof explains why the local inequalities cover all detours.
The numbers below bound the loss from below. No optimal path is asserted.
"""
from collections import defaultdict
from itertools import combinations
import json
from pathlib import Path


SOURCE = Path(__file__).resolve().parents[1] / 'bridge/hardened.json'
N = 320


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def adjacency(edges):
    require(len(edges) == 3*N//2, 'edge count')
    graph = [[] for _ in range(N)]
    for a, b in edges:
        require(all(type(v) is int and 0 <= v < N for v in (a, b)), 'vertex')
        require(a != b, 'loop')
        graph[a].append(b)
        graph[b].append(a)
    require(all(len(row) == 3 for row in graph), 'degree')
    reached = {0}
    queue = [0]
    for v in queue:
        for u in graph[v]:
            if u not in reached:
                reached.add(u)
                queue.append(u)
    require(len(reached) == N, 'disconnected')
    return graph


def trace_check(graph, walk):
    # Count returns to each source after 256 individual steps, independently
    # of the original half-length, squared-column computation.
    require(walk['power'] == 256 and walk['passes'] is True, 'walk parameters')
    trace = 0
    for source in range(N):
        v = [0] * N
        v[source] = 1
        for _ in range(256):
            v = [v[a] + v[b] + v[c] for a, b, c in graph]
        trace += v[source]
    require(type(walk['trace']) is int and trace == walk['trace'], 'walk trace')
    # The principal eigenvalue of the connected cubic graph is 3. Each
    # remaining eigenvalue contributes a nonnegative term to this even power.
    require(0 <= (trace - 3**256) * 25**256 < 71**256, 'spectral bound')


def presses(word, box):
    """Try all eight partitions of the four letters, including singletons."""
    for cuts in range(4):
        for middle in combinations((1, 2, 3), cuts):
            ends = (0, *middle, 4)
            if all(j-i == 1 or word[i:j] in box for i, j in zip(ends, ends[1:])):
                return cuts + 1
    raise ValueError('missing literal printing')


def prices(edges, proportional):
    # The position of an incidence in its vertex's edge list fixes its price.
    local = [[] for _ in range(N)]
    primary = {}
    for j, (a, b) in enumerate(edges, N):
        local[a].append(j)
        local[b].append(j)
        high = 708 + 4*local[a].index(j)
        low = 428 + 4*local[b].index(j)
        discount = int(proportional or j == N)
        square = 1600 - high - low - discount
        require(708 <= high <= 716 and 428 <= low <= 436 and
                447 <= square <= 464, 'copy counts')
        primary[a, a, j, j] = high
        primary[b, b, j, j] = low
        primary[j, j, j, j] = square
        # The best use of a released slot is a spare worth 1,200. With only
        # one end present a released word needs two more presses per copy.
        for w in (high, low):
            credit = max(0, 1200 - 2*w)
            require(min(400, 800-w) - credit >= 28, 'crossing charge')
        require(800-high + 800-low + 1200-square == 1200+discount, 'marker credit')
    spare = {tuple(range(i, i+4)): 400 for i in range(10*N, 18*N, 4)}
    return primary, spare


def bills(primary, spare):
    support = defaultdict(set)
    words = primary | spare
    for word in words:
        for i, j in combinations(range(5), 2):
            if j-i >= 2:
                support[word[i:j]].add(word)
    shared = {stamp for stamp, uses in support.items() if len(uses) > 1}
    require(shared == {(i, i) for i in range(5*N//2)}, 'shared stamps')
    comparisons = 0
    for stamp in shared:
        group = support[stamp]
        require(len(group) == 3, 'pair support')
        # Every nonempty subset could still be uncovered. Even the best
        # shared piece must lose strictly to buying a whole word somewhere.
        saves = {w: words[w]*(4-presses(w, {stamp})) for w in group}
        for size in (1, 2, 3):
            for remaining in combinations(group, size):
                require(sum(saves[w] for w in remaining) <
                        3*max(words[w] for w in remaining), 'greedy tie or loss')
                comparisons += 1
    goal = shared | set(spare)
    require(len(primary) == len(goal) == 1440 and not goal.intersection(primary),
            'slot counts')
    require(min(primary.values()) > max(spare.values()), 'initial whole words')
    def cost(box):
        return sum(w * presses(word, box) for word, w in words.items())
    return dict(k=len(goal), start=cost(primary), goal=cost(goal),
                local_comparisons=comparisons)


def loss_bounds():
    # For x selected vertices, the spectral bound forces at least
    # (3-71/25)x(N-x)/N crossing edges. Each forces a crossing incidence.
    # If y marker stamps are held, 2y <= 3x+c and c has the parity of 3x.
    # Gain is at most y-28c for the proportional case. With x=0 this is
    # nonpositive. For larger x it suffices to check the smallest possible c.
    for x in range(1, N//2+1):
        c = (4*x*(N-x) + 25*N-1) // (25*N)
        c += (3*x-c) % 2
        loss = 28*c - (3*x+c)//2
        require(loss > 0, 'possible improvement before halfway')
    # Any improvement must cross x=N/2 by single swaps. The single-discount
    # version gains at most 1-28c, and connectivity excludes any nonempty
    # proper selection of the shared pieces from improving.
    return dict(crossings_min=c, peak_loss_min=28*c-1, proportional_loss_min=loss)


def verify(data=None):
    if data is None:
        data = json.loads(SOURCE.read_bytes())
    graph, = [g for g in data['graphs'] if g['vertices'] == N]
    edges = graph['edges']
    neighbors = adjacency(edges)
    single = bills(*prices(edges, False))
    proportional = bills(*prices(edges, True))
    for label, result in [('single', single), ('proportional', proportional)]:
        require(result == graph[label], label + ' accounting')
    trace_check(neighbors, data['walk'])
    return dict(**single, proportional_start=proportional['start'],
                proportional_goal=proportional['goal'], **loss_bounds())


if __name__ == '__main__':
    print(json.dumps(verify(), indent=2))
