"""Compare the rendered report with the archived numbers. No PDF writer needed."""
import json
from pathlib import Path
import subprocess
from tools.record import require
from . import fault, probes, repeat


def check(raw):
    pages = [p for p in raw.split('\f') if p.strip()]
    require(len(pages) == 10, 'report page count')
    primary = json.loads(Path('edgepulse/results.json').read_bytes())
    comparison = json.loads(Path('edgepulse/comparison.json').read_bytes())
    a, b = primary['data'], comparison['data']
    cases = ('optical', 'semeion', 'zero')
    labels = ('Optical Digits', 'Semeion', 'Blank control')

    def row(page, *cells):
        line = ' '.join(str(v) for v in cells)
        rows = [' '.join(t.split()) for t in pages[page-1].splitlines()]
        require(rows.count(line) == 1, 'printed row differs: '+line)

    def contains(page, phrase):
        require(phrase in ' '.join(pages[page-1].split()), 'missing '+phrase)

    row(1, *(f"{a[k]['marginals'][0]['delta']:,}" for k in cases))
    for case, name in zip(cases, labels, strict=True):
        old = a[case]['history']
        row(2, name, *(f'Layer {(x^y).bit_length()-1}' for x,y in zip(old,old[1:])))
        require(all(m['delta'] == 76_800 and m['net_s'] < 0 for m in a[case]['marginals'])
                and b[case]['scalar']['paired_previous_minus_fresh_search'] == [49_920]*3,
                'constant advantage or sign changed')
        if case != 'zero':
            t = b[case]
            row(4, name, f"{t['wired_target_s']:.4f}", f"{t['pack_only_s']:.3f}",
                f"{t['wired_live_s']:.2f}", f"{t['serial_live_s']:.5f}")
    x, y = a['optical'], b['optical']
    contains(1, f"{y['wired_live_s']:.2f} seconds")
    contains(1, f"{y['serial_live_s']*1000:.2f} milliseconds")
    contains(4, f"{y['wired_cold_s']:.2f} s rebuilt and {y['serial_cold_s']:.2f} s fixed")
    contains(3, '49,920 cycles')
    for i in range(4):
        row(3, f'G{i} to G{i+1}', f"{x['rebuilt']['software'][i]:,}",
            f"{x['fixed']['wired']['search'][i]:,}",
            f"{x['marginals'][i-1]['previous']:,}" if i else 'n/a',
            f"{x['rebuilt']['search'][i]:,}")
    for i in range(5):
        o, s = [a[k]['quality']['stages'][i] for k in cases[:2]]
        row(5, f'G{i}', o['validation']['correct'], f"{o['test']['correct']:,}",
            f"{o['test']['fixed_correct']:,}", s['test']['correct'], s['test']['fixed_correct'])
    changes = x['quality']['stages'][-1]['test']['vs_baseline']
    contains(5, f"got {changes['gain']} right")
    contains(5, f"missed {changes['loss']}")
    for reads in (1, 3):
        fees = y['full_score'][str(reads)]['0']['install']
        require(len(set(fees)) == 1, 'variable installation')
        contains(6, f'{fees[0]} cycles' if reads == 1 else f'{fees[0]} with three')
    contains(6, f'{256**2:,} requested and installed pairs')
    for i, word in enumerate(comparison['verification']['probes'], 1):
        w = int(word, 16)
        row(7, i, word, *(probes.layer(w, j) for j in range(8)))
    contains(7, f'{256*4*255:,} ways')
    c = repeat.check()['counts']
    contains(7, f"{c['checkpoints']} checkpoints, {c['transcripts']} traces, "
             f"{c['firmware']} programs and {c['bitstreams']} bitstreams")
    for name, key in [('Original count', 'wired-00'), ('Optical G4', 'wired-27'),
                      ('Semeion G4', 'wired-69'), ('All at once', 'parallel-00'),
                      ('Two partial answers', 'split-00'), ('Two-phase read', None)]:
        runs = primary['boards'][key]['routes'] if key else comparison['serial_board']
        logic = max(t['TRELLIS_COMB'] for t in runs)
        row(8, name, f'{logic:,}', max(t['TRELLIS_FF'] for t in runs),
            f"{min(t['mhz'] for t in runs):.1f} MHz", 'over' if logic > 2400 else 'fits')
    data = fault.review(Path('edgepulse/fault.zip'))
    contains(8, f"{data['single_fault_trials']:,} single-error")
    contains(8, f"{y['scalar']['keep_g0']['saved']['search']:,} search cycles")
    service = json.loads(Path('edgepulse/horizon.json').read_bytes())['data']['optical']
    for typ, label in [('pack4','Leave four bits for the digit'),
                       ('pack24','Leave twenty-four bits'),
                       ('direct','Remember the digit separately')]:
        trial = service['cycles'][typ]
        row(9, label, f"{trial['wired']:,}", f"{trial['serial']:,}",
            'Wired' if trial['wired'] < trial['serial'] else 'Programmable')
    contains(9, f"{service['vs_fixed']['repeated']['batches']:,} such batches")
    contains(9, f"{service['saving_per_batch_cycles']:,} cycles")
    final = json.loads(Path('edgepulse/terminal.json').read_bytes())['data']
    for case, label in zip(cases[:2],labels[:2],strict=True):
        p = final[case]['schedules'][0]
        row(10,label,f"{p['repeated_s']:.2f}",f"{p['once_s']:.2f}",
            f"{p['repeated_s']-p['once_s']:.2f}")


if __name__ == '__main__':
    raw = subprocess.check_output(['pdftotext', '-layout', 'output/pdf/pulse-ii.pdf', '-'],
                                  text=True, timeout=15)
    check(raw)
    for token in ['87.20', '1,397', '2,303', '1,536', '69,961', '36.34']:
        try:
            check(raw.replace(token, '0.00'))
        except ValueError:
            continue
        raise ValueError('modified report accepted '+token)
    print('Ten pages, all rendered data rows and six deliberate corruptions checked.')
