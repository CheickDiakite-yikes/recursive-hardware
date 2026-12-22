"""Follow-up on the original frozen blocks. Require a globally best destination."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import signal
import sys
import zlib
from bridge.exact import fragments, residual
from bridge.maps import dump, atomic
from .census import blocks, stop, HERE


def optimum(block, k):
    counts = Counter(block)
    words = sorted(counts, key=lambda w: (-counts[w], w))
    start = frozenset(words[:k])
    best = (len(block)+3*sum(counts[w] for w in words[k:]), 0, start)
    if len(words) <= k:
        return best
    freq = Counter(p for w in words for p in fragments(w))
    gains = {p: sum(c*(3-residual(w,{p})) for w,c in counts.items()) for p,z in freq.items() if z>1}
    ranked = sorted(gains, key=lambda p: (-gains[p],p))

    def visit(chosen, index):
        nonlocal best
        free = k-len(chosen)
        reward = {w: residual(w,chosen)*counts[w] for w in words}
        # For equal prize, taking a starting word first minimizes changes.
        prizes = sorted(words,key=lambda w: -reward[w])
        box = frozenset(prizes[:free]).union(chosen)
        value = len(block)+sum(reward[w] for w in prizes[free:])
        if (value,len(start-box)) < best[:2]:
            best = (value,len(start-box),box)
        if not free:
            return
        gross = len(block)+sum(reward.values())
        # A future whole word saves at most today's prize. A future shared
        # stamp saves at most its own stand-alone saving. Delete its uses
        # from any parsing and spell the corresponding positions literally.
        remaining = [reward[w] for w in prizes[:free]]
        for j in range(index,len(ranked)):
            top = remaining + [gains[p] for p in ranked[j:j+free]]
            bound = gross-sum(sorted(top,reverse=True)[:free])
            if bound > best[0] or (bound == best[0] and len(chosen)+1 >= best[1]):
                break
            visit(chosen+(ranked[j],),j+1)
    visit((),0)
    return best


def route(block,k,target,q):
    counts = Counter(block)
    start = frozenset(sorted(counts,key=lambda w:(-counts[w],w))[:k])
    def price(ds):
        return len(block)+sum(c*residual(w,ds) for w,c in counts.items() if w not in ds)
    ceiling = price(start)
    @lru_cache(None)
    def walk(ds):
        if ds == target:
            return [ds]
        leaving = [None] if len(ds)<k+q and target-ds else sorted(ds-target)
        incoming = sorted(target-ds) or [None]
        moves = [(ds-{u}) | ({v} if v else set()) for u in leaving for v in incoming]
        for nxt in sorted(moves,key=price):
            if price(nxt) <= ceiling:
                rest = walk(nxt)
                if rest:
                    return [ds]+rest
        return None
    path = walk(start)
    walk.cache_clear()
    if path:
        return [[price(ds),' '.join(x.hex() for x in sorted(ds))] for ds in path]


def solve(block,k):
    row = {}
    try:
        price,r,target = optimum(block,k)
        row.update(price=price, distance=r, target=' '.join(x.hex() for x in sorted(target)))
        if r >= 7:
            for q in (0,1):
                trace = route(block,k,target,q)
                if trace:
                    return dict(row,status='path',extra=q,trace=trace)
            return dict(row,status='unresolved')
        return dict(row,status='covered')
    except TimeoutError:
        return dict(row,status='timeout')


def summarize(rows):
    table = {}
    for name,n,k,i,row in rows:
        for label in (name,'total'):
            ct = table.setdefault(f'{n}/{k}',{}).setdefault(label,Counter())
            ct['cases'] += 1
            ct[row['status']] += 1
            if 'distance' in row:
                ct[str(row['distance'])] += 1
            if 'extra' in row:
                ct['path'+str(row['extra'])] += 1
    return table


def run(root, sample):
    root.mkdir(exist_ok=True,parents=True)
    signal.signal(signal.SIGALRM,stop)
    sha = sha256(Path(__file__).read_bytes()+(HERE/'protocol.json').read_bytes()).hexdigest()
    rows = []
    for name,tasks in blocks():
        dest = root/('optimum-'+name+'.json')
        if not sample and dest.exists():
            old,part = json.loads(dest.read_bytes())
            if sha != old:
                raise ValueError('wrong version')
        else:
            part = []
            for n,k,i,block in tasks:
                if sample and i>2:
                    continue
                signal.alarm(20)
                try:
                    row = solve(block,k)
                finally:
                    signal.alarm(0)
                part.append([name,n,k,i,row])
            if not sample:
                dump(dest,[sha,part])
        rows.extend(part)
        print(name,len(part),Counter(r[-1].get('distance') for r in part),flush=True)
    result = summarize(rows)
    if not sample:
        dump(root/'optima.json',result)
        atomic(root/'optima.zlib',zlib.compress(json.dumps(rows,sort_keys=True,
               separators=(',',':')).encode(),9))
    print({k: dict(row['total']) for k,row in result.items()})


if __name__ == '__main__':
    run(Path(sys.argv[1]), '--sample' in sys.argv)
