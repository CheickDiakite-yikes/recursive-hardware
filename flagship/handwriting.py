"""Rebuild the handwriting comparisons offline from the three UCI tables.

No simulator or project imports. Fit and select on the original partitions.
The unseen rows are a retrospective subset, never used to choose a model.
Pixel zero is top left. Printed row numbers start at one, layer IDs at zero.
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import zlib

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / 'flagship/handwriting.json'
FULL = (1 << 64) - 1
FOUR = [m for m in range(256) if m.bit_count() == 4]


def check(ok, message):
    if not ok:
        raise ValueError(message)


def optical(lines):
    original = [tuple(map(int, row.split(b','))) for row in lines]
    check(all(len(r) == 65 and 0 <= r[-1] <= 9 and min(r) >= 0 and max(r) <= 16
              for r in original), 'Optical row')
    binary = [(sum((v >= 8) << j for j, v in enumerate(r[:-1])), r[-1]) for r in original]
    return binary, {r[:-1] for r in original}


def semeion(lines):
    # Pool each 2-by-2 block of the binary 16-by-16 grid. Two votes turn it on.
    cells = [16*r+c for r in range(0, 16, 2) for c in range(0, 16, 2)]
    unique = {}
    for line in lines:
        row = line.split()
        check(len(row) == 266 and set(row[:256]) <= {b'0.0000', b'1.0000'} and
              sorted(row[256:]) == [b'0']*9+[b'1'], 'Semeion row')
        x = sum((sum(row[i+d] == b'1.0000' for d in (0, 1, 16, 17)) >= 2) << j
                for j, i in enumerate(cells))
        y = row[256:].index(b'1')
        check(unique.setdefault(x, y) == y, 'conflicting labels')
    check((len(lines), len(unique)) == (1593, 1592), 'Semeion size')
    return ordered(unique, b'pulse-transfer-v1')


def ordered(images, salt):
    return sorted(images.items(), key=lambda pair: sha256(salt + pair[0].to_bytes(8, 'little')).digest())


def templates(fit):
    out = []
    for digit in range(10):
        group = [x for x, y in fit if y == digit]
        check(group, 'absent class')
        out.append(sum((2*sum(x >> j & 1 for x in group) >= len(group)) << j for j in range(64)))
    return out


def support(centers, retained, cert=None):
    mask = 0
    for c in centers:
        mask |= c ^ centers[0]
    if cert is not None:
        check(centers == cert['centroids'] and mask == cert['mask'] and
              mask.bit_count() == cert['count'], 'support set')
        for bit, pair in zip([j for j in range(64) if mask >> j & 1], cert['witnesses'], strict=True):
            x, y = pair['x'], pair['y']
            left, right = [min(range(10), key=lambda k: (v ^ centers[k]).bit_count()) for v in (x, y)]
            check(0 <= x <= FULL and 0 <= y <= FULL and x ^ y == 1 << bit and bit == pair['bit']
                  and left == pair['class_x'] != pair['class_y'] == right, 'one-pixel witness')
    return dict(mask=f'{mask:016x}', retained_mask=f'{retained:016x}', kept=retained.bit_count(),
                varying=mask.bit_count(), constant=64-mask.bit_count(),
                varying_by_row=[b.bit_count() for b in mask.to_bytes(8, 'little')],
                kept_constant=(retained & ~mask).bit_count(), dropped_varying=(mask & ~retained).bit_count())


def expand(x):
    # Each layer maps columns in a row by XOR with its ID. Compare the top
    # half with that column permutation of the bottom half, row by row.
    result = x
    for k in range(8):
        bottom = sum(((x >> (32+(i ^ k))) & 1) << i for i in range(32))
        result |= ((x & 0xffffffff) ^ bottom) << (64+32*k)
    return result


def columns(mask, pairs):
    if pairs:
        return FULL | sum(0xffffffff << (64+32*i) for i in range(8) if mask >> i & 1)
    return sum(255 << (8*i) for i in range(8) if mask >> i & 1)


def predict(samples, mask):
    out = []
    for differences, _ in samples:
        scores = [(d & mask).bit_count() for d in differences]
        out.append(scores.index(min(scores)))
    return out


def hits(samples, mask):
    return sum(p == y for p, (_, y) in zip(predict(samples, mask), samples, strict=True))


def select(pool, pairs):
    """Force four choices. Compare the result with all 70 same-size alternatives."""
    check(len(pool) == 512, 'design count')
    mask = 0 if pairs else 255
    scores, history, choices = [], [mask], []
    for offset in range(0, 512, 128):
        window = pool[offset:offset+128]
        scores.append([[i, hits(window, columns(mask ^ (1 << i), pairs))]
                       for i in range(8) if bool(mask >> i & 1) != pairs])
        winner = max(scores[-1], key=lambda r: r[1])[0]  # first maximum, lowest index
        choices.append(winner)
        mask ^= 1 << winner
        history.append(mask)
    table = [[m, hits(pool, columns(m, pairs))] for m in FOUR]
    best, count = max(table, key=lambda r: r[1])
    return history, choices, scores, table, best, count


def accuracy(samples, endpoint, fixed):
    baseline, after, pooled = [predict(samples, m) for m in (FULL, endpoint, fixed)]
    truth = [y for _, y in samples]
    rows = list(zip(truth, baseline, after, strict=True))
    return dict(n=len(rows), before=sum(x == y for y, x, _ in rows),
                after=sum(z == y for y, _, z in rows),
                pooled=sum(z == y for y, z in zip(truth, pooled, strict=True)),
                gain=sum(x != y == z for y, x, z in rows), loss=sum(x == y != z for y, x, z in rows),
                changed=sum(x != z for _, x, z in rows))


def gate(result):
    """The original Pulse II gate. Gains over the pooled rival are allowed."""
    gain = result['after'] > result['before']
    close = 100*(result['pooled']-result['after']) <= 2*result['n']
    return dict(strict_gain=gain, within_two_pp=close, passed=gain and close)


def study(fit, dev, test, original, edge, cert=None):
    primary = cert is not None
    centers = templates(fit)
    groups = dict(fit=fit, design=dev[:512], service=dev[512:640], validation=dev[640:])
    seen = {k: {x for x, _ in rows} for k, rows in groups.items()}
    known = set.union(*seen.values())
    check(len(known) == sum(map(len, seen.values())), 'split collision')
    overlap = {k: sum(x in inputs for x, _ in test) for k, inputs in seen.items()}
    overlap.update(all=sum(overlap.values()), test_unique=len({x for x, _ in test}))
    encoded = list(map(expand, centers))

    def examples(rows):
        expanded = ((expand(x), y) for x, y in rows)
        return [([x ^ c for c in encoded], y) for x, y in expanded]

    pool = examples(groups['design'])
    h1, deleted, scores, row_table, fixed1, top = select(pool, False)
    h2, added, layers, table, fixed2, _ = select(pool, True)
    masks = [columns(m, False) for m in h1]
    fixed = columns(fixed1, False)
    if primary:
        demo = original['demo']
        check(centers == [int(c, 16) for c in demo['centers']] and
              scores == [r['scores'] for r in demo['stages'][:-1]] and
              masks == [int(r['mask'], 16) for r in demo['stages']] and
              fixed == int(original['accuracy']['one_shot']['mask'], 16), 'Pulse row choices')
    else:
        check(centers == [int(c, 16) for c in original['templates']] and
              masks+[fixed] == [int(m, 16) for m in original['masks'][:6]], 'transfer choices')
    endpoint = edge['quality']['stages'][-1]
    check(h2 == edge['history'] and layers == [r['scores'] for r in edge['stages']] and
          table == endpoint['fixed_scores'] and fixed2 == endpoint['fixed_mask'], 'Pulse II choices')
    result = dict(split={k: len(v) for k, v in groups.items()} | {'test': len(test)}, overlap=overlap,
                  row_search=dict(dropped_rows=[i+1 for i in deleted],
                      scores=[[[i+1, n] for i, n in stage] for stage in scores],
                      design_before=hits(pool, FULL), design_after=hits(pool, masks[-1]),
                      pooled_best=top, pooled_candidates=len(row_table), pooled_ties=sum(n == top for _, n in row_table),
                      matched_best_mask=fixed == masks[-1]),
                  support=support(centers, masks[-1], cert), layers=added, pulse1={}, pulse2={})
    evaluations = {'test': test}
    if primary:
        evaluations['validation'] = groups['validation']
    for name, rows in evaluations.items():
        sample = examples(rows)
        subsets = {name: sample}
        if name == 'test':
            subsets['unseen'] = [s for (x, _), s in zip(rows, sample, strict=True) if x not in known]
        for label, data in subsets.items():
            result['pulse1'][label] = accuracy(data, masks[-1], fixed)
            result['pulse2'][label] = accuracy(data, columns(h2[-1], True), columns(fixed2, True))
        chosen = result['pulse2'][name]
        chosen.update(gate(chosen))
        ref = endpoint[name]
        check([chosen[k] for k in ('n', 'before', 'after', 'pooled', 'gain', 'loss', 'changed', 'passed')] ==
              [ref['n'], ref['baseline_correct'], ref['correct'], ref['fixed_correct'],
               *[ref['vs_baseline'][k] for k in ('gain', 'loss', 'disagree')], edge['gates'][name]],
              'Pulse II quality')
        for field, selected in [('predictions', h2[-1]), ('fixed_predictions', fixed2)]:
            check(predict(sample, columns(selected, True)) == list(map(int, ref[field])), 'Pulse II row order')
        if name == 'test':
            labels = [y for _, y in test]
            history = [predict(sample, m) for m in masks]
            correct = [sum(x == y for x, y in zip(stage, labels, strict=True)) for stage in history]
            saved = original['accuracy']['test_hits'] if primary else original['correct']
            check(correct == saved[:5], 'Pulse test scores')
            result['row_search']['test_correct'] = correct
        if primary and name == 'test':
            check([hits(subsets['unseen'], m) for m in masks] == original['accuracy']['unseen_hits'][:5],
                  'Pulse unseen scores')
            exact = predict(sample, cert['mask'])
            check(exact == history[0], 'exact support predictions')
            i = next(i for i, y in enumerate(labels) if history[0][i] == y != history[4][i])
            x, y = test[i]
            distances = [((x ^ c) & masks[-1]).bit_count() for c in centers]
            result['example'] = dict(index=i, number=i+1, pixels=f'{x:016x}', label=y,
                predictions=[p[i] for p in history], exact=exact[i],
                tied=[k for k, d in enumerate(distances) if d == min(distances)],
                distance=min(distances), in_training=x in known)
    return result


def collect():
    paths = ('pulse/data/optdigits.tra.zlib', 'pulse/data/optdigits.tes.zlib', 'pulse/data/semeion.data.zlib',
             'pulse/PROTOCOL.md', 'pulse/TRANSFER.md', 'pulse/lock.json', 'edgepulse/PROTOCOL.md',
             'edgepulse/lock.json', 'pulse/results.json', 'pulse/support.json', 'pulse/transfer.json',
             'edgepulse/results.json')
    raw = {k: (ROOT/k).read_bytes() for k in paths}
    sources = {k: sha256(v).hexdigest() for k, v in raw.items()}
    lock = json.loads(raw['edgepulse/lock.json'])
    check(lock['max_loss_pp'] == 2 and all(sources[k] == lock['inputs'][k]
          for k in (*paths[:3], 'pulse/lock.json', 'edgepulse/PROTOCOL.md')), 'frozen sources')
    training, test, other = [zlib.decompress(raw[k]).splitlines() for k in paths[:3]]
    train, raw_train = optical(training)
    held, raw_test = optical(test)
    fit = train[:3000]
    old = {x for x, _ in fit}
    remaining = {}
    for x, y in train[3000:]:
        if x not in old:
            remaining.setdefault(x, y)
    dev = ordered(remaining, b'pulse v1 2026-12-22')
    check((len(train), len(dev), len(held)) == (3823, 792, 1797), 'Optical size')
    windows = [dev[i:i+128] for i in range(0, 512, 128)] + [dev[i:i+32] for i in range(512, 640, 32)]
    check([sha256(b''.join(x.to_bytes(8, 'little')+bytes([y]) for x, y in group)).hexdigest()
           for group in windows+[dev[640:]]] == lock['split'], 'Optical split')
    edge = json.loads(raw['edgepulse/results.json'])['data']
    opt = study(fit, dev, held, json.loads(raw['pulse/results.json']), edge['optical'],
                json.loads(raw['pulse/support.json']))
    opt['overlap']['raw_distinct_vectors'] = len(raw_train & raw_test)
    rows = semeion(other)
    sem = study(rows[:640], rows[640:1280], rows[1280:], json.loads(raw['pulse/transfer.json']), edge['semeion'])
    passed = all(result['pulse2'][key]['passed'] for result, key in
                 [(opt, 'validation'), (opt, 'test'), (sem, 'test')])
    return dict(sources=sources, optical=opt, semeion=sem, pulse2_gate=passed)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    report = collect()
    if parser.parse_args().write:
        PATH.write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
    check(json.loads(PATH.read_bytes()) == report, 'handwriting summary drift')
    for key in ('optical', 'semeion'):
        print(key, report[key]['overlap'], report[key]['pulse2']['test'])
    print('Pulse II passed all three accuracy checks:', report['pulse2_gate'])
