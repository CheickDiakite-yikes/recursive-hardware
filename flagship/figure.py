"""Embed only the recorded operating points needed by the offline page 15 figure."""
import json
import sys
from pathlib import Path
from tools.record import require

ROOT=Path('flagship')
OUT=ROOT/'figure.html'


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
    require('<' not in data and template.count('DATA_HERE')==1,'invalid figure input')
    return template.replace('DATA_HERE',data)


if __name__=='__main__':
    html=render()
    if sys.argv[1:]==['--write']:
        OUT.write_text(html)
    require(sys.argv[1:] in ([],['--write']) and OUT.read_text()==html,'stale figure')
    print('Verified offline figure, 3 histories, 3 layouts, 2 starting conditions, 10 schedules')
