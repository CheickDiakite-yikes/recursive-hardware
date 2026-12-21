"""Frozen descriptive endpoint, separate from the measured cycle comparison."""
from pathlib import Path
from hashlib import sha256
import json,sys
from tools.record import require,save,sha
from .model import TRAIN,DEV,TEST,T,series,train,evaluate,report,simulate,interval

ROOT=Path('crossing')
LOCK=ROOT/'freeze.json'
NAMES=['PROTOCOL.md','study.py','model.py','core.py','guest.c','trainer.c','replay.py']
PANELS=['test','shuffle','short']


def digest(obj):
    return sha256(json.dumps(obj,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def frozen():
    parts={name:[digest(series(i,name)) for i in seeds]
           for name,seeds in [('train',TRAIN),('dev',DEV),*[(n,TEST) for n in PANELS]]}
    all_ids=sum(parts.values(),[])
    require(len(set(all_ids))==len(all_ids),'duplicate stream')
    files=[ROOT/n for n in NAMES]+list(map(Path,['turning/boxes.json','src/link.ld','src/start.S',
          'tools/flat.py','tools/record.py','tools/hardware.py','bootstrap/sim.cpp','rtl/system.v',
          'shared/stage.py','vendor/picorv32.v','bootstrap/experiment.py','shared/config.json']))
    return dict(streams=parts,sources={str(p):sha(p) for p in files},training=train(),repetitions=4,epochs=T)


def panel(name,tr):
    rows=[dict(seed=i,**evaluate(series(i,name),tr)) for i in TEST]
    results=report(rows)
    worst=min(rows,key=lambda r:1-r['learned']['total']/r['fixed'])
    totals={key:sum(r['learned'][key] for r in rows) for key in ['moves','losses','crossings']}
    return dict(rows=rows,report=results,worst=worst['seed'],totals=totals)


def main():
    lock=frozen()
    if sys.argv[1]=='freeze':
        require(not LOCK.exists(),'already frozen')
        save(LOCK,lock)
        return
    require(lock==json.loads(LOCK.read_text()),'different inputs')
    result=dict(freeze=sha(LOCK),panels={})
    for name in PANELS:
        p=panel(name,lock['training'])
        result['panels'][name]=p
        print(name,p['totals'],p['worst'])
        for key in ('fixed','follow','memoryless','no_loss','path','jump'):
            print(key,*(round(p['report'][key][k],6) for k in ('mean','lo','hi','wins','ties')))
    path=ROOT/'presses.json'
    if sys.argv[1]=='evaluate':
        require(not path.exists(),'already evaluated')
        save(path,result)
    else:require(json.loads(path.read_text())==result,'results changed')


if __name__=='__main__':main()
