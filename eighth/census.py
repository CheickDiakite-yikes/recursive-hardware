"""Exact minimum improvement distance and spare-slot census on the frozen corpus."""
from collections import Counter, deque
from functools import lru_cache
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import signal
import sys
import zlib

from bridge.maps import designs, dump, atomic
from bridge.exact import residual, fragments

HERE = Path(__file__).resolve().parent
CONFIG = json.loads((HERE/'protocol.json').read_bytes())


def blocks():
    data = (HERE.parent/CONFIG['source']).read_bytes()
    if sha256(data).hexdigest() != CONFIG['sha256']:
        raise ValueError('corpus digest')
    for name, cells in designs():
        words = [w for _, w in cells]
        yield name, [(n, k, i, words[i*n:i*n+n])
                     for n in [CONFIG['primary'], *CONFIG['secondary']]
                     for k in CONFIG['slots'] for i in range(len(cells)//n)]


def endpoint(words, counts, shared, k):
    """Nearest strict win. Fix shared fragments and buy best remaining words."""
    if len(words) <= k:
        return None
    cap = {p: sum(c*(3 - residual(w, {p})) for w, c in counts.items()) for p in shared}
    ranked = sorted(shared, key=lambda p: -cap[p])
    radius, goal = k+1, None
    for size in range(1, min(k, len(shared))+1):
        if size >= radius:
            break
        # Individual savings add to an upper bound because pieces used in a
        # segmentation are disjoint. Any s pieces displace at least s words.
        required = 3*sum(counts[w] for w in words[k-size:k])
        if sum(cap[p] for p in ranked[:size]) <= required:
            continue
        for x in combinations(ranked, size):
            if sum(cap[p] for p in x) <= required:
                continue
            reward = {w: residual(w, x)*counts[w] for w in words}
            old = sorted(words[:k], key=lambda w: -reward[w])
            other = sorted(words[k:], key=lambda w: -reward[w])
            total = sum(reward.values())
            base = 3*sum(counts[w] for w in words[k:])
            for r in range(size, min(radius, size+len(other)+1)):
                bought = old[:k-r] + other[:r-size]
                if total - sum(reward[w] for w in bought) < base:
                    radius, goal = r, frozenset(bought).union(x)
                    if radius == size:
                        return goal
                    break
    return goal


def find(start, goal, pool, price, extra):
    """Fast subset path, then a complete reachability search after projection."""
    base = price(start)
    @lru_cache(None)
    def route(cur):
        if len(cur) <= len(start) and price(cur) < base:
            return [cur]
        exits = sorted(cur-goal)
        entries = sorted(goal-cur)
        if len(cur) < len(start)+extra:
            exits = [None]
        for v in entries or [None]:
            for u in exits:
                nxt = (cur - {u}) if u is not None else cur
                if v is not None:
                    nxt = nxt | {v}
                if nxt == cur or price(nxt) > base:
                    continue
                tail = route(nxt)
                if tail:
                    return [cur]+tail
        return None

    quick = route(start)
    route.cache_clear()
    if quick:
        return quick, None
    queue, parent = deque([start]), {start: None}
    while queue:
        cur = queue.popleft()
        for old in [None, *sorted(cur)]:
            part = cur if old is None else cur-{old}
            if len(part) >= len(start)+extra:
                continue
            for added in [None, *pool]:
                nxt = part if added is None else part|{added}
                if nxt in parent or price(nxt) > base:
                    continue
                parent[nxt] = cur
                if len(nxt) <= len(start) and price(nxt) < base:
                    path = []
                    while nxt is not None:
                        path.append(nxt)
                        nxt = parent[nxt]
                    return path[::-1], None
                queue.append(nxt)
    return None, len(parent)


def solve(block, k):
    counts = Counter(block)
    words = sorted(counts, key=lambda w: (-counts[w], w))
    occurrences = Counter(p for w in words for p in fragments(w))
    shared = sorted(p for p, n in occurrences.items() if n > 1)
    start = frozenset(words[:k])
    @lru_cache(30000)
    def price(ds):
        return len(block)+sum(n*residual(w, ds) for w, n in counts.items() if w not in ds)
    def stamps(ds):
        return ' '.join(w.hex() for w in sorted(ds))
    answer = dict(start=price(start), distinct=len(words), shared=len(shared))
    try:
        goal = endpoint(words, counts, shared, k)
        if goal is None:
            return dict(answer, status='optimal')
        answer.update(radius=len(start-goal), target=stamps(goal), final=price(goal))
        if price(goal) >= price(start) or len(goal) != k:
            raise ValueError('invalid target')
        for q in (0, 1):
            steps, count = find(start, goal, words+shared, price, q)
            if steps:
                return dict(answer, status=['zero', 'one'][q],
                            trace=[[price(s), stamps(s)] for s in steps])
            answer['closed'+str(q)] = count
        return dict(answer, status='more')
    except TimeoutError:
        return dict(answer, status='timeout')
    finally:
        price.cache_clear()


def stop(*args):
    raise TimeoutError


def summarize(rows):
    out = {}
    for name, n, k, index, result in rows:
        table = out.setdefault(f'{n}/{k}', {})
        for label in [name, 'total']:
            counts = table.setdefault(label, Counter())
            counts.update(['blocks',result['status']])
            if 'radius' in result:
                counts.update(['r'+str(result['radius'])])
    return out


def run(root, sample=False):
    signal.signal(signal.SIGALRM, stop)
    root.mkdir(exist_ok=True, parents=True)
    signature = sha256((HERE/'protocol.json').read_bytes()+Path(__file__).read_bytes()).hexdigest()
    rows = []
    for name, tasks in blocks():
        dest = root/(name+'.json')
        if sample or not dest.exists():
            results = []
            for n, k, i, block in tasks:
                if sample and i >= 2:
                    continue
                signal.alarm(CONFIG['seconds_per_case'])
                try:
                    row = solve(block, k)
                finally:
                    signal.alarm(0)
                results.append([name, n, k, i, row])
                if row['status'] == 'timeout':
                    print('timeout', name, n, k, i, flush=True)
            if not sample:
                dump(dest, [signature, results])
        else:
            version, results = json.loads(dest.read_bytes())
            if version != signature:
                raise ValueError('stale checkpoint')
        rows.extend(results)
        print(name, len(results), dict(Counter(r[-1]['status'] for r in results)), flush=True)
    totals = summarize(rows)
    print({key: dict(value['total']) for key, value in totals.items()})
    if not sample:
        if len({r[0] for r in rows}) != CONFIG['designs']:
            raise ValueError('incomplete suite')
        dump(root/'summary.json', totals)
        atomic(root/'blocks.zlib', zlib.compress(json.dumps(rows, sort_keys=True,
               separators=(',', ':')).encode(), 9))


if __name__ == '__main__':
    run(Path(sys.argv[1]), '--sample' in sys.argv)
