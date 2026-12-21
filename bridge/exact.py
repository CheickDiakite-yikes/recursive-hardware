"""Exact local-search questions on a weighted block of four-byte words."""
from collections import Counter
from heapq import heappush, heappop
from itertools import combinations


def fragments(w):
    return {w[i:i+n] for n in (2, 3) for i in range(5-n)}


def residual(w, stamps):
    """How many extra presses would buying the whole word save?"""
    if (w[:3] in stamps or w[1:] in stamps or
            (w[:2] in stamps and w[2:] in stamps)):
        return 1
    return 2 if w[:2] in stamps or w[1:3] in stamps or w[2:] in stamps else 3


def path(start, pool, cost):
    """Minimax Dijkstra on one-entry exchanges. Expand a common face once."""
    start = frozenset(start)
    initial = cost(start)
    queue = [(0, 0, start)]
    parent = {start: None}
    faces = set()
    while queue:
        peak, _, cur = heappop(queue)
        if cost(cur) < initial:
            trace = []
            while cur is not None:
                trace.append((cost(cur), sorted(s.hex() for s in cur)))
                cur = parent[cur]
            return peak, trace[::-1]
        for old in sorted(cur):
            face = cur - {old}
            if face in faces:
                continue
            faces.add(face)
            for new in pool:
                if new in cur:
                    continue
                nxt = face | {new}
                if nxt in parent:
                    continue
                # First discovery is optimal: predecessor peak is the least
                # possible, and every visit pays the same cost for nxt.
                parent[nxt] = cur
                heappush(queue, (max(peak, cost(nxt) - initial), len(parent), nxt))
    raise ValueError("missing path")


def solve(block, slots=4):
    if slots < 1 or not block or any(len(w) != 4 for w in block):
        raise ValueError("model")
    counts = Counter(block)
    words = sorted(counts, key=lambda w: (-counts[w], w))
    support = Counter(p for w in words for p in fragments(w))
    shared = sorted(p for p, n in support.items() if n > 1)
    private = words[:slots]
    base = 4*len(block) - 3*sum(counts[w] for w in private)
    best, answer, radius = base, tuple(private), None
    if len(words) > slots:
        for size in range(1, min(slots, len(shared)) + 1):
            for picks in combinations(shared, size):
                stamps = set(picks)
                prizes = [(residual(w, stamps)*counts[w], w) for w in words]
                total = len(block) + sum(p for p, _ in prizes)
                a = sorted(prizes[:slots], reverse=True)
                b = sorted(prizes[slots:], reverse=True)
                free = slots - size
                for keep in range(free, max(-1, free-len(b)-1), -1):
                    chosen = a[:keep] + b[:free-keep]
                    presses = total - sum(p for p, _ in chosen)
                    if presses < base:
                        radius = min(radius or slots, slots-keep)
                    if presses < best:
                        best, answer = presses, picks + tuple(w for _, w in chosen)
    def cost(ds):
        return len(block) + sum(counts[w]*residual(w, ds) for w in words if w not in ds)
    barrier, trace = None, []
    if radius == 1:
        barrier = 0
    elif radius is not None:
        barrier, trace = path(private, words+shared, cost)
    d = max(support.values())
    square = sum(w[:2] == w[2:] for w in words)
    if radius and ((d <= 2 and radius > 2) or (d == 3 and not square and radius > 3)):
        raise ValueError("theorem check")
    if cost(set(answer)) != best:
        raise ValueError("completion")
    return dict(support=d, squares=square, distinct=len(words), start=base,
                optimum=best, radius=radius, barrier=barrier), private, answer, trace


def tie_exit(block, slots=4):
    """Is there a strict one-swap win from *some* best private start?"""
    counts = Counter(block)
    if len(counts) <= slots:
        return False
    threshold = sorted(counts.values(), reverse=True)[slots-1]
    forced = [w for w in counts if counts[w] > threshold]
    tied = [w for w in counts if counts[w] == threshold]
    quota = slots - len(forced)
    base = 3*(sum(counts[w] for w in forced) + threshold*quota)
    for t, freq in Counter(p for w in counts for p in fragments(w)).items():
        if freq < 2:
            continue
        prizes = {w: residual(w, {t}) * v for w, v in counts.items()}
        saving = 3*len(block) - sum(prizes.values())
        eligible = [prizes[w] for w in forced]
        eligible += sorted((prizes[w] for w in tied), reverse=True)[:quota]
        if saving + sum(eligible) - min(eligible) > base:
            return True
    return False
