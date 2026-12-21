"""Bounded RV32I image loader, independent search oracle, and relocation."""
import struct
from tools.record import require

MASK = 2**32 - 1
BASES = (0x100, 0x1800)


def pack(words):
    return struct.pack(f'<{len(words)}I', *words)


def read_guest(raw):
    require(len(raw) % 4 == 0 and raw[:16] == bytes.fromhex(
        '3781000097000000e780c0006f000000'), 'unexpected startup')
    code = [w for w, in struct.iter_unpack('<I', raw[16:])]
    validate(code, 0)
    return code


def signed(v, bits=32):
    return v - (1 << bits) if v >> (bits-1) else v


def target(i, w):
    if w & 127 == 99:
        offset = signed((w >> 31 << 12) | ((w >> 7 & 1) << 11)
                        | ((w >> 25 & 63) << 5) | ((w >> 8 & 15) << 1), 13)
    elif w & 127 == 111:
        offset = signed((w >> 31 << 20) | (w & 0xff000)
                        | ((w >> 20 & 1) << 11) | ((w >> 21 & 1023) << 1), 21)
    else:
        return None
    require(offset % 4 == 0, 'unaligned jump')
    return i + offset // 4


def move(w, delta):
    n = delta * 4
    if w & 127 == 99:
        out = (w & 0x1fff07f) | (n & 4096) << 19 | (n & 2048) >> 4
        out |= (n & 2016) << 20 | (n & 30) << 7
    else:
        out = (w & 4095) | (n & 1048576) << 11 | (n & 0xff000)
        out |= (n & 2048) << 9 | (n & 2046) << 20
    require(target(0, out) == delta, 'offset range')
    return out


def rd(w):
    return w >> 7 & 31


def decode(w):
    op, f, hi = w & 127, w >> 12 & 7, w >> 25
    if op == 43:
        require(f == 0, 'unknown custom format')
        name = f'unit{hi}'
    else:
        require(op in (19, 51), 'unsupported operation')
        name = ('add', 'sll', 'slt', 'sltu', 'xor', 'srl', 'or', 'and')[f]
        if op == 51 or f in (1, 5):
            if hi == 32 and (f == 5 or (op == 51 and not f)):
                name = 'sra' if f == 5 else 'sub'
            else:
                require(hi == 0, 'non-RV32I operation')
    return name, w >> 15 & 31, None if op == 19 else w >> 20 & 31


def validate(code, units):
    require(0 < len(code) <= 1024, 'image size')
    targets = set()
    for i, w in enumerate(code):
        op = w & 127
        if op in (19, 51, 43):
            decode(w)
            if op == 43:
                require(w >> 25 < units, 'missing unit')
        elif op in (99, 111):
            require(op != 111 or not rd(w), 'link register')
            t = target(i, w)
            require(t in range(len(code)), 'external jump')
            targets.add(t)
        else:
            require(op in (3, 35, 55), 'unsupported addressing')
    return targets


def chain(words):
    """Build an expression over architectural live-ins in first-read order."""
    dst = rd(words[-1])
    if not dst or any(rd(w) != dst or w & 127 not in (19, 43, 51) for w in words):
        return
    env = {0: 0}
    regs = []
    for j, w in enumerate(words):
        name, x, y = decode(w)
        if j and dst not in (x, y):
            return
        for src in (x, y):
            if src is not None and src not in env:
                if len(regs) == 2:
                    return
                env[src] = 'ab'[len(regs)]
                regs.append(src)
        rhs = (signed(w >> 20, 12) & MASK) if y is None else env[y]
        env[dst] = [name, env[x], rhs]
    return regs + [0]*(2-len(regs)), env[dst]


def oracle(code, counts, units, width=3):
    targets = validate(code, units)
    require(len(counts) == len(code) and all(0 <= n < 2**28 for n in counts), 'counts')
    results = []
    for start, n in enumerate(counts):
        if n:
            for end in range(start+1, min(start+width, len(code))):
                if end in targets:
                    break
                if chain(code[start:end+1]):
                    results.append([(start << 8) + end-start+1, n*(end-start)])
    return results


def winner(rows):
    return max(rows, key=lambda x: x[1], default=(0, 0))[0]


def unit(code, site):
    i, size = divmod(site, 256)
    words = code[i:i+size]
    regs, expr = chain(words)
    return dict(site=site, regs=regs, words=words, expr=expr)


def rewrite(code, sites, previous):
    """Simultaneous disjoint site substitution, assigning consecutive IDs."""
    patch, removed = {}, set()
    legal = {s for s, _ in oracle(code, [1]*len(code), previous, width=9)}
    for index, site in enumerate(sites, previous):
        require(site in legal and index < 128, 'unsafe site')
        i, size = divmod(site, 256)
        used = set(range(i, i+size))
        require(not used.intersection(set(patch) | removed), 'overlap')
        x, y = unit(code, site)['regs']
        patch[i] = (index << 25) | (y << 20) | (x << 15) | rd(code[i]) << 7 | 43
        removed.update(used - {i})
    mapping = {i: j for j, i in enumerate(i for i in range(len(code)) if i not in removed)}
    new = []
    for i in mapping:
        w = patch.get(i, code[i])
        t = target(i, w)
        new.append(w if t is None else move(w, mapping[t]-mapping[i]))
    validate(new, previous+len(sites))
    return new


def image(paths, data, counts):
    """Both code paths, dispatch outside timing, same target and profile."""
    mem = bytearray(32768)
    # lui sp,8 / lui a0,16 / sw x0,4(a0) / lw a1,0(a0) / bnez a1,+8 / j / j
    mem[:28] = pack([0x8137, 0x10537, 0x52223, 0x52583, 0x59463,
                     move(111, (BASES[0]-8-20)//4), move(111, (BASES[1]-8-24)//4)])
    for base, path in zip(BASES, paths, strict=True):
        mem[base-8:base+4*len(path)] = pack([0x593, 0x52423] + path)  # clear a1, start
    mem[0x3000:0x3004] = pack([len(data)])
    mem[0x3010:0x3010+4*len(data)] = pack(data)
    mem[0x5000:0x5000+4*len(counts)] = pack(counts)
    return mem
