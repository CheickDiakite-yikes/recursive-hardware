"""Serial staged pilot. Completed stages are immutable and hash-checked on resume."""
import json,sys,random,hashlib
from record import Path,Run,sha,require,save
from oracle import tasks,SMOKE
from fork import pair,arm,checkpoint
from hardware import build,prove,route
cfg=json.loads(Path('protocol/pilot.json').read_text())
root=Path(sys.argv[1])
root.mkdir(exist_ok=True,parents=True)
files=sorted(p for folder in ('src','rtl','tools','vendor','protocol') for p in Path(folder).glob('*') if p.is_file() and p.suffix not in ('.pyc',))
sources={str(p):sha(p) for p in files}
lock=root/'sources.json'
if lock.exists():require(json.loads(lock.read_text())==sources,'source drift, use fresh directory')
else:save(lock,sources)
def step(name,fn):
    dest=root/name
    finish=dest/'done.json'
    if finish.exists():
        evidence=json.loads(finish.read_text())
        for file,digest in evidence['files'].items():require(sha(dest/file)==digest,'changed stage')
        return evidence['data']
    dest.mkdir(exist_ok=True)
    r=Run(dest/('attempt'+str(len(list(dest.glob('attempt*'))))))
    data=fn(r)
    save(finish,dict(files={str(f.relative_to(dest)):sha(f) for f in r.d.rglob('*') if f.is_file()},data=data))
    print(name,str(data)[:200],flush=True)
    return data
def core(m):
    def make(r):
        exe=build(r,m)
        prove(r,m)
        routes=route(r,cfg['placements'])
        fits=all(a['mhz']>=cfg['min_clock_MHz'] and all(a[k]<=v for k,v in cfg['limits'].items()) for a in routes)
        return dict(exe=str(exe),fits=fits,routes=routes)
    return step('core'+str(m),make)
def tune(r):
    scores={}
    for key in ['lut','swar']:
        out=r.d/key
        r.call(key,'sh','tools/firmware.sh',out,*(['-DSWAR'] if key=='swar' else []))
        sub=Run(r.d/(key+'_test'))
        meta=checkpoint(sub,base,out.with_suffix('.bin'),[SMOKE],0)
        scores[key]=arm(sub,base,meta,'test',0)['cycles']
    return dict(scores=scores,fw=str(r.d/(min(scores,key=scores.get)+'.bin')))
base=core(0)['exe']
fw=step('tune',tune)['fw']
def single(r,m,ts,known):
    exe=core(m)['exe']
    meta=checkpoint(r,exe,fw,ts,known)
    a=arm(r,exe,meta,'run',m)
    return dict(cycles=a['cycles'],winner=a['winner'],semantic=a['semantic_sha'])
def draw(seed):return tasks(seed,cfg['task_count'])
streams={f'{s}.{i}':draw(s+i*cfg['stage_stride']) for s in cfg['parents'] for i in range(3)}
val=[t for s in cfg['validation'] for t in draw(s)]
allrows=sum(streams.values(),val[:])
require(len(set(allrows))==len(allrows),'duplicate streams')
step('inputs',lambda r:dict(development=streams,validation=val))
B=cfg['cycle_budget']
def branch(r,m,prev,ts,seed):
    exe=core(m)['exe']
    fixed,timed=pair(r,exe,fw,ts,m,m,prev,seed,B)
    return dict(parent=m,previous=prev,winner=fixed['on']['winner'],
                fixed={k:v['cycles'] for k,v in fixed.items()},
                timed={k:[v['winner'],v['cycles']] for k,v in timed.items()},
                custom={k:v['custom'] for k,v in fixed.items()})
pairs=[]
for seed in cfg['parents']:
    first=step(f'p{seed}_g0',lambda r:single(r,0,streams[f'{seed}.0'],0))
    prev,m=0,first['winner']
    for i in (1,2):
        if not m or m==prev:break
        case=f'p{seed}_g{i}'
        a=step(case,lambda r:branch(r,m,prev,streams[f'{seed}.{i}'],seed+i))
        pairs.append(dict(case=case,**a))
        prev,m=m,m|a['winner']
sham=step('sham',lambda r:branch(r,1,1,streams[f"{cfg['parents'][0]}.1"],cfg['sham_seed']))
require(sham['fixed']['on']==sham['fixed']['off'],'sham')
metrics={}
for m in [0,1,5,7,2,3,4,6]:
    data=step(f'val{m}',lambda r:single(r,m,val,0))
    metrics[m]=dict(**data,**core(m))
require(len(set(a['semantic'] for a in metrics.values()))==1,'validation divergence')
for a in pairs:
    m=a['parent'];child=m|a['winner']
    gain=1-metrics[child]['cycles']/metrics[m]['cycles']
    ok=bool(a['winner'] and metrics[child]['fits'] and metrics[m]['fits'] and gain>=cfg['min_gain'])
    costs={k:(c if ok and w==a['winner'] else B) for k,(w,c) in a['timed'].items()}
    a.update(child=child,validation_gain=gain,qualifies=ok,C=costs,effect=(costs['off']-costs['on'])/B)
legal=[m for m in metrics if metrics[m]['fits']]
report=dict(pairs=pairs,metrics=metrics,sham=sham,random=random.Random(cfg['random_seed']).choice(sorted(m for m in legal if m)),best=min(legal,key=lambda m:metrics[m]['cycles']),budget=B)
save(root/'report.json',report)
print(pairs)
