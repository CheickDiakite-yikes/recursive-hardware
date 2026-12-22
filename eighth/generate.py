"""Construct positive integer conflicts using exact pivots and a path search."""
from collections import Counter
from math import gcd
from pathlib import Path
import json
import lzma
import sys
from tools.record import save


def matrix(edges, states):
    n = len(edges)
    k = max(max(e) for e in edges) + 1
    rows = []
    for (a, b), count in Counter(edges).items():
        ids = [i for i, e in enumerate(edges) if e == (a,b)]
        rows.append([sum((s >> (n+i) & 1) for i in ids) * (3-(s>>a&1)-(s>>b&1))
                     for s in states] + [0, count])
    for j in range(k):
        rows.append([-(s>>j&1) for s in states] + [1, 0])
    if k < n:
        rows.append([-((s % (1<<n)) >> k).bit_count() for s in states] + [n-k, 0])
    return rows


def witness(matrix, cut):
    """Maximize common bonus coverage with mean row load at most one.

    Each selected state has a nonnegative weight. The final variable is
    the minimum coverage. Bland pivots and exact fraction-free arithmetic.
    """
    ids = [i for i in range(len(matrix[0])-2) if cut >> i & 1]
    t = [[v[i] for i in ids] + v[-2:] for v in matrix] + [[0]*len(ids)+[-1,0]]
    cols = list(range(len(ids)+1))
    rows = list(range(len(cols),len(cols)+len(matrix)))
    den = 1
    for _ in range(1000):
        if t[-1][-1] >= den:
            terms = sorted((ids[j], t[i][-1]) for i, j in enumerate(rows)
                           if j < len(ids) and t[i][-1] > 0)
            div = gcd(*(w for _,w in terms))
            return [[i,w//div] for i,w in terms]
        options = [j for j, x in enumerate(t[-1][:-1]) if x < 0]
        if not options:
            raise ValueError('no certificate')
        c = min(options, key=cols.__getitem__)
        p = None
        for i, a in enumerate(t[:-1]):
            if a[c] <= 0:
                continue
            if p is None or (a[-1]*t[p][c], rows[i]) < (t[p][-1]*a[c], rows[p]):
                p = i
        if p is None:
            raise ValueError('unbounded')
        factor = t[p][c]
        for i, a in enumerate(t):
            if i != p:
                b = a[c]
                if b or factor != den:
                    t[i] = [(x*factor-b*y)//den for x,y in zip(a,t[p])]
                    t[i][c] = -b
        t[p][c] = den
        den = factor
        rows[p], cols[c] = cols[c], rows[p]
    raise ValueError('pivot limit')


def construct(edges, states):
    n = len(edges)
    paths = [(0,0)]
    for level in range(1,n-1):
        paths = [(s,p | (1<<i)) for prev,p in paths for i,s in enumerate(states)
                 if (s>>n).bit_count()==level and s & prev == prev]
    paths = [p for _,p in paths]
    coeff = matrix(edges, states)
    proof = []
    # Inverted indices. Bit j in covers[i] denotes a schedule using state i.
    # Bit j in conflicts[i] denotes a learned inequality using that state.
    covers = [sum(1<<j for j,p in enumerate(paths) if (p>>i)&1) for i in range(len(states))]
    conflicts = [0]*len(states)
    all_paths = (1 << len(paths))-1
    def bits(mask):
        while mask:
            v = mask & -mask
            yield v.bit_length()-1
            mask ^= v

    def visit(bad, good, pending):
        # Conflicts with just one non-bad member force that member good.
        other = ((1<<len(states))-1) ^ bad
        seen = many = 0
        unknown = list(bits(other))
        for i in unknown:
            c = conflicts[i]
            many |= c & seen
            seen |= c
        if seen != (1<<len(proof))-1:
            return
        unique = seen ^ many
        if unique:
            for i in unknown:
                if conflicts[i] & unique:
                    good |= 1<<i
        if not pending:
            # Delete redundant blockers before solving the linear system.
            mask = bad
            for i in bits(mask):
                hits = 0
                for j in bits(mask ^ (1<<i)):
                    hits |= covers[j]
                if hits == all_paths:
                    mask ^= 1<<i
            terms = witness(coeff,mask)
            for i,w in terms:
                conflicts[i] |= 1<<len(proof)
            proof.append(terms)
            return
        choices = min((paths[i] & ~good for i in bits(pending)),key=int.bit_count)
        for i in sorted(bits(choices),key=lambda j: -(covers[j] & pending).bit_count()):
            visit(bad | (1<<i),good,pending & ~covers[i])
            good |= 1<<i
    visit(0,0,all_paths)
    return [edges, states, proof]


def run(root, sample=False):
    folder = root/'records'
    folder.mkdir(parents=True, exist_ok=True)
    files = sorted((root/'hints').glob('????.json'))
    if sample:
        files = sorted(files, key=lambda f: -len(json.loads(f.read_bytes())[1]))[:4] + files[::200]
    elif len(files) != 1143:
        raise ValueError('missing hints')
    lines = []
    total = 0
    for i, f in enumerate(files):
        e, states, cap, _ = json.loads(f.read_bytes())
        dest = folder/f.name
        if not dest.exists():
            save(dest, construct(list(map(tuple,e)),states))
        obj = json.loads(dest.read_bytes())
        if obj[:2] != [e,states]:
            raise ValueError('stale proof')
        total += len(obj[2])
        lines.append(json.dumps(obj,separators=(',',':')))
        if sample or i%100 == 0 or len(obj[2])>1000:
            print(f.name,len(states),len(obj[2]),total,flush=True)
    if not sample:
        tmp = root/'proof.tmp'
        tmp.write_bytes(lzma.compress(('\n'.join(lines)+'\n').encode(),preset=4))
        tmp.replace(root/'proof.jsonl.xz')
        print('total',len(lines),total)


if __name__ == '__main__':
    run(Path(sys.argv[1]), '--sample' in sys.argv)
