"""Exact fixed input support for binary nearest-template classification.

Templates are ordered by their class index. Lower indices win ties.
See SUPPORT.md for the construction. The checker needs only the templates.
"""
from itertools import combinations
import json
from pathlib import Path


WIDTH = 64


def _require(ok, why):
    if not ok:
        raise ValueError(why)


def _word(x):
    return type(x) is int and 0 <= x < 1 << WIDTH


def _templates(centroids):
    _require(type(centroids) in (tuple, list) and centroids and all(map(_word, centroids)),
             'expected a nonempty sequence of 64-bit unsigned templates')


def mask(centroids) -> int:
    """Keep every position on which at least two templates disagree."""
    _templates(centroids)
    keep = 0
    for other in centroids[1:]:
        keep |= centroids[0] ^ other
    return keep


def certificate(centroids) -> dict:
    """Find two inputs per retained bit by walking between opposite templates."""
    keep = mask(centroids)
    witnesses = []
    for bit in range(WIDTH):
        flag = 1 << bit
        if not keep & flag:
            continue
        distance, a, b = min(
            ((centroids[i] ^ centroids[j]).bit_count(), i, j)
            for i, j in combinations(range(len(centroids)), 2)
            if (centroids[i] ^ centroids[j]) & flag
        )
        # Walk to the midpoint using other disagreements in low-bit order.
        remaining = (centroids[a] ^ centroids[b]) ^ flag
        x = centroids[a]
        for _ in range(distance // 2):
            x ^= remaining & -remaining
            remaining &= remaining - 1
        witnesses.append(dict(bit=bit, x=x, y=x ^ flag, class_x=a, class_y=b))
    result = dict(width=WIDTH, centroids=list(centroids), mask=keep,
                  count=keep.bit_count(), witnesses=witnesses)
    check(result, centroids)
    return result


def check(cert, centroids) -> None:
    """Verify sufficiency and necessity independently of the construction."""
    _templates(centroids)
    fields = {'width', 'centroids', 'mask', 'count', 'witnesses'}
    _require(type(cert) is dict and set(cert) == fields, 'certificate fields')
    _require(type(cert['width']) is int and cert['width'] == WIDTH, 'width')
    _require(type(cert['centroids']) is list and all(map(_word, cert['centroids']))
             and cert['centroids'] == list(centroids), 'model mismatch')
    _require(_word(cert['mask']) and type(cert['count']) is int, 'support type')
    _require(type(cert['witnesses']) is list, 'witness list')

    # Compare each column directly. Every omitted column must be constant.
    columns = [set((c >> i) & 1 for c in centroids) for i in range(WIDTH)]
    positions = [i for i, column in enumerate(columns) if len(column) == 2]
    _require(cert['mask'] == sum(2**i for i in positions), 'support mask')
    _require(len(cert['witnesses']) == cert['count'] == len(positions), 'witness count')

    # Count disagreements one pixel at a time, without XOR/popcount or a
    # reduced mask. A changed answer on a one-bit edge certifies necessity.
    def decision(image):
        distances = [sum((image >> j) % 2 != (center >> j) % 2 for j in range(WIDTH))
                     for center in centroids]
        return distances.index(min(distances))

    for bit, row in zip(positions, cert['witnesses'], strict=True):
        _require(type(row) is dict and set(row) == {'bit', 'x', 'y', 'class_x', 'class_y'}
                 and all(map(_word, row.values())), 'witness fields')
        x, y = row['x'], row['y']
        _require(bit == row['bit'] and x ^ y == 1 << bit, 'wrong pixel change')
        _require(row['class_x'] == decision(x) and row['class_y'] == decision(y)
                 and row['class_x'] < row['class_y'], 'missing or false class change')


def main():
    import argparse
    from .data_model import model

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--emit', action='store_true', help='print the recomputed certificate')
    args = parser.parse_args()
    centers = model()
    result = certificate(centers)
    encoded = json.dumps(result, sort_keys=True, indent=2) + '\n'
    if args.emit:
        print(encoded, end='')
    else:
        saved = Path(__file__).with_name('support.json').read_bytes()
        check(json.loads(saved), centers)
        _require(saved == encoded.encode(), 'archive differs from deterministic reconstruction')
        print(f"0x{result['mask']:016x}   {result['count']} essential pixels, "
              f"{WIDTH-result['count']} constant pixels, {len(result['witnesses'])} checked pairs")


if __name__ == '__main__':
    main()
