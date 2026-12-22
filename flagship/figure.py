"""Build the offline schedule calculator and the separate single-batch comparison."""
import json
import sys
from pathlib import Path
from tools.record import require

ROOT=Path('flagship')
OUT=ROOT/'figure.html'


def measurements():
    report=json.loads((ROOT/'matched/results.json').read_bytes())
    values=report['ticks']
    require(report['order']==['wired','serial'] and set(values)=={
        f'{case}-{gap}' for case in ('optical','semeion','zero') for gap in (1,2,3)
    },'batch scope')
    for row in values.values():
        require(set(row)=={'original','pack4','pack24','direct','best'} and
                all(len(pair)==2 and all(type(t) is int and 0<t<=40000 for t in pair)
                    for pair in row.values()),'batch values')
        require(row['best']==[min(row[k][i] for k in ('pack4','pack24','direct')) for i in (0,1)]
                ==[row['direct'][0],row['pack24'][1]], 'fastest methods')
        require([row[k][1]-row[k][0] for k in ('pack4','pack24','direct')]==[2884,-1596,1604]
                and [a-b for a,b in zip(row['pack24'],row['pack4'])]==[1600,-2880]
                and row['original'][1]<row['original'][0] and row['best'][0]<row['best'][1],
                'batch ranking')
    return values


def render():
    source=json.loads((ROOT/'service.json').read_bytes())
    cases={}
    for name,case in source['cases'].items():
        entries={}
        for row in case['layouts']:
            entries[row['seed']]={k:{'time':row[k]['totals_s'],
                                      'switch':row[k]['first_equal_batches_per_gap_for_programmable']}
                                  for k in ('warm','cold')}
        cases[name]=dict(batches=case['service_ticks'],prices=entries)
    data=json.dumps(cases,sort_keys=True,separators=(',',':'),allow_nan=False)
    template=(ROOT/'figure.html.in').read_text()
    batches=json.dumps(measurements(),sort_keys=True,separators=(',',':'),allow_nan=False)
    require('<' not in data+batches and template.count('DATA_HERE')==template.count('BATCH_HERE')==1,
            'invalid figure input')
    return template.replace('DATA_HERE',data).replace('BATCH_HERE',batches)


if __name__=='__main__':
    html=render()
    if sys.argv[1:]==['--write']:
        OUT.write_text(html)
    require(sys.argv[1:] in ([],['--write']) and OUT.read_text()==html,'stale figure')
    print('Verified 10 schedules and 45 separate single-batch comparisons.')
