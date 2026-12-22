"""Offline one-shot and greedy controls. Both see the entire design set.

The host packs one example per byte of a Python integer. A mask is an
eight-bit subset internally. Public outputs expand each bit to a whole
byte in the 64-bit input word. The host runtime is not a guest cycle count.
"""


def _expanded(subset):
    return sum(255 << (8*i) for i in range(8) if subset >> i & 1)


def _word(x):
    return type(x) is int and 0 <= x < (1 << 64)


def _scorer(rows, centroids, keep):
    if type(keep) is not int or not 0 <= keep <= 8:
        raise ValueError("expected a retained byte count from 0 through 8")
    if type(centroids) is not tuple or len(centroids) != 10 or not all(map(_word, centroids)):
        raise ValueError("expected ten uint64 centroids in a tuple")
    if type(rows) is not list or not rows:
        raise ValueError("expected a nonempty list of examples")
    for row in rows:
        if (type(row) is not tuple or len(row) != 2 or not _word(row[0]) or
                type(row[1]) is not int or not 0 <= row[1] < 10):
            raise ValueError("expected (uint64, digit) examples")

    def pack(values):
        return int.from_bytes(bytes(values), "little")

    def columns(differences):
        return [pack(((v >> shift) & 255).bit_count() for v in differences)
                for shift in range(0, 64, 8)]

    truth = columns([x ^ centroids[y] for x, y in rows])
    rivals = [(pack(128 - int(i < y) for x, y in rows),
               columns([x ^ center for x, y in rows]))
              for i, center in enumerate(centroids)]
    high_bits = pack([128] * len(rows))

    def score(subset):
        active = [i for i in range(8) if subset >> i & 1]
        required = sum(truth[i] for i in active)
        flags = high_bits
        for bias, parts in rivals:
            # In each byte the result is 128 + d(rival) - d(truth),
            # less one for rivals preferred on ties. Values 63..192
            # permit integer arithmetic without cross-example carries.
            flags &= bias + sum(parts[i] for i in active) - required
        return flags.bit_count()

    return score


def select(rows, centroids, keep=4):
    """Exhaust every fixed-size subset. Ties favor the smallest integer mask."""
    score = _scorer(rows, centroids, keep)
    scores = [[_expanded(s), score(s)] for s in range(256) if s.bit_count() == keep]
    mask, correct = max(scores, key=lambda pair: pair[1])
    return {"mask": mask, "correct": correct, "scores": scores}


def greedy(rows, centroids, keep=4):
    """Reconsider the same full sample on each step. Delete low bytes first on ties."""
    score = _scorer(rows, centroids, keep)
    result = []
    subset = 255
    while subset.bit_count() > keep:
        children = [subset ^ (1 << i) for i in range(8) if subset >> i & 1]
        subset = max(children, key=score)
        result.append(_expanded(subset))
    return result
