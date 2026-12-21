"""Bind a replayable draw to measured pilot, test code, constraints and protocol."""
from pathlib import Path
from tools.record import sha,save,require
from .build import FILES,experiment
import json,secrets,sys
BASE=Path('rewire')
PLAN=BASE/'freeze.json'
DRAW=BASE/'draw.json'

def read(p):return json.loads(p.read_text())

def params():
    p=read(PLAN)
    require(all(sha(k)==v for k,v in p['files'].items()),'drift')
    d=read(DRAW)
    require(d['commitment']==sha(PLAN),'seed')
    return p,d['seed']


if __name__=='__main__':
    if sys.argv[1]=='freeze':
        require(not PLAN.exists(),'locked')
        p=dict(files={k:sha(k) for k in FILES+['rewire/PROTOCOL.md','rewire/study.py']},
              lineages=6,stages=3,placements=[7,19,41],deadline=400000,setup_s=120,hz=25000000,
              bandwidth=10000000,restart_s=0.01,bootstrap=911704,replicates=10000)
        save(PLAN,p)
    elif sys.argv[1]=='draw':
        require(not DRAW.exists(),'already drawn')
        save(DRAW,dict(commitment=sha(PLAN),seed=secrets.token_hex(32)))
    elif sys.argv[1]=='run':
        p,seed=params()
        experiment(Path(sys.argv[2]),seed,p['lineages'],p['stages'],p['placements'],p['deadline'])
    else:raise ValueError('freeze, draw or run')
