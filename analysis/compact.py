"""Sensitivity to packing the dictionary and choosing its size per block."""
from collections import Counter
import json
import sys

from bridge.exact import fragments
from .frames import WIDTH, binary, inputs, load, require, units


def fee(p):
    return 2 + 8*len(p)


def cost(w, parts, hit):
    if w[:2] in parts and w[2:] in parts:
        return 2*hit
    if w[:3] in parts or w[1:] in parts:
        return hit + 9
    if w[:2] in parts or w[1:3] in parts or w[2:] in parts:
        return hit + 18
    return 36


def select(block, k):
    """Search the packed fragment format. Includes fees and variable index width.

    An empty tuple is the option to send raw at 32 bits per word before
    the outer header. Every nonempty table pays three bits for its count.
    """
    counts = Counter(block)
    support = Counter(p for w in counts for p in fragments(w))
    best = (32*len(block), ())
    # A solution using fewer entries than the width implies is overcharged.
    # It is considered at its true width in an earlier pass.
    for width in range((k-1).bit_length()+1):
        hit = 1 + width
        limit = min(k, 1 << width)
        private = {}
        for w, c in counts.items():
            private[w] = sorted(p for p in fragments(w) if support[p] == 1 and
                                c*(36 - cost(w, {p}, hit)) > fee(p))
        gain = {p: sum(c*(36 - cost(w, {p}, hit)) for w, c in counts.items()) - fee(p)
                for p, z in support.items() if z > 1}
        ranked = sorted((p for p in gain if gain[p] > 0), key=lambda p: (-gain[p], p))

        def visit(parts, start):
            nonlocal best
            free = limit - len(parts)
            gross = 3 + sum(map(fee, parts))
            options = []
            for w, c in counts.items():
                base = c*cost(w, parts, hit)
                gross += base
                if free:
                    # Two private entries cost >=36 bits. Replacing both
                    # by the whole word at 34 bits frees a place and wins.
                    local = (c*hit + fee(w), w)
                    for p in private[w]:
                        local = min(local, (c*cost(w, parts + (p,), hit) + fee(p), p))
                    if base > local[0]:
                        options.append((base - local[0], local[1]))
            options.sort(reverse=True)
            top = options[:free]
            value = gross - sum(v for v, p in top)
            if value < best[0]:
                best = value, parts + tuple(p for v, p in top)
            if free:
                for j in range(start, len(ranked)):
                    # Replace all future shared references by literals and
                    # remove their table records. Each can save at most gain.
                    credits = [v for v, p in top] + [gain[p] for p in ranked[j:j+free]]
                    if gross - sum(sorted(credits, reverse=True)[:free]) >= best[0]:
                        break
                    visit(parts + (ranked[j],), j+1)

        visit((), 0)
    return best


def pack(block, fmt, table):
    require(1 <= len(table) <= 8 and len(table) == len(set(table)), 'count')
    width = (len(table)-1).bit_length()
    header = f'{len(table)-1:03b}'
    code = {w: '1' + (f'{i:0{width}b}' if width else '') for i, w in enumerate(table)}
    if fmt in WIDTH:
        header += binary(b''.join(table))
        return header + ''.join(code.get(x, '0'+binary(x)) for x in units(block, WIDTH[fmt]))
    require(fmt == 'tagged' and all(2 <= len(p) <= 4 for p in table), 'codec')
    header += ''.join(f'{len(p)-2:02b}' + binary(p) for p in table)
    codes = {}
    for w in set(block):
        paths = ['']
        for j in range(1, 5):
            choices = [paths[-1] + f'0{w[j-1]:08b}']
            choices.extend(paths[i] + code[w[i:j]] for i in range(j-1) if w[i:j] in code)
            paths.append(min(choices, key=len))
        codes[w] = paths[-1]
    return header + ''.join(codes[w] for w in block)


def unpack(frame, n, k, extended):
    pos = 0

    def read(bits):
        nonlocal pos
        pos += bits
        require(pos <= len(frame), 'truncated')
        return int(frame[pos-bits:pos], 2) if bits else 0

    def data(length):
        return read(8*length).to_bytes(length, 'big')

    mode = read(2)
    if not mode and extended and read(1):
        mode = 4
    if mode == 0:
        out = [data(4) for _ in range(n)]
    else:
        size = read(3)+1
        require(size <= k, 'capacity')
        length = (0, 4, 2, 1, 0)[mode]
        table = []
        for _ in range(size):
            width = length or 2+read(2)
            require(width <= 4, 'bad entry')
            table.append(data(width))
        out = []
        for _ in range(n):
            w = b''
            while len(w) < 4:
                if read(1):
                    j = read((size-1).bit_length())
                    require(j < size, 'bad index')
                    w += table[j]
                else:
                    w += data(length or 1)
            require(len(w) == 4, 'overflow')
            out.append(w)
    require(pos == len(frame), 'trailing bits')
    return out


def compare(block, k):
    raw = binary(b''.join(block))
    choices = []
    for fmt, prefix in [('whole', '01'), ('half', '10'), ('byte', '11')]:
        width = WIDTH[fmt]
        counts = Counter(units(block, width))
        ranked = sorted(counts, key=lambda w: (-counts[w], w))[:k]
        lengths = []
        hits = 0
        for j, w in enumerate(ranked, 1):
            hits += counts[w]
            lengths.append((3 + 8*j*width + hits*(1+(j-1).bit_length()) +
                            (4*len(block)//width - hits)*(1+8*width), j))
        size, count = min(lengths)
        payload = pack(block, fmt, ranked[:count])
        require(len(payload) == size, fmt)
        choices.append(prefix + payload)
    control = min(['00' + raw, *choices], key=len)
    extra = ['000' + raw]
    price, table = select(block, k)
    if table:
        payload = pack(block, 'tagged', table)
        require(len(payload) == price, 'packed optimum')
        extra.append('001' + payload)
    for frame in choices + extra:
        require(unpack(frame, len(block), k, True) == block, 'packed round trip')
    require(unpack(control, len(block), k, False) == block, 'control round trip')
    return len(control), len(min(extra + choices, key=len))


def run(rows=False):
    groups = {}
    for (key, block), row in zip(inputs(), load('eighth/blocks.zlib'), strict=True):
        require(key == row[:-1], 'case id')
        simple, extended = compare(block, key[2])
        if rows:
            print(json.dumps([*key, row[-1]['status'], simple, extended]))
        for label in ('all', f'{key[1]}/{key[2]}', row[-1]['status']):
            c = groups.setdefault(label, Counter())
            c.update(cases=1, simple=simple, extended=extended, smaller=int(extended < simple),
                     larger=int(extended > simple), tie=int(extended == simple),
                     simple_bytes=(simple+7)//8, extended_bytes=(extended+7)//8)
    require(groups['all']['cases'] == 12616 and groups['one']['cases'] == 16, 'count')
    return groups


if __name__ == '__main__':
    require(sys.argv[1:] in ([], ['--rows']), 'usage: python3 -B -m analysis.compact [--rows]')
    report = run(len(sys.argv) > 1)
    if len(sys.argv) == 1:
        print(json.dumps(report, sort_keys=True, indent=2))
