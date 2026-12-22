"""Check printed results against the archives, independently of ReportLab."""
import json
import subprocess
from functools import lru_cache
from pathlib import Path

from pulse.data_model import test
from tools.record import require
from . import fault, probes, repeat
from .run import dataset


@lru_cache(maxsize=1)
def evidence():
    directory = Path('edgepulse')
    return ({k: json.loads((directory / (k + '.json')).read_bytes())
             for k in ('results', 'comparison', 'ticks', 'terminal', 'horizon')},
            fault.review(directory / 'fault.zip'), repeat.check()['counts'])


def check(raw):
    pages = [[' '.join(line.split()) for line in p.splitlines() if line.strip()]
             for p in raw.split('\f') if p.strip()]
    require(len(pages) == 15, 'report page count')
    results, faults, counts = evidence()
    primary, comparison = results['results'], results['comparison']
    a, b = primary['data'], comparison['data']
    ticks = results['ticks']
    service = results['horizon']['data']
    final = results['terminal']['data']
    digits = ('optical', 'semeion')
    cases = (*digits, 'zero')
    labels = ('Optical Digits', 'Semeion', 'Empty grids')
    prices = {k: final[k]['schedules'][0] for k in digits}
    x, y = a['optical'], b['optical']

    def row(page, *cells):
        line = ' '.join(map(str, cells))
        require(pages[page-1].count(line) == 1, 'printed row differs: '+line)

    def contains(page, phrase):
        require(phrase in ' '.join(pages[page-1]), f'page {page} missing {phrase}')

    def choices(key):
        old = a[key]['history']
        return [(x ^ y).bit_length()-1 for x, y in zip(old, old[1:])]

    for i in range(1, 16):
        contains(i, f'{i:02} / 15')
    contains(1, 'Building only the final circuit saved time')
    row(1, *(f"{prices[k]['repeated_s'] - prices[k]['once_s']:.2f} s" for k in digits))
    row(1, *(f'Handwritten {dataset(k)[1][0][0][1]}' for k in digits))
    # Check the example independently by walking the actual pairs.
    refs, design, _, _ = dataset('optical')
    bits, truth = design[0][0]
    scores = []
    for d, ref in enumerate(refs):
        mismatch = [(bits ^ ref) >> i & 1 for i in range(64)]
        count = sum(mismatch[i] != mismatch[32 + (i ^ 2)] for i in range(32))
        scores.append((sum(mismatch)+count, d))
        if d == truth:
            require(sum(mismatch) == 7 and count == 5, 'worked example changed')
    require(sorted(scores)[:2] == [(12, 8), (16, 5)], 'example scores')
    contains(2, 'a score of 12')
    contains(2, 'five, scores 16')
    for index, hits in x['stages'][0]['scores']:
        row(3, 'P'+str(index), hits, 'P'+str(index), 128)
    require(all(h == 128 for stage in a['zero']['stages'] for _, h in stage['scores']),
            'empty control scores')
    for case, label in zip(cases, labels, strict=True):
        row(3, label, *choices(case))
        require(all(m['delta'] == 76_800 and m['net_s'] < 0 for m in a[case]['marginals'])
                and b[case]['scalar']['paired_previous_minus_fresh_search'] == [49_920]*3,
                'constant advantage or sign changed')
    for timing in ticks['programs'].values():
        contains(4, f"{timing['step']} ticks")
        contains(4, f"{timing['saving']:,}")
    for action in ('Build each time', 'Build at the end'):
        row(5, action, *choices('optical'))
    for k, label in zip(digits, labels[:2], strict=True):
        row(5, label, 'Four builds', f"{prices[k]['repeated_s']:.2f} s")
        row(5, 'One build', f"{prices[k]['once_s']:.2f} s")
    contains(5, f"{prices['optical']['lead_s']:.2f} seconds behind")
    first, last = [x['quality']['stages'][i]['test'] for i in (0, 4)]
    changes = last['vs_baseline']
    for stage in (first, last):
        contains(6, f"{stage['correct']:,}")
    contains(6, f"{changes['disagree']} changed answers")
    row(6, changes['gain'], changes['loss'], changes['disagree']-changes['gain']-changes['loss'])
    examples = {}
    for i, ((_, digit), orig, new) in enumerate(zip(test(), first['predictions'],
                                                    last['predictions'], strict=True), 1):
        if orig != new:
            key = 0 if digit == int(new) else 1 if digit == int(orig) else 2
            examples.setdefault(key, (digit, orig, new, i))
    for j, title in enumerate(('Digit', 'First', 'Last', 'Test drawing')):
        row(6, *(f'{title} {examples[k][j]}' for k in range(3)))
    optical = service['optical']
    contains(7, f"{y['serial_live_s']*1000:.2f} milliseconds")
    contains(7, f"{optical['savings_s']*1000:.3f} milliseconds")
    for strategy in optical['vs_fixed'].values():
        contains(7, f"{strategy['batches']:,}")
    contains(8, '32')
    contains(9, f"{ticks['aligned_candidate_calls_per_program']:,} candidate calls")
    for i in range(4):
        row(9, f'G{i} to G{i+1}', f"{x['rebuilt']['software'][i]:,}",
            f"{x['fixed']['wired']['search'][i]:,}",
            f"{x['marginals'][i-1]['previous']:,}" if i else 'n/a',
            f"{x['rebuilt']['search'][i]:,}")
    for i in range(5):
        o, s = [a[k]['quality']['stages'][i] for k in digits]
        row(9, f'G{i}', o['validation']['correct'], f"{o['test']['correct']:,}",
            f"{o['test']['fixed_correct']:,}", s['test']['correct'], s['test']['fixed_correct'])
    for name, key in [('Basic counter', 'wired-00'), ('Optical G4', 'wired-27'),
                      ('Semeion G4', 'wired-69'), ('Full score, one tick', 'parallel-00'),
                      ('Two partial scores', 'split-00'), ('Full score, two ticks', None)]:
        runs = primary['boards'][key]['routes'] if key else comparison['serial_board']
        row(10, name, f"{max(t['TRELLIS_COMB'] for t in runs):,}",
            max(t['TRELLIS_FF'] for t in runs), f"{min(t['mhz'] for t in runs):.1f} MHz")
    for label, warm, cold, data in [('Build four times', 'repeated_s', 'cold_repeated_s', prices),
                                    ('Build once', 'once_s', 'cold_once_s', prices),
                                    ('Stay programmable', 'serial_live_s', 'serial_cold_s', b)]:
        row(11, label, *(f'{data[k][cost]:.5f}' for cost in (warm, cold) for k in digits))
    contains(11, ' and '.join(f"{prices[k]['fresh_once_s']:.2f}" for k in digits))
    minimum = min(p['cold_lead_s'] for k in digits for p in final[k]['schedules'])
    contains(11, f'{minimum:.2f} seconds')
    for typ, label in [('pack4', 'Save digit in 4 bits'), ('pack24', 'Save digit in 24 bits'),
                       ('direct', 'Save digit separately')]:
        row(11, label, *(f"{service[k]['cycles'][typ][d]:,}"
                         for k in digits for d in ('wired', 'serial')))
    contains(11, f"{optical['saving_per_batch_cycles']:,} ticks")
    contains(12, f"{faults['single_fault_trials']:,} trials")
    contains(12, f'{256**2:,} requested and installed pairs')
    good, bad = probes.table((1 << 32) | 65_281)[1:3]
    row(12, 'One false reply', bad, good, bad, 'Correctly rejected')
    row(12, 'Two false replies', good, good, bad, 'Wrongly accepted')
    for i, word in enumerate(comparison['verification']['probes'], 1):
        w = int(word, 16)
        row(13, i, word, w.bit_count(), *(probes.layer(w, j) for j in range(8)))
    contains(13, f'{256*4*255:,} ways')
    for k, label in zip(digits, labels[:2], strict=True):
        row(14, label, *(f"{-m['net_s']:.2f}" for m in a[k]['marginals']))
        for name, v in final[k]['event_lead_cycles'].items():
            require(v['earlier'] == v['n'], 'late event')
            number = 'four' if v['n'] == 4 else str(v['n'])
            contains(14, f"{number} {name}")
        contains(14, f"{a[k]['fixed'][a[k]['fastest_fixed']]['after_start_s']:.3f} seconds")
        require(round(a[k]['native_s']*1e6) == 6, 'Mac comparison')
    contains(14, f"{x['marginals'][0]['saved_s']:.6f} seconds")
    contains(15, f"{counts['checkpoints']} checkpoints, {counts['transcripts']} traces, "
             f"{counts['firmware']} programs and {counts['bitstreams']} chip configuration files")


if __name__ == '__main__':
    raw = subprocess.check_output(['pdftotext', '-layout', 'output/pdf/pulse-ii.pdf', '-'],
                                  text=True, timeout=15)
    check(raw)
    pages = raw.split('\f')
    probes_to_break = [(1, '36.34'), (2, 'scores 16'), (3, '91'), (4, '49,920'),
                       (5, '87.20'), (6, '1,397'), (7, '273,700'), (8, '32'),
                       (9, '69,120'), (10, '2,303'), (11, '69,961'), (12, '1,536'),
                       (13, '261,120'), (14, '8.63'), (15, '99')]
    for page, token in probes_to_break:
        edited = pages.copy()
        require(token in edited[page-1], 'mutation missed '+token)
        edited[page-1] = edited[page-1].replace(token, '0.00')
        try:
            check('\f'.join(edited))
        except ValueError:
            continue
        raise ValueError('modified report accepted '+token)
    print('15 pages checked against saved data. Rejected a deliberate change on every page.')
