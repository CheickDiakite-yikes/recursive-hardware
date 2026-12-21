"""Can the time of the last proposal identify functional necessity once solutions overlap?"""
from copy import deepcopy
from collections import Counter
from pathlib import Path
import json,sys,tempfile,subprocess,random
from tools.record import require,sha,save
from .break_clock import Bundle,need
from unseen.tasks import candidate,IDENTITY,roll,ram
from unseen.inspect import parse,check
from unseen.compile import compiler
from unseen.study import lock


def build(base,i):
    rng=random.Random(986516+i)
    f=base['jobs'][0]['reference']
    symbol=next(k for k,t in enumerate(f) if len(set(t))==7)
    missing,=set(range(8))-set(f[symbol])
    left=[rng.sample(range(8),8) for _ in range(4)]
    left[symbol][missing]=left[symbol][(missing+1)%8]
    alternate=[[left[s][x] for x in t] for s,t in enumerate(f)]
    for t in [left,alternate]:require(sorted(len(set(col)) for col in t)==[7,8,8,8],'rank')
    for first in [32,2]:
        task=deepcopy(base)
        past=[IDENTITY]
        for g,j in enumerate(task['jobs']):
            if g==1:j['prim'][:2]=[left,alternate]
            j['prim']=[tuple(tuple(col) for col in t) for t in j['prim']]
            if g:
                target=first if g==1 else 0
                j['target']=target
                j['order']=[target]+[x for x in j['order'] if x!=target]
            goal=candidate(past,j['prim'],j['target'])
            j['reference']=goal
            if g==1:
                matches=[k for k in j['order'] if candidate(past,j['prim'],k)==goal]
                need(sorted(matches)==[2,32] and candidate(past,j['prim'],0)!=goal,'alias')
            j['examples']=[(w&32767)+(roll(goal,w,6)<<15) for w in j['examples']]
            past.append(goal)
        yield task


def run(root):
    cfg=lock()
    exe,fw=compiler(root,cfg['tests'])
    need(sha(fw)==cfg['firmware'],'firmware')
    code=fw.read_bytes()
    b=Bundle('evidence')
    rows=[]
    for i in range(64):
        b.load(f'eval/main-{i:02d}')
        task=json.loads(b.read('task.json'))
        if sorted(len(set(t)) for t in task['jobs'][0]['reference'])!=[7,8,8,8]:continue
        jobs=list(build(task,i))
        need(jobs[0]['jobs'][1]['reference']==jobs[1]['jobs'][1]['reference'],'same function')
        for v in (0,6):
            for t in jobs:
                with tempfile.TemporaryDirectory() as tmp:
                    d=Path(tmp)
                    (d/'ram').write_bytes(ram(code,t))
                    out=subprocess.run([exe,d/'ram',d,str(v),'400000',str(i),'1'],
                              timeout=20,check=True,capture_output=True,text=True).stdout
                    record=check(t,code,v,out,lambda name:(d/name).read_bytes(),400000,True)
                    need(record['verdict']==0,'failure')
                    boot,log,final=parse(out)
                    values=[]
                    for m in (0,1):
                        ev=log[1,m]['events']
                        need(ev[0][0]==3 and ev[1][0]==4 and ev[1][1]&255==12,'first proposal')
                        values.append(ev[1][2]-ev[0][2])
                    rows.append(dict(parent=i,version=v,winner=record['rows'][1]['winner'],timing=values,
                                     delta=values[0]-values[1],log=out,trace=record['rows'][1]['masks']))
    return rows


if __name__=='__main__':
    data=run(Path(sys.argv[1]))
    import zlib
    dest=Path('rewire/aliases.zlib')
    raw=json.dumps(data,sort_keys=True).encode()
    if '--write' in sys.argv:dest.write_bytes(zlib.compress(raw))
    else:need(zlib.decompress(dest.read_bytes())==raw,'alias replay')
    print(Counter((r['version'],r['winner'],r['delta']) for r in data))
