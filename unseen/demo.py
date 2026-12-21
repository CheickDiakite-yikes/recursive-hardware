"""Build a portable local replay. The browser needs no network and does no simulation."""
import json,sys
from tools.record import require
from .archive import Evidence
from .study import ROOT
from .inspect import parse,digest
from .twins import N


def payload():
    e=Evidence(ROOT/'twins.zip')
    f=Evidence(ROOT/'fault.zip')
    rows=[]
    for i in range(N):
        pair=[]
        for label in ('last','skip'):
            name=f'{label}-{i:02d}'
            r='twins/'+name+'/'
            cases=e.json(r+'complete.json')['strategies']
            a=cases['0']['rows'][3]
            arms=[]
            for m in range(3):
                trace=f.read(f'fault/{name}/try0/v8f{m}.out')
                _,log,(status,cost)=parse(trace.decode())
                events=log[3,7]['events']
                winner=next((v&255 for tag,v,*_ in events if tag==3 and v>>28==11),None)
                trials=[v>>16 for tag,v,t,*_ in events if tag==4 and v<1<<31 and t<next((x[2] for x in events if x[0]==3 and x[1]>>28==11),10**6)]
                arms.append(dict(id=winner,status=status,cost=cost,tried=len(trials)))
            pair.append(dict(arms=arms,mask=[a['masks'][str(m)]['emit'] for m in range(8)],
                             id=a['winner'],pre=digest(e.read(r+'try0/0/pre3'))[:14]))
        require(pair[0]['mask']==pair[1]['mask'] and [x['id'] for x in pair]==[44,40],'pair')
        rows.append(pair)
    return rows


if __name__=='__main__':
    rows=payload()
    dst=ROOT/'clocks.html'
    html=(ROOT/'template.html').read_text().replace('/*DATA*/',json.dumps(rows,separators=(',',':')))
    if '--write' in sys.argv:dst.write_text(html)
    else:require(html==dst.read_text(),'stale demo')
    print('All 32 pairs reproduced. Pair 00',rows[0])
