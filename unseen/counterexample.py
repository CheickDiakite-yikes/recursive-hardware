"""Test aggregate time as a classifier of functional inheritance."""
from collections import Counter
from pathlib import Path
import json,sys
from tools.record import require,sha
from .archive import Evidence
from .study import lock,ROOT
from .tasks import ram,candidate,IDENTITY
from .twins import N,worlds,compare
from .inspect import digest,check
from .audit import ledger


def example(i):
    e=Evidence(ROOT/'twins.zip')
    left,right=[e.json(f'twins/{arm}-{i:02d}/complete.json')['strategies'] for arm in ('last','skip')]
    def vector(team,v):
        return [team[str(v)]['rows'][3]['masks'][str(m)]['emit'] for m in range(8)]
    return dict(pair=i,scalar=vector(left,0),vector=vector(left,6),right=vector(right,0),
                total=left['8']['charged'],final=[team['8']['rows'][3]['winner'] for team in (left,right)])


def audit(live=None):
    cfg=lock()
    fw=Evidence().read('home/binary/try0/guest.bin')
    e=Evidence(ROOT/'twins.zip')
    mismatches=Counter()
    rows=[]
    for i in range(N):
        records=[]
        for label,task in worlds(i):
            name=f'{label}-{i:02d}'
            root=f'twins/{name}/'
            rec=e.json(root+'complete.json')
            require(rec['sources']['twins']==sha('unseen/twins.py') and rec['sources']['firmware']==digest(fw)==cfg['firmware'],'frozen inputs')
            for f,h in rec['files'].items():require(digest(e.read(root+f))==h,'modified raw file')
            base=root+rec['attempt']+'/'
            require(ram(fw,task)==e.read(base+'image.bin') and json.loads(json.dumps(task))==e.json(base+'task.json'),'tampered task')
            past=[IDENTITY]
            for job in task['jobs']:
                reproducing=[k for k in job['order'] if candidate(past,job['prim'],k)==job['reference']]
                require(reproducing==[job['target']],'alternate representation in grammar')
                past.append(job['reference'])
            for v in range(12):
                got=check(task,fw,v,e.read(base+f'run{v}.out').decode(),
                          lambda f:e.read(base+str(v)+'/'+f),cfg['cycles'],v in (0,6))
                require(got==rec['strategies'][str(v)],'wrong summary')
            if live:require(json.loads((live/name/'complete.json').read_text())['strategies']==rec['strategies'],'fresh twin')
            records.append(rec)
        res=compare(*records)
        mismatches.update(res['mismatch'])
        rows.append(dict(pair=i,comparisons=res['pairs'],charged=[r['strategies']['8']['charged'] for r in records],
                         unequal=sum(res['mismatch'].values())))
    return dict(cases=rows,comparisons=sum(r['comparisons'] for r in rows),mismatches=dict(mismatches),
                host=ledger(e)['groups']['twins'],witness=example(0))


if __name__=='__main__':
    data=audit(Path(sys.argv[2]) if sys.argv[1:2]==['--live'] else None)
    path=ROOT/'twins.json'
    text=json.dumps(data,sort_keys=True,indent=2)+'\n'
    if '--write' in sys.argv:path.write_text(text)
    else:require(path.read_text()==text,'twin ledger')
    print(data['comparisons'],data['mismatches'],data['witness'])
