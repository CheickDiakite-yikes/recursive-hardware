"""No host-supplied solutions. Rerun both software arms in a common original core."""
import json,random,sys
from pathlib import Path
from itertools import product
from math import comb
from statistics import median
from bootstrap.isa import read_guest
from frontier.study import stage
from tools.record import Run,save,sha,require
from .chip import triple,execute
from .loop import packed,tasks,verify_choice
from .solver import value,vocabulary
from .exchange import residual


def compile_engine(r):
    args=['zig','cc','-target','riscv32-freestanding','-mcpu=generic_rv32','-mabi=ilp32',
          '-ffreestanding','-nostdlib','-fno-stack-protector','-fno-unroll-loops','-O3',
          '-mno-relax','-fomit-frame-pointer','-g0','-fno-jump-tables']
    r.call('compile',*args,'-Wl,-T,src/link.ld','src/start.S','shared/engine.c','-o',r.d/'guest.elf')
    r.call('extract','python3','-B','tools/flat.py',r.d/'guest.elf',r.d/'guest.bin')
    return dict(code=read_guest((r.d/'guest.bin').read_bytes()))


def streams():
    for label,ws in tasks():yield label,0,ws
    for q in [3,5,8,16]:
        for i in range(20):
            rng=random.Random(870000+100*q+i)
            words=rng.sample(list(product(range(1,q+1),repeat=3)),15)
            yield f'q{q}i{i}',q,{t:(rng.randint(1,12) if i%2 else 1) for t in words}


def compare(r,exe,paths,q,words):
    data=execute(r,exe,paths,*packed(words),limit=30000000)
    a,b=data['arms']
    require(not a['custom'] and not b['custom'],'custom leak')
    original=verify_choice(a,words)
    V=vocabulary(words,'flat')
    keys={triple(t)+(1<<30 if len(t)==3 else 0):t for t in V}
    e=b['events']
    require([j for j,_ in e]==[2,3,4,3,4,3,4,4,7],'emission')
    picked=[]
    gain=0
    for j in (1,3,5):
        picked.append(keys[e[j][1]])
        gain+=e[j+1][1]
        require(gain==value(words,set(picked)),'reduced value')
    v,h=residual(words,3)
    require(len(set(picked))==3 and v==gain==a['events'][-1][1]==e[-1][1] and e[-2][1]==h,'oracle')
    data.update(words=list(words.items()),summary=dict(q=q,kept=h,score=v,changed=set(original)!=set(picked),
        baseline=a['cycles'],optimized=b['cycles'],plans=comb(len(V),3),reduced=sum(comb(h,t) for t in range(4))))
    return data


def run(root,closed):
    root,closed=Path(root),Path(closed)
    init=closed/'base/complete.json'
    base=json.loads(init.read_text())
    exe=closed/'base'/base['attempt']/'obj/Vsystem'
    require(sha(exe)==base['files'][base['attempt']+'/obj/Vsystem'],'simulator')
    src={f:sha('shared/'+f) for f in ['loop.py','solver.py','exchange.py','engine.py','engine.c','chip.py']}
    src.update(init=sha(init))
    fresh=stage(root,'compiler',compile_engine,src)
    paths=[base['codes'][1],fresh['code']]
    rows={}
    for label,q,words in streams():
        item=stage(root,label,lambda r:compare(r,exe,paths,q,words),src)
        rows[label]=item['summary']
    save(root/'grid.json',rows)
    for q in [0,3,5,8,16]:
        ratios=[r['baseline']/r['optimized'] for r in rows.values() if r['q']==q]
        print(q,min(ratios),median(ratios),max(ratios),flush=True)


if __name__=='__main__':run(*sys.argv[1:])
