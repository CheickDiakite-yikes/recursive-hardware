"""Five exact policies, one implementation-independent score check per workload."""
import random,sys,json
from pathlib import Path
from itertools import product
from bootstrap.isa import read_guest
from frontier.study import stage
from tools.record import Run,save,require,sha
from .chip import execute,triple
from .loop import packed
from .solver import value,coverage,vocabulary
from .engine import streams
from .exchange import residual


def compile_variant(r,i):
    args=['zig','cc','-target','riscv32-freestanding','-mcpu=generic_rv32','-mabi=ilp32',
          '-ffreestanding','-nostdlib','-fno-stack-protector','-fno-unroll-loops','-O3',
          '-mno-relax','-fomit-frame-pointer','-g0','-fno-jump-tables','-DMODE='+str(i)]
    r.call('compile',*args,'-Wl,-T,src/link.ld','src/start.S','shared/prune.c','-o',r.d/'guest.elf')
    r.call('extract','python3','-B','tools/flat.py',r.d/'guest.elf',r.d/'guest.bin')
    return read_guest((r.d/'guest.bin').read_bytes())


def fresh():
    for q in [3,5,8,16]:
        for i in range(20):
            rng=random.Random(930000+100*q+i)
            words=rng.sample(list(product(range(1,q+1),repeat=3)),15)
            yield f'n{q}i{i}',q,{t:(rng.randint(1,12) if i%2 else 1) for t in words}


def check(arm,words,score,mode):
    e=arm['events']
    require(not arm['custom'] and [j for j,_ in e]==[2,3,4,3,4,3,4,4,7],'events')
    keys={triple(t)+(1<<30 if len(t)==3 else 0):t for t in vocabulary(words,'flat')}
    gain=0
    S=set()
    for j in (1,3,5):
        S.add(keys[e[j][1]])
        gain+=e[j+1][1]
        require(gain==value(words,S),'marginal')
    require(len(S)==3 and gain==e[-1][1]==score,'optimum')
    flag=e[-2][1]
    if mode==3:
        p=2*sorted(words.values(),reverse=True)[2]
        bound=max(sum(min(x,max(0,p-x)) for w,x in words.items() if t in [w[:2],w[1:]])
                  for t in keys.values() if len(t)==2)
        require((flag==1)==(bound<=p),'certificate')
    elif mode<3:require(flag in [0,2],'unknown flag')
    else:require(flag==residual(words,3)[1],'residual')
    return [arm['cycles'],flag]


def compare(r,exe,codes,words,q,dev):
    score=coverage(words,3)['score']
    pairs=[]
    stats=[]
    for i in [0,2,4]:
        paths=[codes[i],codes[(i+1)%5]]
        pair=execute(Run(r.d/str(i)),exe,paths,*packed(words))
        stats.extend(check(a,words,score,(i+j)%5) for j,a in enumerate(pair['arms']))
        pairs.append(pair['checkpoint'])
    require(stats[0]==stats[5],'dispatch mismatch')
    return dict(checkpoints=pairs,summary=dict(q=q,dev=dev,score=score,stats=stats[:5]))


def run(root,closed,engine):
    root=Path(root)
    init=Path(closed)/'base/complete.json'
    base=json.loads(init.read_text())
    exe=Path(closed)/'base'/base['attempt']/'obj/Vsystem'
    require(sha(exe)==base['files'][base['attempt']+'/obj/Vsystem'],'simulator')
    eng=Path(engine)/'compiler/complete.json'
    src={f:sha('shared/'+f) for f in ['loop.py','solver.py','exchange.py','engine.py','prune.py','prune.c','chip.py']}
    src.update(init=sha(init),eng=sha(eng))
    rec=stage(root,'compiler',lambda r:dict(codes=[compile_variant(Run(r.d/str(i)),i) for i in range(4)]),src)
    codes=rec['codes']+[json.loads(eng.read_text())['code']]
    print([len(c) for c in codes],flush=True)
    rows={}
    for dev,gen in [(True,streams),(False,fresh)]:
        for label,q,w in gen():
            entry=stage(root,label,lambda r:compare(r,exe,codes,w,q,dev),src)
            rows[label]=entry['summary']
        print(dev,len(rows),flush=True)
    save(root/'grid.json',rows)


if __name__=='__main__':run(*sys.argv[1:])
