"""The simulated guest chooses definitions. The host implements and checks them."""
import json
import struct
import sys
from pathlib import Path
from bootstrap.experiment import source_hashes,fit,LIMITS
from bootstrap.isa import BASES,unit,read_guest,image,move,validate
from .stage import stage
from frontier.study import hw
from tools.record import Run,require,sha
from .solver import strict,value,coverage,greedy,parse,vocabulary

CFG=json.loads(Path('shared/config.json').read_text())
WORDS=strict(CFG)
POLICIES=['greedy','exact','prefix','suffix']


def keys():
    return {**source_hashes(),**{p:sha(p) for p in
            ('frontier/study.py','shared/config.json','shared/selector.c','shared/solver.py')}}


def triple(w):
    return sum(x<<(10*i) for i,x in enumerate(w))


def compile_code(r,id):
    args=['zig','cc','-target','riscv32-freestanding','-mcpu=generic_rv32','-mabi=ilp32',
          '-ffreestanding','-nostdlib','-fno-stack-protector','-fno-unroll-loops','-O3',
          '-mno-relax','-fomit-frame-pointer','-g0','-fno-jump-tables','-DPOLICY='+str(id)]
    r.call('compile',*args,'-Wl,-T,src/link.ld','src/start.S','shared/selector.c','-o',r.d/'guest.elf')
    r.call('extract','python3','-B','tools/flat.py',r.d/'guest.elf',r.d/'guest.bin')
    return read_guest((r.d/'guest.bin').read_bytes())


def execute(r,exe,paths,data,counts,limit=15000000):
    im=r.d/'image.bin'
    im.write_bytes(image(paths,data,counts))
    state=r.d/'state'
    r.call('boot',exe,state,-1,0,im)
    digest=sha(state)
    out=[]
    for i in [0,1]:
        trace=r.d/f'ops{i}.bin'
        log=r.call(f'arm{i}',exe,state,i,limit,trace)
        require(digest==sha(state),'state changed')
        rows={'E':[],'P':[],'M':[]}
        for line in log.splitlines():
            kind,*vals=line.split()
            rows[kind].append(list(map(int,vals)))
        m,=rows['M']
        events=rows['E']
        require(events[0][:3]==[2,0,0] and events[-1][0]==7,'markers')
        require(m[0]==m[2]-m[1]==events[-1][2] and m[-1]==0,'clock')
        pcs=dict(rows['P'])
        require(sum(pcs.values())==m[3],'pc counts')
        base=BASES[i]
        profile=[pcs.get(base+4*j,0) for j in range(len(paths[i]))]
        ops=list(struct.iter_unpack('<7I',trace.read_bytes()))
        require(m[4]==m[5]==len(ops)==sum(f for f,w in zip(profile,paths[i]) if w&127==43),'PCPI')
        out.append(dict(cycles=m[0],retired=m[3],custom=m[4],reads=m[6],writes=m[7],fetch=m[8],
                        profile=profile,events=[e[:2] for e in events],code_words=len(paths[i])))
    return dict(checkpoint=digest,image=sha(im),arms=out)


def decode(events):
    tokens={triple(t)+(1<<30 if len(t)==3 else 0):t for t in vocabulary(WORDS,'flat')}
    require(len(events)==8 and [i for i,x in events]==[2,3,4,3,4,3,4,7],'selection structure')
    S=[]
    score=0
    for j in [1,3,5]:
        t=tokens[events[j][1]]
        require(t not in S,'duplicate')
        S.append(t)
        score+=events[j+1][1]
        require(score==value(WORDS,set(S)),'false score')
    require(score==events[-1][1],'final value')
    return S


def choose(r,exe,codes):
    result={}
    for i in [0,2]:
        pair=execute(Run(r.d/str(i)),exe,codes[i:i+2],list(map(triple,WORDS)),list(WORDS.values()))
        for j,arm in enumerate(pair['arms']):
            plan=decode(arm['events'])
            if i+j==0:
                expected=[t['chosen'] for t in greedy(WORDS,3)[1]]
            elif i+j==1:
                expected=list(coverage(WORDS,3)['plan'])
            else:
                V=dict.fromkeys((w[:2] if j==0 else w[1:]) for w in WORDS)
                expected=sorted(V,key=lambda t:-value(WORDS,{t}))[:3]
            require(plan==expected and arm['custom']==0,'selector check')
            arm.update(plan=plan,checkpoint=pair['checkpoint'])
            result[POLICIES[i+j]]=arm
    return result


def base(r):
    exe,rec=hw(r,[])
    codes=[compile_code(Run(r.d/label),i) for i,label in enumerate(POLICIES)]
    rec.update(codes=codes,selection=choose(Run(r.d/'select'),exe,codes))
    return rec
