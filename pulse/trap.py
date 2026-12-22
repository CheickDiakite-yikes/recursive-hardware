"""Exhaust every four-deletion order, holding the sample fixed on each sweep.

Replay from the repository root with python3 -B -m pulse.trap.
The planted fixture is synthetic. Digit sweeps are exploratory and use
only the four design windows. Nothing here selects the deployed mask.
"""
from collections import Counter, defaultdict, deque
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
from struct import pack

from . import fixed, oracle


def _mask(subset):
    return int.from_bytes(bytes(255 if subset >> i & 1 else 0 for i in range(8)), 'little')


def example():
    """A deliberately selected ten-row counterexample to greedy deletion.

    The first two prototypes are black and white. Each of the other
    eight contains four set bits per byte. Examples use only black and
    white bytes. The nearest of classes 0 and 1 therefore always beats
    or ties the other classes. Ties favor the lower label.
    """
    centers = (0, (1 << 64) - 1) + tuple(
        int.from_bytes(bytes([p])*8, 'little')
        for p in (15, 240, 51, 204, 85, 170, 60, 195))
    values = (59, 36, 221, 243, 27, 166, 109, 200, 227, 174)
    return [(_mask(x), int((x & 99).bit_count() > 2)) for x in values], centers


def landscape(rows, centroids):
    """Choose an endpoint at exactly four bytes. A path always begins at eight."""
    scores = {}
    for size in range(4, 9):
        for mask, correct in fixed.select(rows, centroids, keep=size)['scores']:
            labels = oracle.predictions(rows, centroids, mask)
            if correct != sum(y == row[1] for y, row in zip(labels, rows, strict=True)):
                raise ValueError("packed and direct scores disagree")
            subset = sum(1 << i for i in range(8) if mask >> (8*i) & 1)
            if _mask(subset) != mask or subset in scores or subset.bit_count() != size:
                raise ValueError("invalid mask")
            scores[subset] = correct
    if len(scores) != 163:
        raise ValueError("missing state")

    def trace(order):
        state = 255
        path = [scores[state]]
        for i in order:
            state ^= 1 << i
            path.append(scores[state])
        return state, path

    def record(order):
        endpoint, path = trace(order)
        return dict(deleted=list(order), endpoint=endpoint, correct=path)

    paths = defaultdict(list)
    for order in permutations(range(8), 4):
        end, path = trace(order)
        drawdown = max(max(path[:i+1]) - v for i, v in enumerate(path))
        paths[end].append((min(path), drawdown, order))
    if len(paths) != 70 or any(len(v) != 24 for v in paths.values()):
        raise ValueError("missing order")

    start = scores[255]
    best = max(scores[end] for end in paths)
    goals = sorted(end for end in paths if scores[end] == best)
    routes = [p for end in goals for p in paths[end]]
    highest_floor = max(floor for floor, _, _ in routes)
    best_order = min(routes, key=lambda t: (-t[0], t[1], t[2]))[2]
    floors = {end: max(floor for floor, _, _ in group) for end, group in paths.items()}
    # Size may force a lower final score. Only losses below *both*
    # endpoints are temporary. Compute the best floor separately by goal.
    temporary = {end: min(start, scores[end])-floor for end, floor in floors.items()}
    greedy = fixed.greedy(rows, centroids)
    state = (1 << 64) - 1
    removed = []
    unique = []
    for child in greedy:
        options = oracle.candidates(rows, centroids, state)
        top = max(score for _, score in options)
        choices = [i for i, score in options if score == top]
        byte = choices[0]
        if child != state ^ (255 << (byte*8)):
            raise ValueError("greedy rule disagrees")
        removed.append(byte)
        unique.append(len(choices) == 1)
        state = child

    best_by_size = []
    for size in range(8, 3, -1):
        layer = [m for m in scores if m.bit_count() == size]
        highest = max(scores[m] for m in layer)
        best_by_size.append(dict(retained=size, correct=highest,
                                 states=[m for m in sorted(layer) if scores[m] == highest]))
    return dict(
        examples=len(rows), states=len(scores), orders=sum(map(len, paths.values())),
        best_by_size=best_by_size,
        start_correct=start, best_correct=best, best_endpoints=goals,
        best_orders=len(routes),
        best_orders_at_highest_floor=sum(f == highest_floor for f, _, _ in routes),
        best_orders_never_below_start=sum(f >= start for f, _, _ in routes),
        best_orders_nondecreasing=sum(d == 0 for _, d, _ in routes),
        highest_floor_to_any_best=highest_floor,
        unavoidable_loss_from_start=start-highest_floor,
        unavoidable_temporary_loss=min(temporary[end] for end in goals),
        worst_temporary_loss_for_a_tied_best=max(temporary[end] for end in goals),
        minimum_peak_to_later_drop_to_any_best=min(d for _, d, _ in routes),
        highest_floor_example=record(best_order),
        greedy=dict(**record(removed), unique_at_each_step=unique),
        endpoint_histogram=[list(t) for t in sorted(Counter(scores[end] for end in paths).items())],
        endpoint_temporary_loss_histogram=[list(t) for t in sorted(Counter(temporary.values()).items())],
        state_scores=[list(t) for t in sorted(scores.items())])


def _paths(state, end):
    """Every ordered partition of the bits to delete. A batch has no inner order."""
    if state == end:
        yield (state,)
        return
    left = state ^ end
    batch = left
    while batch:
        for suffix in _paths(state ^ batch, end):
            yield (state,) + suffix
        batch = (batch - 1) & left


def _losses(tables, end):
    thresholds = [min(t[255], t[end]) for t in tables]
    losses = {m: max(0, max(f - t[m] for f, t in zip(thresholds, tables, strict=True)))
              for m in tables[0]}
    return thresholds, losses


def _batches(tables, end):
    """Exact limits for one shared mask sequence serving all windows."""
    _, losses = _losses(tables, end)
    routes = []
    for path in _paths(255, end):
        width = max((u ^ v).bit_count() for u, v in zip(path, path[1:]))
        routes.append((width, max(losses[m] for m in path), path))
    report = []
    for cap, count in enumerate((24, 66, 74, 75), 1):
        trials = [(cost, len(path), path) for width, cost, path in routes if width <= cap]
        if len(trials) != count:
            raise ValueError("wrong number of ordered batches")
        minimum, _, witness = min(trials)
        report.append(dict(cap=cap, orders=count, safe=sum(c == 0 for c, _, _ in trials),
                           minimum_peak=minimum, attaining=sum(c == minimum for c, _, _ in trials),
                           witness=list(witness)))
    return report


def _step(before, after):
    # Delete one, optionally reinsert a previously absent byte in the same action.
    return (before & ~after).bit_count() == 1 and (after & ~before).bit_count() <= 1


def _swaps(tables, end):
    """Allow exchanges among equally sized masks. Count shortest routes only."""
    thresholds, losses = _losses(tables, end)
    predecessors = [dict(state=m, correct=[t[m] for t in tables], peak=losses[m])
                    for m in sorted(losses) if _step(m, end)]
    if len(predecessors) != 20:
        raise ValueError("missing final edge")
    # Exchanges create cycles. Find the smallest peak allowing reachability.
    edges = {u: [v for v in losses if _step(u, v)] for u in losses}
    for bound in sorted(set(losses.values())):
        q = deque([255])
        distance = {255: 0}
        count = Counter({255: 1})
        while q:
            u = q.popleft()
            for v in edges[u]:
                if losses[v] > bound:
                    continue
                if v not in distance:
                    distance[v] = distance[u]+1
                    q.append(v)
                if distance[u]+1 == distance[v]:
                    count[v] += count[u]
        if end in distance:
            return dict(thresholds=thresholds, minimum_peak=bound,
                        shortest_length_at_minimum=distance[end],
                        shortest_orders_at_minimum=count[end], predecessors=predecessors)
    raise ValueError("unreachable four-byte endpoint")


def joint(pooled, windows):
    """Post hoc sensitivity. Preserve the weaker endpoint separately in each window."""
    tables = [dict(w['state_scores']) for w in windows]
    total = {m: sum(t[m] for t in tables) for m in tables[0]}
    if total != dict(pooled['state_scores']):
        raise ValueError("window scores do not add to pooled scores")
    all_targets = {m: _batches(tables, m) for m in sorted(total) if m.bit_count() == 4}
    by_cap = []
    for i in range(4):
        groups = [v[i] for v in all_targets.values()]
        by_cap.append(dict(cap=i+1, orders=sum(g['orders'] for g in groups),
                           safe=sum(g['safe'] for g in groups),
                           blocked_targets=[m for m, v in all_targets.items() if v[i]['minimum_peak']]))
    target = windows[-1]['best_endpoints'][0]
    control = pooled['best_endpoints'][0]
    return dict(
        scope="Post hoc. A single order on all development windows. No hardware or held-out result.",
        metric="Largest deficit below any window's weaker endpoint score at any visited state.",
        all_targets=by_cap,
        pooled_best=dict(endpoint=control, batches=all_targets[control]),
        last_window_best=dict(endpoint=target, batches=all_targets[target],
                              exchanges=_swaps(tables, target)))


def audit():
    from .data_model import model
    from .split import partition

    windows = partition()[0]
    if [len(w) for w in windows] != [128]*4:
        raise ValueError("expected four development windows")
    digests = [sha256(b''.join(pack('<QB', x, y) for x, y in w)).hexdigest() for w in windows]
    if digests != json.loads(Path(__file__).with_name('lock.json').read_bytes())['split'][:4]:
        raise ValueError("development windows changed")
    centers = model()
    pooled = landscape(sum(windows, []), centers)
    individual = [landscape(w, centers) for w in windows]
    return dict(
        scope="Exploratory. Each sweep scores the same rows at every state. Windows overlap the pool.",
        encoding="A set bit i in an 8-bit endpoint or state retains byte i, byte 0 least significant.",
        units="Correct examples. Temporary loss is the dip below the lower endpoint score.",
        development_sha256=digests,
        synthetic=landscape(*example()),
        pooled=pooled, windows=individual, joint=joint(pooled, individual))


if __name__ == '__main__':
    print(json.dumps(audit(), sort_keys=True, separators=(',', ':')))
