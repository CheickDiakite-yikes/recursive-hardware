"""Synthetic checks for EDGES.md. Run with python3 -B -m edgepulse.separate."""
from .oracle import distance, predict


EXPRESSIVE = (0, 1) + tuple(1 << i for i in range(8, 16))


def repeated_bytes(t):
    half = sum(0xff << (8*j) for j in range(4) if (t >> j) & 1)
    return half | (half << 32)


INVARIANT = tuple(map(repeated_bytes, range(10)))


def feature(x, k):
    """Three conditional swaps implement i -> i XOR k within each byte."""
    b = x >> 32
    for shift, low in [(1, 0x55555555), (2, 0x33333333), (4, 0x0f0f0f0f)]:
        if k & shift:
            b = ((b & low) << shift) | ((b >> shift) & low)
    return (x & 0xffffffff) ^ b


def cache(x):
    return x, tuple(feature(x, k) for k in range(8))


def old_operands(image, center, mask):
    """Pairs of 32-bit words for Pulse's existing generic popcount operation."""
    x, fx = image
    c, fc = center
    raw = x ^ c
    yield raw & 0xffffffff, raw >> 32
    words = [fx[k] ^ fc[k] for k in range(8) if mask & (1 << k)]
    if len(words) % 2:
        words.append(0)
    for i in range(0, len(words), 2):
        yield words[i], words[i+1]


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def demonstrate():
    drawing = 1 | (3 << 32)
    check(predict(drawing, EXPRESSIVE, 0) == 1 and predict(drawing, EXPRESSIVE, 3) == 0,
          'drawing failed to reverse the winner')
    check(len(set(INVARIANT)) == 10 and len(set(EXPRESSIVE)) == 10, 'duplicate center')
    check(all(feature(c, k) == 0 for c in INVARIANT for k in range(8)),
          'expected every extra feature to vanish on invariant centers')
    image = cache(drawing)
    centers = tuple(map(cache, EXPRESSIVE))
    signatures = set()
    for mask in range(256):
        # Probe the interaction of low bit 0 with each possible partner.
        for k in range(8):
            q = 1 << (32 + k)
            delta = (distance(1 | q, mask) - distance(q, mask)
                     - distance(1, mask) + distance(0, mask))
            check(delta == -2 * ((mask >> k) & 1), 'wrong mixed difference')
        answers = bytes(predict(1 | (t << 32), EXPRESSIVE, mask) for t in range(256))
        expected = bytes(2 * (t & mask).bit_count() <= mask.bit_count() for t in range(256))
        check(answers == expected, 'failed strict-majority rule')
        signatures.add(answers)
        for center in centers:
            calls = list(old_operands(image, center, mask))
            check(len(calls) == 1 + (mask.bit_count() + 1) // 2, 'wrong call count')
            total = sum(((b << 32) | a).bit_count() for a, b in calls)
            check(total == distance(drawing ^ center[0], mask), 'old popcount emulation differs')
    check(len(signatures) == 256, 'two masks gave the same decision table')
    print('Drawing with three dots    raw winner 1    two-layer winner 0')
    print('256 masks × 8 possible partners    all mixed differences matched')
    print('First family    256 distinct decision tables on 256 images')
    print('Second family   10 distinct centers with all eight parity features zero')
    print('Cached emulation    all 2,560 drawing, center and mask scores agreed')


if __name__ == '__main__':
    demonstrate()
