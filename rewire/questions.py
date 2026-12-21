"""Locked test of an adaptive probe choice, with RTL replays on every rescued case."""
import sys,time,json,secrets
from pathlib import Path
from tools.record import save,require,sha
from .study import BASE,read
from .model import initial,job,reference,rand,pack,relay,image,digest
from .capacity import rectangles
from .dual import setup
from .build import stage
from .verify import verify
from .dual_audit import cardinality

LOCK=BASE/'probe-lock.json'
DRAW=BASE/'probe-seed.json'


def make(seed,i):
    a=initial(seed,i)
    for g in range(1,5):
        try:t=job(seed,i,g,a,True)
        except ValueError as e:
            require(str(e)=='not enough distinct candidates','unexpected stop')
            return g,a
        a=[v for k,v in reference(t)[0] if k==6]
    return 5,a


def recover(seed,i,a):
    rng=rand(seed,i,4)
    work=[[rng.getrandbits(32),rng.getrandbits(32)] for _ in range(128)]
    old=rng.sample(range(32),12)
    parts=rectangles(a,range(32))
    draws=[]
    for _ in range(2000):
        js=rng.sample(range(32),rng.randint(16,23))
        word=0
        for j in js:word|=parts[j]
        draws.append((pack(js),word))
    def mask(js):return sum(0xffffffff<<(32*j) for j in js)
    graphs={x for m,x in draws}
    def size(v):return len({v&x for x in graphs})
    n=sum(bool(x) for x in parts)
    observed=size(mask(old))
    require(observed<24,'was repair necessary?')
    info=dict(original=observed,possible=len(graphs),live=n,selected=[],usable=False)
    if len(graphs)<24:return info,None
    selected=[]
    for _ in range(12):
        score,neg=max((size(mask(selected+[j])),-j) for j in range(32) if j not in selected)
        selected.append(-neg)
        if score>=24:break
    info['selected']=selected
    if score<24:return info,None
    probes=(selected+[x for x in old if x not in selected])[:12]
    choices={}
    for k,(m,x) in enumerate(draws,1):
        choices.setdefault(x&mask(probes),m)
        if len(choices)==24:break
    gates=list(choices.values())
    require(len({tuple(relay(a,1<<j,m) for j in probes) for m in gates})==24,'observation collision')
    answer=rng.choice(gates)
    demos=[[1<<j,relay(a,1<<j,answer)] for j in probes]
    info.update(usable=True,last=k)
    return info,dict(index=i,generation=4,rows=a,fixed=True,work=work,order=gates,demos=demos,rejected_draws=k-24)


def record(seed,i,fw,invoke):
    start=time.perf_counter_ns()
    g,a=make(seed,i)
    data=dict(index=i,stop=g,setup_ns=time.perf_counter_ns()-start)
    if g!=4:return data
    start=time.perf_counter_ns()
    info,t=recover(seed,i,a)
    data.update(info,extra_ns=time.perf_counter_ns()-start)
    data['count']=cardinality(a,range(32)) if data['live']<10 else None
    if t is not None:
        require(data['count'] is None or data['count']>=24,'veto contradiction')
        log=invoke(t)
        result=verify(t,fw,log,400000)
        data.update(cycles=result['total'],gate=result['gate'],tried=result['tried'])
    return data


def params():
    cfg=read(LOCK)
    require(all(sha(f)==h for f,h in cfg['sources'].items()) and read(DRAW)['lock']==sha(LOCK),'lock')
    return cfg['n'],read(DRAW)['root']


def run(root):
    n,seed=params()
    exe,files=setup(root)
    for i in range(n):
        def trial(r):
            def emit(t):
                f=r.d/'ram.bin'
                f.write_bytes(image(t,files[0]))
                return r.call('sim',exe,f,r.d/'pre',t['order'][0],400000,timeout=20)
            return record(seed,i,files[0],emit)
        out=stage(root,f'probe{i:03d}',trial,dict(lock=sha(LOCK),seed=seed,i=i,exe=sha(exe),fw=digest(files[0])))
        if out['stop']==4:print(i,out['possible'],out['selected'],out.get('cycles'),flush=True)


if __name__=='__main__':
    if sys.argv[1]=='freeze':
        require(not LOCK.exists(),'locked')
        files=list(read(BASE/'dual-lock.json')['sources'])+['rewire/PROBES.md','rewire/questions.py','rewire/dual_audit.py']
        save(LOCK,dict(n=512,sources={f:sha(f) for f in files}))
    elif sys.argv[1]=='draw':
        require(not DRAW.exists(),'sealed')
        save(DRAW,dict(lock=sha(LOCK),root=secrets.token_hex(32)))
    elif sys.argv[1]=='run':run(Path(sys.argv[2]))
