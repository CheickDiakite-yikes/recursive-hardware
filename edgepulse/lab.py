"""Freeze audited fork summaries and the live test vectors in an offline reader."""
import json
import sys
from .audit import ROOT,BUNDLE,Archive,RESULTS,require
from .report import REPORT
from .probes import WORDS,signature
from .run import key_for


def render():
    base = json.loads(RESULTS.read_bytes())
    rivals = json.loads(REPORT.read_bytes())
    service = json.loads((ROOT/'horizon.json').read_bytes())['data']
    final = json.loads((ROOT/'terminal.json').read_bytes())['data']
    a = Archive(BUNDLE)
    data = {}
    for k,d in base['data'].items():
        rival = rivals['data'][k]
        steps = []
        for g,st in enumerate(d['stages']):
            mask = st['start']
            m = a.meta[key_for(k,g,1,'wired',mask,mask)]
            require(m['stages']==[st],'fork changed')
            board = base['boards'][f"wired-{st['after']:02x}"]
            steps.append(dict(scores=st['scores'],choice=st['after'],mask=mask,
                hardware=m['arms']['0']['times'][0],generic=m['arms']['2']['times'][0],
                software=m['arms']['1']['times'][0],state=m['included']['state'],
                prior=d['marginals'][g-1]['previous'] if g else None,
                cells=board['routes'][0]['TRELLIS_COMB'],setup=board['cost_s'][0],
                correct=d['quality']['stages'][g+1]['test']['correct'] if k!='zero' else None))
        require(final[k]['history']==d['history'],'different terminal history')
        data[k]=dict(steps=steps,static=rival['wired_live_s'],live=rival['serial_live_s'],
                     horizon=service[k],lead=final[k]['schedules'][0]['lead_s'],
                     control=rival['full_score']['3']['0']['search'])
    evidence = dict(data=data,words=[f'{x:016x}' for x in WORDS],table=signature())
    return (ROOT/'lab.html.in').read_text().replace('@@EVIDENCE@@',json.dumps(evidence,separators=(',',':')))


if __name__=='__main__':
    out = ROOT/'lab.html'
    html = render()
    if sys.argv[1:]==['--write']:
        out.write_text(html)
    require(out.read_text()==html,'lab drift')
    print(out,'verified')
