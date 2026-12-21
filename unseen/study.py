"""Lock first, draw second, run last. A new output folder can replay the same tasks."""
from pathlib import Path
import json,secrets,sys
from .experiment import FILES,run
from .inspect import STRATEGIES
from tools.record import save,require,sha

ROOT=Path('unseen')
LOCK=ROOT/'freeze.json'
DRAW=ROOT/'draw.json'
EXTRA=['unseen/study.py','unseen/PILOT.md','unseen/DECISIONS.md','shared/config.json']


def read(p):
    return json.loads(p.read_text())


def freeze():
    require(not LOCK.exists() and not DRAW.exists(),'already locked')
    development=Path('runs/unseen-dev3')
    rows=[read(development/f'dev-{i:02d}/complete.json') for i in range(8)]
    totals=[sum(r['strategies'][str(i)]['charged'] for r in rows) for i in range(len(STRATEGIES))]
    for r in rows:
        require(all(r['sources'][p]==sha(p) for p in FILES),'pilot revision')
        require(r['sources']['firmware']==rows[0]['sources']['firmware'],'pilot image')
    arms=dict(resident=[0,6,8],fixed=[1,2,3,4,5,7,9,10,11],programmable=list(range(12)))
    save(LOCK,dict(date='2026-12-21',panels=dict(main=64,chain=32,flat=32),cycles=400000,tests=32,
        programs=STRATEGIES,sets=arms,pilot_cycles=totals,
        winners={k:min(v,key=lambda i:(totals[i],i)) for k,v in arms.items()},
        draws=10000,bootstrap=824781,entry_floor=0.01,scalar_pair=[51,24],vector_pair=[0,0],
        firmware=rows[0]['sources']['firmware'],sources={p:sha(p) for p in FILES+EXTRA}))


def lock():
    config=read(LOCK)
    require(all(sha(p)==d for p,d in config['sources'].items()),'source drift')
    return config


def seed():
    d=read(DRAW)
    require(d['freeze']==sha(LOCK),'draw binding')
    return d['root']


def evaluate(root,hardware):
    cfg=lock()
    from .compile import compiler
    _,fw=compiler(hardware,cfg['tests'])
    require(sha(fw)==cfg['firmware'],'compiler output changed')
    run(root,hardware,seed(),cfg['panels'],cfg['tests'],cfg['cycles'])


if __name__=='__main__':
    if sys.argv[1]=='freeze':freeze()
    elif sys.argv[1]=='draw':
        lock()
        require(not DRAW.exists(),'already drawn')
        save(DRAW,dict(freeze=sha(LOCK),root=secrets.token_hex(32)))
    elif sys.argv[1]=='run':evaluate(*map(Path,sys.argv[2:4]))
    else:raise ValueError('freeze, draw or run')
