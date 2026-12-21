"""Offline viewer over verified measurements. Browser interaction never executes candidate RTL."""
import csv,struct,json
from .audit import Bundle,ROOT,Path,require,frozen
from .metrics import sequence
from .frontier import policy
from .data import filt

def records(name):
    with Path('drift/tables',name+'.csv').open() as f:return list(csv.DictReader(f))

def build():
    cfg=frozen()['cfg']
    a=Bundle(ROOT/'trials.zip')
    work={r['id']:r for r in records('trials')}
    early={r['key']:r for r in records('early')}
    cases={}
    for seed in cfg['seeds']:
        rows=[]
        for j in range(12):
            key=f's{seed}-{j:02}'
            r=work[key]
            cost={k:int(r[k]) for k in cfg['cores']}
            prev=rows[-1]['choice'] if j else None
            direct='d' if prev is None else 'd'+str(prev)
            cur=dict(id=key,choice=int(r['choice']),cost=cost,direct=cost[direct],first=int(r['first']),
                     quick=int(early[key]['d7']),cold=int(early[key]['d']),screen=[int(x) for x in r['race'].split(',')])
            if j:
                run=a.get(key+'/outcome.json')['runs'][direct]
                cur.update(checkpoint=run['checkpoint'],uses=run['2']['hits'],off=run['1']['events'],on=run['2']['events'])
            rows.append(cur)
        paths={}
        for cap in [2245,2260,2400]:
            p=policy(cfg['hardware'],cfg['training'],cap)
            paths[str(cap)]=sequence(rows,p['banks'],p['start'])
        cases[seed]=dict(rows=rows,paths=paths)
    examples=[]
    for j in range(36):
        key=f'uci{j:02}';r=work[key]
        data=list(struct.iter_unpack('<II',a.raw(key+'/held.bin')))
        winner=int(r['choice'])
        images=[]
        for t in range(0,len(data),2):
            raw=data[t:t+2]
            def grid(mode):
                return [(v if mode==0 else u if mode==1 else filt(winner,u)) for u,v in raw]
            images.append([grid(mode) for mode in range(3)])
        examples.append(dict(id=key,choice=winner,images=images,raw=int(r['raw']),after=int(r['race_loss'])))
    d=json.dumps(dict(cases=cases,examples=examples),separators=(',',':'))
    html=Path('drift/page.html').read_text().replace('/*PAYLOAD*/',d)
    Path('output').mkdir(exist_ok=True)
    Path('output/drift.html').write_text(html)
    a.close()
    print('32 synthetic streams, 352 transitions and 1728 image examples.')
if __name__=='__main__':build()
