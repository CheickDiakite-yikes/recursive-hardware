"""Offline UCI optical digits and a binary nearest-centroid classifier.

Dataset attribution, row boundaries and byte digests are in data/README.md.
Import and fitting never open the separate test archive.
"""
from hashlib import sha256
from pathlib import Path
import zlib


DATA = Path(__file__).with_name('data')
FIT_ROWS = 3000
_SPLITS = {
    'tra': (3823, 'e1b683cc211604fe8fd8c4417e6a69f31380e0c61d4af22e93cc21e9257ffedd'),
    'tes': (1797, '6ebb3d2fee246a4e99363262ddf8a00a3c41bee6014c373ed9d9216ba7f651b8'),
}


def _decode(line):
    pixels = list(map(int, line.split(b',')))
    label = pixels.pop()
    if len(pixels) != 64 or not 0 <= label < 10 or min(pixels) < 0 or max(pixels) > 16:
        raise ValueError('invalid UCI optical digit row')
    return sum(1 << j for j, x in enumerate(pixels) if x >= 8), label


def _rows(split):
    count, digest = _SPLITS[split]
    compressed = (DATA / f'optdigits.{split}.zlib').read_bytes()
    stream = zlib.decompressobj()
    raw = stream.decompress(compressed, 600_000)
    if not stream.eof or stream.unused_data or sha256(raw).hexdigest() != digest:
        raise ValueError(f'optdigits.{split} integrity check failed')
    lines = raw.splitlines()
    if len(lines) != count:
        raise ValueError(f'wrong row count in optdigits.{split}')
    return lines


def train() -> list[tuple[int, int]]:
    """Official training order. Rows [0:3000] fit the model, the rest are reserved."""
    return [_decode(line) for line in _rows('tra')]


def test() -> list[tuple[int, int]]:
    """Official writer-independent split. Call only for final evaluation."""
    return [_decode(line) for line in _rows('tes')]


def model() -> tuple[int, ...]:
    """Return one 64-bit majority template per digit, with ties set to one."""
    counts = [0] * 10
    ones = [[0] * 64 for _ in range(10)]
    for line in _rows('tra')[:FIT_ROWS]:
        x, label = _decode(line)
        counts[label] += 1
        for j in range(64):
            ones[label][j] += (x >> j) & 1
    if not all(counts):
        raise ValueError('a class has no fitting examples')
    return tuple(sum(1 << j for j, n in enumerate(row) if 2*n >= size)
                 for row, size in zip(ones, counts, strict=True))


def predict(x: int, templates: tuple[int, ...]) -> int:
    """Minimum Hamming distance. Python's first minimum breaks ties by digit."""
    if not 0 <= x < 1 << 64 or len(templates) != 10:
        raise ValueError('expected a 64-bit input and ten digit templates')
    return min(range(10), key=lambda digit: (x ^ templates[digit]).bit_count())


if __name__ == '__main__':
    templates = model()
    fit = train()[:FIT_ROWS]
    print('templates', *(f'{t:016x}' for t in templates))
    print('in-sample only', sum(predict(x, templates) == y for x, y in fit), '/', len(fit))
