"""Independent host oracle for eight binary parity layers.

Encode the input and each center separately. XOR commutes with parity,
so a Hamming comparison on the selected columns of these expanded codes
is exactly the base distance plus the chosen layer counts. No training
or test data are read at import. The guest supplies the complete history.
"""
from functools import lru_cache


def _need(ok, reason):
    if not ok:
        raise ValueError(reason)


def _unsigned(n, bits):
    return type(n) is int and 0 <= n < 1 << bits


def _templates(centers):
    _need(type(centers) is tuple and len(centers) == 10 and all(_unsigned(x, 64) for x in centers),
          'expected ten unsigned 64-bit centers')


def _examples(rows):
    _need(type(rows) is list and rows, 'expected a nonempty list of examples')
    for row in rows:
        _need(type(row) is tuple and len(row) == 2 and _unsigned(row[0], 64)
              and type(row[1]) is int and 0 <= row[1] < 10, 'expected a (uint64, digit) pair')


def layer(d, k):
    """Direct reference for one hardware count on a 64-bit difference image."""
    _need(_unsigned(d, 64) and _unsigned(k, 3), 'invalid image or layer')
    return sum(((d >> i) & 1) ^ ((d >> (32 + (i ^ k))) & 1) for i in range(32))


def distance(d, mask):
    """Direct masked distance, with maximum 64 or 32*(1+r) for r >= 1 layers.

    Each layer is a perfect matching. With h ones, at most min(h, 64-h)
    pairs can differ. A word with all ones in its low half and all zeros
    in its high half attains the bound simultaneously in all eight layers.
    """
    _need(_unsigned(d, 64) and _unsigned(mask, 8), 'invalid image or mask')
    return d.bit_count() + sum(layer(d, k) for k in range(8) if mask & (1 << k))


@lru_cache(maxsize=4096)
def _expand(x):
    # Positions 0..63 are ordinary pixels. Each subsequent 32-bit piece
    # contains parity features for one candidate, in increasing k order.
    code = x
    for k in range(8):
        for i in range(32):
            pair = (1 << i) | (1 << (32 + (i ^ k)))
            code |= ((x & pair).bit_count() % 2) << (64 + 32*k + i)
    return code


@lru_cache(maxsize=256)
def _columns(mask):
    return ((1 << 64) - 1) | sum(0xffffffff << (64 + 32*k) for k in range(8) if mask >> k & 1)


def _differences(rows, centers):
    _examples(rows)
    _templates(centers)
    codes = tuple(map(_expand, centers))
    return [(tuple(_expand(x) ^ c for c in codes), y) for x, y in rows]


def _winner(differences, columns):
    counts = [(d & columns).bit_count() for d in differences]
    return counts.index(min(counts))


def _predictions(samples, mask):
    columns = _columns(mask)
    return [_winner(d, columns) for d, _ in samples]


def predict(x, centers, mask):
    """Return the smallest class minimizing the selected distance."""
    _need(_unsigned(x, 64) and _unsigned(mask, 8), 'invalid image or mask')
    _templates(centers)
    code = _expand(x)
    return _winner([code ^ _expand(c) for c in centers], _columns(mask))


def predictions(rows, centers, mask):
    _need(_unsigned(mask, 8), 'invalid mask')
    return _predictions(_differences(rows, centers), mask)


def _correct(samples, mask):
    columns = _columns(mask)
    return sum(_winner(d, columns) == y for d, y in samples)


def scores(rows, centers, mask):
    """Map each unused layer index, low first, to the new correct count."""
    _need(_unsigned(mask, 8), 'invalid mask')
    samples = _differences(rows, centers)
    return {k: _correct(samples, mask | (1 << k)) for k in range(8) if not mask >> k & 1}


def _choose(windows, centers, history):
    """Validate the guest path. Choose fixed masks using only pooled design labels."""
    _need(type(windows) is list and len(windows) == 4, 'expected four design windows')
    _need(type(history) is list and len(history) == 5 and history[0] == 0
          and all(_unsigned(m, 8) for m in history), 'expected five masks starting at zero')
    for stage, rows in enumerate(windows):
        parent = history[stage]
        counts = scores(rows, centers, parent)
        best = min(counts, key=lambda k: (-counts[k], k))
        _need(history[stage+1] == parent | (1 << best), 'guest departed from greedy rule')
    pool = [row for rows in windows for row in rows]
    design = _differences(pool, centers)
    stages = []
    for step, mask in enumerate(history):
        table = [[m, _correct(design, m)] for m in range(256) if m.bit_count() == step]
        fixed, count = min(table, key=lambda t: (-t[1], t[0]))
        stages.append(dict(step=step, mask=mask, design_correct=dict(table)[mask],
                           fixed_mask=fixed, fixed_design_correct=count, fixed_scores=table))
    return pool, stages


def _paired(labels, chosen, rival):
    both_correct = gain = loss = both_wrong = disagree = 0
    for y, a, b in zip(labels, chosen, rival, strict=True):
        disagree += a != b
        if a == y and b == y:
            both_correct += 1
        elif a == y:
            gain += 1
        elif b == y:
            loss += 1
        else:
            both_wrong += 1
    # Different wrong digits count as a disagreement, without an accuracy gain.
    return dict(both_correct=both_correct, gain=gain, loss=loss,
                both_wrong=both_wrong, disagree=disagree)


def _report(labels, chosen, baseline, fixed):
    classes = [dict(digit=i, n=0, correct=0, baseline_correct=0, fixed_correct=0)
               for i in range(10)]
    for y, a, b, c in zip(labels, chosen, baseline, fixed, strict=True):
        row = classes[y]
        row['n'] += 1
        row['correct'] += a == y
        row['baseline_correct'] += b == y
        row['fixed_correct'] += c == y
    return dict(n=len(labels), correct=sum(r['correct'] for r in classes),
                baseline_correct=sum(r['baseline_correct'] for r in classes),
                fixed_correct=sum(r['fixed_correct'] for r in classes),
                vs_baseline=_paired(labels, chosen, baseline), vs_fixed=_paired(labels, chosen, fixed),
                classes=classes, predictions=''.join(map(str, chosen)),
                fixed_predictions=''.join(map(str, fixed)))


def quality(windows, validation, test, centers, history):
    """Evaluate an observed four-step guest path. None marks an unavailable split.

    Prediction strings have one digit per supplied example in original order.
    Fixed masks are selected before either evaluation split is consulted.
    """
    pool, stages = _choose(windows, centers, history)
    design_x = {x for x, _ in pool}
    overlap = {}
    for name, rows in [('validation', validation), ('test', test)]:
        if rows is None:
            overlap[name] = None
            for stage in stages:
                stage[name] = None
            continue
        samples = _differences(rows, centers)
        labels = [y for _, y in rows]
        overlap[name] = dict(n=len(rows), unique_inputs=len({x for x, _ in rows}),
                             rows_seen_in_design=sum(x in design_x for x, _ in rows))
        masks = {s[k] for s in stages for k in ('mask', 'fixed_mask')}
        output = {m: _predictions(samples, m) for m in masks}
        for stage in stages:
            stage[name] = _report(labels, output[stage['mask']], output[0], output[stage['fixed_mask']])
    if validation is not None and test is not None:
        seen = {x for x, _ in validation}
        overlap['test']['rows_seen_in_validation'] = sum(x in seen for x, _ in test)
    return dict(history=history.copy(), design_n=len(pool), design_unique_inputs=len(design_x),
                overlap=overlap, stages=stages, limitations=[
                    'One ordered history per supplied split. Repeated images and stages are not independent trials.',
                    'The public Pulse data have been studied before. These counts describe the supplied rows only.',
                    'The fixed comparison sees every design window, including future windows. It tests quality with extra search.',
                    'Feature overlap here excludes fitting and service inputs. Writer independence needs separate evidence.',
                    'Prediction accuracy alone establishes no timing, resource or recursive benefit.',
                ])
