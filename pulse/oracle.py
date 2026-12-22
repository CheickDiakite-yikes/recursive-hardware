"""Independent, exhaustive scoring for the ten-class binary classifier.

Each trial applies its own mask directly to every example and centroid.
There is no parent-distance cache or dependence on the guest instruction.
Only the pruning APIs require masks made of complete bytes. Byte zero
contains bits 0 through 7. A zero mask ties all classes at distance zero.
"""

Rows = list[tuple[int, int]]
Centroids = tuple[int, ...]


def _word(value: int) -> None:
    if type(value) is not int or not 0 <= value < 1 << 64:
        raise ValueError("expected an unsigned 64-bit integer")


def _model(centroids: Centroids, mask: int) -> None:
    _word(mask)
    if type(centroids) is not tuple or len(centroids) != 10:
        raise ValueError("expected a tuple of ten centroids")
    for center in centroids:
        _word(center)


def _examples(rows: Rows) -> None:
    if type(rows) is not list or not rows:
        raise ValueError("expected a nonempty list of examples")
    for row in rows:
        if type(row) is not tuple or len(row) != 2:
            raise ValueError("expected a (features, label) tuple")
        features, label = row
        _word(features)
        if type(label) is not int or not 0 <= label < 10:
            raise ValueError("expected an integer class from 0 through 9")


def distance(x: int, y: int, mask: int) -> int:
    """Count disagreements in the selected bit positions."""
    _word(x)
    _word(y)
    _word(mask)
    return ((x ^ y) & mask).bit_count()


def _nearest(x: int, centroids: Centroids, mask: int) -> int:
    # min breaks equal distances by the second element, the class number.
    return min((((x ^ center) & mask).bit_count(), label)
               for label, center in enumerate(centroids))[1]


def predict(x: int, centroids: Centroids, mask: int) -> int:
    _word(x)
    _model(centroids, mask)
    return _nearest(x, centroids, mask)


def predictions(rows: Rows, centroids: Centroids, mask: int) -> list[int]:
    """Return predictions in input order. Labels are checked but never used."""
    _examples(rows)
    _model(centroids, mask)
    return [_nearest(x, centroids, mask) for x, _ in rows]


def candidates(rows: Rows, centroids: Centroids, mask: int) -> list[tuple[int, int]]:
    """Return (deleted byte, number correct) for each active byte, low first."""
    _examples(rows)
    _model(centroids, mask)
    if any(byte not in (0, 255) for byte in mask.to_bytes(8, 'little')):
        raise ValueError("pruning requires full-byte masks")
    scores = []
    for index in range(8):
        byte = 255 << (8 * index)
        if mask & byte:
            child = mask ^ byte
            correct = sum(_nearest(x, centroids, child) == label for x, label in rows)
            scores.append((index, correct))
    return scores


def winner(rows: Rows, centroids: Centroids, mask: int) -> int:
    """Choose the lowest byte index attaining the highest score."""
    scores = candidates(rows, centroids, mask)
    if not scores:
        raise ValueError("no active byte remains")
    return min(scores, key=lambda pair: (-pair[1], pair[0]))[0]
