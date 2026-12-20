"""Commit inputs without passing any test outcomes to the analyst."""
from pathlib import Path
import json
from ring.packed.tasks import schedules,manifest,commitment
from ring.packed.study import load,sha,require,sources
from ring.rules.oracle import teacher

def lock():
    protocol=Path('ring/protocol')
    cfgpath=protocol/'confirm.json'
    cfg=load(cfgpath)
    dry=load(protocol/'dry.json')
    require(cfg['exclude_pilot']==dry['lineages'],'development ids')
    streams=schedules(cfg)
    require(len(streams)==len(cfg['lineages'])==96,'sample size')
    roots={s[0] for s in streams.values()}
    require(len(roots)==len(streams) and not roots.intersection(teacher(s,1)[0] for s in dry['lineages']),'root collision')
    def hashes(man):
        return {v for x in man.values() for v in x.values()}
    tests=hashes(manifest(cfg))
    require(not tests.intersection(hashes(manifest(dry))),'overlap')
    require(not tests.intersection(hashes(load('runs/ring/size01/tasks.json'))),'prototype overlap')
    named=['ring/protocol/confirmatory.md','ring/infer.py','ring/freeze.py','ring/protocol/dry.json','ring/protocol/size.json']
    return dict(inputs=dict(sources=sources(),protocol_sha=sha(cfgpath),cfg=cfg),
                protocol={k:sha(k) for k in named},manifest=commitment(cfg))

if __name__=='__main__':
    document=lock()
    with Path('ring/protocol/freeze.json').open('x') as f:
        print(json.dumps(document,indent=2,sort_keys=True),file=f)
    print('Locked SHA-256',sha('ring/protocol/freeze.json'))
