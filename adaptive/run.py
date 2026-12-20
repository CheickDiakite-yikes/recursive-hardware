import sys,json,random,struct,hashlib
from pathlib import Path
sys.path.insert(0,'tools')
from record import Run,require,save,sha
from oracle import BANK,optimum,validate
from fork import checkpoint
from functools import lru_cache

@lru_cache(None)
def solve(t):
    leaf,i=min(((x^t).bit_count(),i) for i,x in enumerate(BANK))
    d,s,h,l=optimum(t)
    return ((leaf<<24)|(255<<16)|i if leaf<=d+3 else ((d+3)<<24)|(s<<16)|(h<<8)|l),int(leaf>3)
def stream(seed,p,n):
    gen=random.Random(seed)
    out=[]
    while len(out)<n:
        if gen.random()<p: t=gen.getrandbits(32)
        else:
            t=gen.choice(BANK)
            for j in gen.sample(range(32),gen.randint(1,3)): t^=1<<j
        if t not in out: out.append(t)
    return out

def scores(x,y,known):
    def gain(op):
        if op&known:return 0
        if op==1:return 15*((0 if known&2 else x)+(0 if known&4 else y))
        return (x if op==2 else y)*(1 if known&1 else 16)
    ranked=[(gain(op),-op) for op in (1,2,4)]
    best,neg=max(ranked)
    return [(4,x),(5,y)]+[(6,(op<<24)|gain(op)) for op in (1,2,4)]+[(7,-neg if best else 0)]

def compile_guest(r,kind,flags):
    src=Path('src/designer.c').read_text()
    src=src[:src.index(' for(U k=1;')]+Path(f'adaptive/{kind}.inc').read_text()+src[src.index(' /* Dynamic'):]
    c=r.d/f'{kind}.c'
    c.write_text(src)
    dest=r.d/(kind+('sw' if flags else 'lut'))
    sh=dest.with_suffix('.sh')
    sh.write_text(Path('tools/firmware.sh').read_text().replace('src/designer.c',str(c)))
    r.call(dest.name,'sh',sh,dest,*flags)
    return dest.with_suffix('.bin')

def ex(m):
    p=base/f'core{m}'
    done=json.loads((p/'done.json').read_text())
    exe=Path(done['data']['exe'])
    require(sha(exe)==done['files'][str(exe.relative_to(p))] and done['data']['fits'],'exe')
    return exe

def simulate(r,exe,meta,tag,mode,B,short=False):
    require(sha(r.d/'checkpoint')==meta['checkpoint'] and sha(exe)==meta['exe'],'fork')
    raw=r.call(tag,exe,r.d/'checkpoint',mode,B)
    ev=[]; times=[]; ops=[]; ms=[]
    for line in raw.splitlines():
        k,*v=line.split();v=list(map(int,v))
        if k=='M':ms.append(v)
        elif k=='E':ev.append(tuple(v[:2]));times.append(v[2])
        elif k=='X':
            t,u,pc,op,a,b,z,d=v
            require(t<u and d and op&mode and z=={1:a,2:a^b,4:a&b}[op].bit_count(),'pcpi')
            ops.append(op)
        else:raise ValueError(k)
    m,=ms
    c,start,end,ret,acc,custom,reads,writes,fetch,wait=m
    ts=meta['tasks']; known=meta['inherited']
    x=35*len(ts)
    y=175*(len(ts) if short else sum(solve(t)[1] for t in ts))
    decisions=[] if short else [(3,solve(t)[0]) for t in ts]
    expected=[(2,0)]+decisions+scores(x,y,known)
    complete=ev==expected
    require(ev==expected[:len(ev)] and times and times[0]==0 and times==sorted(set(times)),'oracle')
    require(end-start==c and 0<c<=B and (c==times[-1] if complete else c==B),'time')
    require(wait==0 and len(ops)==custom and 0<ret<=c and fetch,'stall')
    if complete:
        counts={op:ops.count(op) for op in [1,2,4]}
        require(acc==custom and counts[2]==(x if mode&2 else 0) and counts[4]==(y if mode&4 else 0)
                and counts[1]==(x+y-counts[2]-counts[4] if mode&1 else 0),'custom mapping')
    result=dict(checkpoint=meta['checkpoint'],mode=mode,events=ev,times=times,cycles=c,custom=custom,expanded=y//175,
                winner=ev[-1][1] if complete else None,digest=hashlib.sha256(json.dumps(ev).encode()).hexdigest())
    save(r.d/(tag+'.json'),result)
    return result

def one(path,fw,m,ts,known,short=False):
    r=Run(path);exe=ex(m)
    return simulate(r,exe,checkpoint(r,exe,fw,ts,known),'run',m,2000000,short)

def fork(path,ts,known,prev,seed):
    r=Run(path);exe=ex(known)
    meta=checkpoint(r,exe,fw,ts,known)
    order=[('on',known),('off',prev)]
    random.Random(seed).shuffle(order)
    fixed={k:simulate(r,exe,meta,'fixed_'+k,m,2000000) for k,m in order}
    a,b=fixed['on'],fixed['off']
    require(a['winner'] is not None and a['digest']==b['digest'],'mismatch')
    timed={k:simulate(r,exe,meta,'timed_'+k,m,B) for k,m in order}
    for k in timed:
        require(timed[k]['cycles']==min(B,fixed[k]['cycles']) and timed[k]['events']==fixed[k]['events'][:len(timed[k]['events'])],'drift')
    return dict(case=path.name,parent=known,previous=prev,winner=a['winner'],expanded=a['expanded'],
                fixed={k:v['cycles'] for k,v in fixed.items()},custom={k:v['custom'] for k,v in fixed.items()},
                timed={k:[v['winner'],v['cycles']] for k,v in timed.items()})
if __name__=='__main__':
    base=Path(sys.argv[1]);r=Run(sys.argv[2]);d=r.d
    cfg=json.loads(Path('adaptive/plan.json').read_text()); B=cfg['deadline']
    save(d/'inputs.json',{str(p):sha(p) for p in [*Path('adaptive').glob('*.*'),base/'report.json',Path('tools/firmware.sh'),Path('src/designer.c')] if p.is_file()})
    short=compile_guest(r,'shortcut',['-DSWAR'])
    shortcut={}
    for p in sorted(base.glob('p*_g[12]')):
        state=json.loads((p/'attempt0/initial.json').read_text())
        a=one(d/('skip_'+p.name),short,0,state['tasks'],state['inherited'],True)
        ref=json.loads((p/'attempt0/fixed_off.json').read_text())
        require([list(v) for v in a['events'][-6:]]==ref['trace'][-6:],'shortcut mismatch')
        shortcut[p.name]=a['cycles']
    print('shortcut',shortcut,flush=True)
    tune={}
    for flags in ([],['-DSWAR']):
        code=compile_guest(r,'search',flags)
        tune[str(code)]=one(d/('tune'+code.stem),code,0,stream(82,.5,6),0)['cycles']
    fw=Path(min(tune,key=tune.get))
    print('tune',tune,flush=True)
    cases=[];seen=[];parents={}
    for seed,p in zip(cfg['parents'],cfg['probabilities']):
        prev=m=0
        for i in range(3):
            ts=stream(seed+i*cfg['stage_stride'],p,cfg['tasks']);seen+=ts
            path=d/f'p{seed}_g{i}'
            if i==0:
                a=one(path,fw,0,ts,0)
                parents[seed]=a['winner']
            else:
                a=fork(path,ts,m,prev,seed+i);cases.append(a)
            prev,m=m,m|a['winner']
            if prev==m:break
    val=stream(cfg['validation_seed'],cfg['validation_hard_probability'],12)
    old=json.loads((base/'inputs/done.json').read_text())['data']
    allts=val+seen+stream(82,.5,6)+old['validation']+sum(old['development'].values(),[])
    require(len(allts)==len(set(allts)),'duplicate functions')
    v={m:one(d/f'val{m}',fw,m,val,0) for m in cfg['controls']}
    require(len(set(a['digest'] for a in v.values()))==1,'val drift')
    costs={m:a['cycles'] for m,a in v.items()}
    for a in cases:
        m=a['parent']; w=a['winner']
        gain=1-costs[m|w]/costs[m]
        ok=bool(w and gain>=cfg['minimum'])
        C={k:(c if ok and win==w else B) for k,(win,c) in a['timed'].items()}
        a.update(gain=gain,ok=ok,C=C,effect=(C['off']-C['on'])/B)
        print(a['case'],m,a['expanded'],w,a['fixed'],ok,round(a['effect'],4))
    print('validation',costs)
    save(d/'report.json',dict(shortcut=shortcut,tune=tune,parents=parents,cases=cases,validation=costs,deadline=B))
