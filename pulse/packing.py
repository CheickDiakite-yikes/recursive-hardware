"""Replay the earlier compact dictionaries on the standalone LUT4 INITs."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile
import zlib

from analysis import compact
from analysis.frames import WIDTH, binary, require, units


PINS = {
    'direct': '7c58a43581a1fbf86a7f416d16ba98a2808f8453d4fd8e0ee852d19bc0e9574c',
    'reduced': '2818a903bfe8ea8ef2fdcb0600259ee9d0fec17d44eae3ff14adb2df8854c062',
}


def extract(net):
    out = bytearray()
    cells = net['modules']['classifier']['cells']
    for name, cell in sorted(cells.items()):
        if cell['type'] == 'LUT4':
            bits = cell['parameters']['INIT']
            require(type(bits) is str and len(bits) == 16 and set(bits) <= {'0', '1'}, name)
            out.extend(int(bits, 2).to_bytes(2, 'little'))
    require(out, 'no LUT4 cells')
    return bytes(out)


def _pad(bits):
    padded = bits + '0' * (-len(bits) % 8)
    return int(padded, 2).to_bytes(len(padded)//8, 'big')


def _frame(block, k, extended):
    # Try every aligned dictionary size and the earlier packed fragment search.
    choices = [('000' if extended else '00') + binary(b''.join(block))]
    for fmt, prefix in [('whole', '01'), ('half', '10'), ('byte', '11')]:
        counts = Counter(units(block, WIDTH[fmt]))
        ranked = sorted(counts, key=lambda w: (-counts[w], w))[:k]
        for j in range(1, len(ranked)+1):
            choices.append(prefix + compact.pack(block, fmt, ranked[:j]))
    if extended:
        _, table = compact.select(block, k)
        if table:
            choices.append('001' + compact.pack(block, 'tagged', table))
    return min(choices, key=len)


def encode(raw, n, k, extended):
    """Send each complete block with a bit length. Copy any short tail literally."""
    out = bytearray()
    lengths = []
    stop = len(raw) - len(raw) % (4*n)
    for i in range(0, stop, 4*n):
        block = [raw[j:j+4] for j in range(i, i+4*n, 4)]
        bits = _frame(block, k, extended)
        lengths.append(len(bits))
        out.extend(len(bits).to_bytes(2, 'little'))
        out.extend(_pad(bits))
    out.extend(raw[stop:])
    return bytes(out), lengths


def decode(buf, size, n, k, extended):
    out = bytearray()
    pos = 0
    blocks, tail = divmod(size, 4*n)
    for _ in range(blocks):
        require(pos+2 <= len(buf), 'short header')
        count = int.from_bytes(buf[pos:pos+2], 'little')
        pos += 2
        end = pos+(count+7)//8
        require(0 < count <= 32*n+3 and end <= len(buf), 'frame length')
        bits = binary(buf[pos:end])
        require('1' not in bits[count:], 'padding')
        out.extend(b''.join(compact.unpack(bits[:count], n, k, extended)))
        pos = end
    require(len(buf)-pos == tail, 'literal tail')
    return bytes(out) + buf[pos:]


def zero_control(raw, width):
    """One nonzero flag per unit, then each nonzero unit at full width."""
    words = [raw[i:i+width] for i in range(0, len(raw), width)]
    nonzero = [w for w in words if any(w)]
    buf = _pad(''.join('1' if any(w) else '0' for w in words)) + b''.join(nonzero)
    pos = (len(words)+7)//8
    out = bytearray()
    for flag in binary(buf[:pos])[:len(words)]:
        if flag == '1':
            out.extend(buf[pos:pos+width])
            pos += width
        else:
            out.extend(bytes(width))
    require(pos == len(buf) and out == raw, 'zero control')
    return len(buf)


def measure(raw):
    require(len(raw) > 0 and len(raw) % 2 == 0, 'incomplete LUT')
    words = [raw[i:i+2] for i in range(0, len(raw), 2)]
    table = sorted(set(words))
    require(len(table) <= 256, 'one-byte index overflow')
    single = bytes([len(table)-1]) + b''.join(table) + bytes(table.index(w) for w in words)
    offset = 1+2*(single[0]+1)
    require(b''.join(single[1+2*i:3+2*i] for i in single[offset:]) == raw, 'global table')
    compressed = zlib.compress(raw, 9)
    require(zlib.decompress(compressed) == raw, 'zlib')
    result = dict(luts=len(words), distinct=len(table), raw=len(raw), global_table=len(single),
                  zero8=zero_control(raw, 1), zero16=zero_control(raw, 2),
                  zlib9=len(compressed), sha256=sha256(raw).hexdigest(), cases=[])
    for n in (32, 64):
        for k in (7, 8):
            a, la = encode(raw, n, k, False)
            b, lb = encode(raw, n, k, True)
            require(decode(a, len(raw), n, k, False) == raw ==
                    decode(b, len(raw), n, k, True), 'frame round trip')
            pairs = list(zip(la, lb, strict=True))
            for i, pair in enumerate(pairs):
                block = [raw[j:j+4] for j in range(i*4*n, (i+1)*4*n, 4)]
                require(compact.compare(block, k) == pair, 'prior codec disagreement')
            result['cases'].append(dict(n=n, k=k, tail=len(raw)%(4*n), simple=len(a),
                                        extended=len(b), frame_bits=pairs))
    return result


def run(source):
    result = {}
    for name, expected in PINS.items():
        if source.is_dir():
            data = (source/name/'try0/net.json').read_bytes()
        else:
            with ZipFile(source) as z:
                data = z.read(name+'/net.json')
        raw = extract(json.loads(data))
        require(sha256(raw).hexdigest() == expected, 'INIT payload changed')
        result[name] = measure(raw)
    return result


if __name__ == '__main__':
    require(len(sys.argv) <= 2, 'python3 -B -m pulse.packing [receipts.zip or run folder]')
    path = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('receipts.zip')
    print(json.dumps(run(path), sort_keys=True, separators=(',', ':')))
