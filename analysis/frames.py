"""Exploratory final-frame comparison on the published EPFL cases.

Each codec knows n and k and may send a raw block. This is post hoc.
No staged writes or performance model. See FRAMES.md for the boundary.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import zlib

from bridge.exact import fragments
from eighth.ties import inputs

ROOT = Path(__file__).resolve().parents[1]
WIDTH = {"whole": 4, "half": 2, "byte": 1}
FORMATS = (*WIDTH, "nine", "tagged")
# Prefixes are part of the transmitted block. The last two assignments
# deliberately test the sensitivity to where one extra option is added.
MENUS = {
    "mixed": {"raw": "0", "whole": "10", "tagged": "11"},
    "aligned": {"raw": "0", "whole": "10", "half": "11"},
    "simple": {"raw": "00", "whole": "01", "half": "10", "byte": "11"},
    "split_byte": {"raw": "00", "whole": "01", "half": "10", "byte": "110", "tagged": "111"},
    "split_raw": {"raw": "000", "whole": "01", "half": "10", "byte": "11", "tagged": "001"},
}


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def price(word, parts):
    """Tagged price before buying a whole word, by possible disjoint cuts."""
    if word[:2] in parts and word[2:] in parts:
        return 8
    if word[:3] in parts or word[1:] in parts:
        return 13
    if word[:2] in parts or word[1:3] in parts or word[2:] in parts:
        return 22
    return 36


def optimize(block, k):
    """Minimize 4-bit hits plus 9-bit literals. The fixed table is extra."""
    counts = Counter(block)
    words = sorted(counts)
    k = min(len(words), k)
    support = Counter(p for w in words for p in fragments(w))
    gain = {p: sum(c * (36 - price(w, {p})) for w, c in counts.items())
            for p, n in support.items() if n > 1}
    ranked = sorted(gain, key=lambda p: (-gain[p], p))
    best = (36 * len(block) + 1, ())

    def visit(pieces, start):
        nonlocal best
        free = k - len(pieces)
        prizes = sorted(((price(w, pieces) - 4) * counts[w], w) for w in words)
        saved = [v for v, w in reversed(prizes)][:free]
        gross = 4 * len(block) + sum(v for v, w in prizes)
        cost = gross - sum(saved)
        if cost < best[0]:
            best = cost, pieces + tuple(w for v, w in prizes[len(words)-free:])
        if free:
            for j in range(start, len(ranked)):
                # Replacing every future reference with literal bytes bounds
                # its marginal benefit, even when a pair is used twice.
                credits = saved + [gain[p] for p in ranked[j:j+free]]
                if gross - sum(sorted(credits, reverse=True)[:free]) >= best[0]:
                    break
                visit(pieces + (ranked[j],), j+1)

    visit((), 0)
    return best


def binary(word):
    return ''.join(f'{x:08b}' for x in word)


def units(block, width):
    return [w[i:i+width] for w in block for i in range(0, 4, width)]


def encode(block, k, mode, table):
    """Emit an actual bit string. Pad and charge every fixed table slot."""
    require(mode in FORMATS and 1 <= k <= 8 and len(table) <= k, 'frame parameters')
    require(len(set(table)) == len(table) and all(len(w) == 4 for w in block), 'words')
    require(all((len(w) == WIDTH[mode] if mode in WIDTH else 2 <= len(w) <= 4) for w in table),
            'table')
    raw = '0' + binary(b''.join(block))
    lookup = {w: i for i, w in enumerate(table)}
    if mode in WIDTH:
        header = binary(b''.join(table)).ljust(8 * WIDTH[mode] * k, '0')
        items = units(block, WIDTH[mode])
    else:
        header = ''.join(f'{len(w)-2:02b}' + binary(w.ljust(4, b'\0')) for w in table)
        header = header.ljust(34 * k, '0')
        items = block

    def spell(w):
        if mode in WIDTH:
            return f'1{lookup[w]:03b}' if w in lookup else '0' + binary(w)
        # Independent shortest-path calculation over byte positions.
        paths = ['']
        for j in range(1, 5):
            choices = [paths[-1] + f'0{w[j-1]:08b}']
            for i in range(j-1):
                idx = lookup.get(w[i:j])
                if idx is not None:
                    token = f'{256+idx:09b}' if mode == 'nine' else f'1{idx:03b}'
                    choices.append(paths[i] + token)
            paths.append(min(choices, key=len))
        return paths[-1]

    codes = {w: spell(w) for w in set(items)}
    packed = '1' + header + ''.join(codes[w] for w in items)
    return min(raw, packed, key=len), packed


def decode(frame, n, k, mode):
    require(mode in FORMATS and 1 <= k <= 8 and set(frame) <= {'0', '1'}, 'frame')
    pos = 0

    def read(width):
        nonlocal pos
        pos += width
        require(pos <= len(frame), 'truncated')
        return int(frame[pos-width:pos], 2)

    def word(width=4):
        return read(8 * width).to_bytes(width, 'big')

    if read(1) == 0:
        result = [word() for _ in range(n)]
    else:
        table = []
        for _ in range(k):
            length = WIDTH[mode] if mode in WIDTH else 2 + read(2)
            w = word(WIDTH.get(mode, 4))
            require(length <= 4 and not any(w[length:]), 'table record')
            table.append(w[:length])
        result = []
        for _ in range(n):
            w = b''
            while len(w) < 4:
                if read(1):
                    index = read(8 if mode == 'nine' else 3)
                    require(index < k, 'index')
                    w += table[index]
                else:
                    w += word(WIDTH.get(mode, 1))
            require(len(w) == 4, 'word boundary')
            result.append(w)
    require(pos == len(frame), 'trailing bits')
    return result


def unpack(frame, n, k, menu):
    matches = [(fmt, prefix) for fmt, prefix in menu.items() if frame.startswith(prefix)]
    require(len(matches) == 1, 'ambiguous or missing prefix')
    fmt, prefix = matches[0]
    content = frame[len(prefix):]
    if fmt == 'raw':
        return decode('0' + content, n, k, 'whole')
    return decode('1' + content, n, k, fmt)


def compare(key, block, start, goal):
    name, n, k, i = key
    tables, costs = {}, {}
    for fmt, width in WIDTH.items():
        counts = Counter(units(block, width))
        tables[fmt] = sorted(counts, key=lambda w: (-counts[w], w))[:k]
        hits = sum(counts[w] for w in tables[fmt])
        costs[fmt] = 8*width*k + 4*hits + (1 + 8*width)*(4*n//width - hits)
        if fmt == 'whole':
            require(start['start'] == 4*n - 3*hits, key)
    tables['nine'] = [bytes.fromhex(s) for s in goal['target'].split()]
    minimum, tables['tagged'] = optimize(block, k)
    costs.update(nine=34*k + 9*goal['price'], tagged=34*k + minimum)
    result = {}
    payload = {'raw': binary(b''.join(block))}
    for fmt, cost in costs.items():
        chosen, packed = encode(block, k, fmt, tables[fmt])
        require(len(packed) == 1+cost and len(chosen) == 1+min(32*n, cost), (key, fmt))
        for frame in {chosen, packed}:
            require(decode(frame, n, k, fmt) == block, (key, fmt, 'decode'))
        result[fmt] = len(chosen)
        payload[fmt] = packed[1:]
    for label, menu in MENUS.items():
        sent = min((prefix + payload[fmt] for fmt, prefix in menu.items()), key=len)
        require(unpack(sent, n, k, menu) == block, (key, label, 'switch'))
        result[label] = len(sent)
    # Optimistic bound only. An external oracle supplies the fifth mode
    # at the same two-bit cost. No fifth two-bit code exists.
    result['oracle'] = min(result['simple'], 2 + costs['tagged'])
    return result


def run(rows=False):
    hashes = json.loads((ROOT/'eighth/receipts/hashes.json').read_bytes())

    def load(name):
        data = (ROOT/name).read_bytes()
        require(sha256(data).hexdigest() == hashes[name], name)
        return json.loads(zlib.decompress(data))

    groups = {}
    rare = []
    starts, goals = load('eighth/blocks.zlib'), load('eighth/optima.zlib')
    for (key, block), before, after in zip(inputs(), starts, goals, strict=True):
        require(key == before[:-1] == after[:-1], 'mismatched block')
        bits = compare(key, block, before[-1], after[-1])
        status = before[-1]['status']
        if rows:
            print(json.dumps([*key, status, bits]))
        if status == 'one':
            rare.append([*key, bits])
        for group in ('all', f'{key[1]}/{key[2]}', status):
            c = groups.setdefault(group, Counter())
            c['cases'] += 1
            c.update(bits)
            for mode, ref in [('nine', 'whole'), ('tagged', 'whole'), ('mixed', 'aligned'),
                              ('split_byte', 'simple'), ('split_raw', 'simple'), ('oracle', 'simple')]:
                delta = bits[mode] - bits[ref]
                sign = 'smaller' if delta < 0 else 'larger' if delta > 0 else 'tie'
                c[mode + '_' + sign] += 1
                c[mode + '_saved_on_wins'] += max(0, -delta)
            for mode in MENUS:
                c[mode + '_bytes'] += (bits[mode] + 7) // 8
    require(groups['all']['cases'] == 12616 and len(rare) == 16, 'incomplete census')
    return {'bits': groups, 'spare_cases': rare}


if __name__ == '__main__':
    require(sys.argv[1:] in ([], ['--rows']), 'usage: python3 -B -m analysis.frames [--rows]')
    report = run(len(sys.argv) > 1)
    if len(sys.argv) == 1:
        print(json.dumps(report, sort_keys=True, indent=2))
