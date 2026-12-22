"""Full dictionary and coverage checks for three eight-entry examples."""
from collections import Counter
from itertools import combinations
from pathlib import Path
import json
import sys

from bridge.check import cost_fn, candidates
from seven.coverage import solve as coverage
from tools.record import save

HERE = Path(__file__).resolve().parent
V = 'ABCDE'
E = [''.join(p) for p in combinations(V, 2) if p not in [('A','B'),('C','D')]]
PRIVATE = ['abcd', 'efgh', 'ijkl']
EXAMPLES = [(15, 10, [6,6,6,6,7]), (21, 14, [9]*5), (42, 28, [18]*5, True)]


def need(ok, why):
    if not ok:
        raise ValueError(why)


def expand(name):
    if not name:
        return None
    if name.isdigit():
        return PRIVATE[int(name)-1]
    return ''.join(x*2 for x in name)


def instance(w, h, b, twice=False):
    old = {expand(edge): w for edge in E}
    words = {**old, **dict.fromkeys(PRIVATE, h),
             **{v*2 + s: x for v,s,x in zip(V, ['mn','op','qr','st','uv'], b, strict=True)}}
    if twice:
        for v, suffix, credit in zip(V,['mn','op','qr','st','uv'],b,strict=True):
            need(credit%2==0,'noninteger repeat count')
            del words[v*2+suffix]
            words[v*4]=credit//2
    return words, frozenset(old), frozenset(PRIVATE+[x*2 for x in V])


def component(start, price, pool, extra, limit):
    """Below the proposed peak, even private substrings and empty slots are legal."""
    frontier, inside, outer = [start], {start}, set()
    # Store the boundary as integer masks, not hundreds of thousands of boxes.
    bit = {x: 1<<i for i,x in enumerate(sorted(pool))}
    least_exit = None
    while frontier:
        ds = frontier.pop()
        need(len(ds) > 8 or price(ds) >= price(start), 'unexpected cheaper endpoint')
        for drop in [None, *ds]:
            sub = ds-{drop}
            mask = sum(bit[x] for x in sub)
            for add in [None, *(pool-ds)]:
                nxt = sub if add is None else sub | {add}
                key = mask | bit.get(add, 0)
                if len(nxt) > 8+extra or nxt in inside or key in outer:
                    continue
                bill = price(nxt)
                if bill <= limit:
                    inside.add(nxt)
                    frontier.append(nxt)
                else:
                    outer.add(key)
                    if least_exit is None or bill < least_exit:
                        least_exit = bill
    need(least_exit == limit+1, 'wrong boundary')
    return dict(states=len(inside), outside=len(outer),
                sizes={str(i):n for i,n in Counter(map(len,inside)).items()})


def evaluate(w,h,b,twice=False):
    words, start, target = instance(w,h,b,twice)
    pool = frozenset(candidates(words))
    shared = sorted(p for p in pool if sum(p in word for word in words)>1)
    need(len(pool)==(65 if twice else 80) and shared==[v*2 for v in V], 'unexpected sharing')
    price = cost_fn([s for s,n in words.items() for _ in range(n)])
    need(max(words[x] for x in words.keys()-start) < w, 'private start')
    # Compare all projected terminal boxes by pricing every completion of
    # each shared subset with the most valuable remaining whole words.
    winners = []
    for m in range(6):
        for group in combinations(shared,m):
            g = frozenset(group)
            ranks = sorted(((price(g)-price(g|{x}), x) for x in words), reverse=True)
            winner = g | frozenset(x for _,x in ranks[:8-m])
            if price(winner) < price(start):
                # With the same shared pieces the runner-up may still beat
                # the start even if it loses to this completion.
                gap = ranks[7-m][0]-ranks[8-m][0]
                need(gap >= price(start)-price(winner), 'second projected win')
                winners.append(winner)
    need(winners==[target] and price(target)<price(start), 'unique projected win')
    # All 8 places are occupied in the unique winning projection. A
    # preimage must use one distinct preimage for each of its 8 pieces.
    # Shortening any private whole word costs at least its weight.
    need(min(words[x] for x in target if x not in shared) >= price(start)-price(target),
         'private fragment could still win')
    cov = coverage([(w, V.index(a), V.index(c)) for a,c in E], b+[3*h]*3)
    need(cov['better'] == 1, 'coverage multiplicity')
    steps = [
        'AC/A AE/C CE/E AD/1 DE/D BC/2 BD/B BE/3',
        '/A AC/C AE/1 CE/E AD/2 DE/D BC/3 BD/B BE/',
        '/A /C AE/1 CE/E AD/2 DE/D BC/3 BD/B BE/ AC/'
    ]
    # In the first example include the higher bonus at the first pair.
    if b[-1] != b[0]:
        steps = [row.replace('AE/C CE/E','AE/E CE/C').replace('AC/C AE/1 CE/E','AE/E AC/1 CE/C')
                 for row in steps]
    paths = []
    for q, instructions in enumerate(steps):
        s = start
        prices = [price(s)]
        for move in instructions.split():
            x,y = map(expand, move.split('/'))
            need((not x or x in s) and (not y or y in pool-s), 'illegal swap')
            s = s - {x}
            if y:
                s = s | {y}
            need(len(s)<=8+q, 'overflow')
            prices.append(price(s))
        need(s == target, 'wrong endpoint')
        peak = max(prices)
        need(peak-price(start) == cov['start']-cov['floors'][q], ('peak',q,prices,cov))
        cut = component(start, price, pool, q, peak-1) if q < 2 else None
        paths.append(dict(extra=q, steps=instructions, bills=prices, peak=peak, closed=cut))
    return dict(words=words, stamps=len(pool), shared=shared, old=sorted(start),
                target=sorted(target), start=price(start), end=price(target), paths=paths, coverage=cov)


def run():
    rows = []
    for args in EXAMPLES:
        row = evaluate(*args)
        rows.append(row)
        print(row['start'], row['end'], [s['peak'] for s in row['paths']], row['coverage'],flush=True)
    return rows


if __name__ == '__main__':
    records = run()
    if len(sys.argv)>1:
        save(Path(sys.argv[1]), records)
    else:
        need(records == json.loads((HERE/'examples.json').read_bytes()), 'changed witness')
