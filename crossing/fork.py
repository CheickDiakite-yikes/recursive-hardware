"""Run both continuations from one saved guest for each deliberately chosen history."""
from fractions import Fraction
from random import Random
from struct import pack_into
from pathlib import Path
import json,sys
from tools.record import require,sha,save
from shared.stage import stage
from .core import ALPHA,bits,FN
from .model import WORDS,JOBS,parse
from .archive import digest
from .odds import decide
from .frontier import literal
from .replay import checkpoint,arm,verify,load

LABELS=['AB','CD','EF','GH','IJ','KL','MN','OP']
TOKENS=WORDS[:16]+LABELS+WORDS[16:]
ROWS=json.loads(Path('crossing/all_paths.json').read_text())['graph']['choices']
TESTS=[(28,16,15,1),(36,16,15,1),(28,16,1,15),(36,16,1,15),(28,998,602,396),(28,998,604,394)]


def ins(i):
    return i<<25|10<<15|10<<7|43


def steps(first,path):
    box=first
    out=[]
    for m in path:
        new=literal(4,m)
        out.append(0 if new==box else 32*TOKENS.index(next(iter(box-new)))+TOKENS.index(next(iter(new-box))))
        box=new
    return out


def library():
    lines=[]
    asm=['.text']
    chars=''.join(LABELS)+''.join(WORDS[16:])
    codes=list(range(16))+[0]*16+[32+ALPHA.index(c) for c in chars]
    for kind,ctype,ids in [('write','writer',range(16,32)),('read','reader',codes)]:
        names=[]
        for j,i in enumerate(ids):
            name=f'{kind}_{j}'
            names.append(name)
            ret='void' if kind=='write' else 'U'
            lines.append(f'extern {ret} {name}(U);')
            asm.extend([f'.globl {name}',name+':',f'.word {ins(i)}','ret'])
        lines.append('static const '+ctype+' '+kind+'_slot[]={'+','.join(names)+'};')
    actions=[]
    for r in ROWS:
        mid=literal(4,r['prefix'][-1])
        actions.append(steps(set(WORDS[:16]),r['prefix'])+steps(mid,r['short'])+steps(mid,r['long']))
    for typ,name,values in [('U','bits[32]',list(map(bits,TOKENS))),('U','prices[20][2]',[r['cost'] for r in ROWS]),
                            ('unsigned short','steps[20][136]',actions)]:
        lines.append('static const '+typ+' '+name+'='+json.dumps(values).replace('[','{').replace(']','}')+';')
    return '\n'.join(lines)+'\n','\n'.join(asm)+'\n'


def build(r):
    h,s=library()
    (r.d/'library.h').write_text(h)
    (r.d/'lib.S').write_text(s)
    elf=r.d/'guest.elf'
    out=r.d/'guest.bin'
    r.call('compile','zig','cc','-target','riscv32-freestanding','-mcpu=generic_rv32','-mabi=ilp32',
           '-ffreestanding','-nostdlib','-fno-stack-protector','-fno-unroll-loops','-O3','-mno-relax',
           '-fomit-frame-pointer','-g0','-Wl,-T,src/link.ld','-I',r.d,'src/start.S',
           'crossing/fork.c',r.d/'lib.S','-o',elf)
    r.call('flat','python3','-B','tools/flat.py',elf,out)
    return dict(size=out.stat().st_size)


def operations(masks,types):
    current=WORDS[:16]
    state=list(range(8))*3
    for i,t in enumerate(current):yield ins(i+16),bits(t),0,0
    for mask,a in zip(masks,types,strict=True):
        new={s for j,s in enumerate(TOKENS) if mask>>j&1}
        if set(current)!=new:
            old,=set(current)-new
            t,=new-set(current)
            ix=current.index(old)
            current[ix]=t
            yield ins(ix+16),bits(t),0,0
        for i,w in enumerate(WORDS):
            parts=parse(w,new)
            for _ in range(JOBS[a][int(i>=16)]):
                x=state[i]
                for t in parts:
                    y=FN[t][x]
                    yield ins(32+ALPHA.index(t) if len(t)==1 else current.index(t)),x,0,y
                    x=y
                for c in w:state[i]=FN[c][state[i]]
                require(x==state[i],'composition')
    yield state


def prepare(fw,case):
    a,n,x,y=case
    image=bytearray(fw.ljust(32768,b'\0'))
    pack_into('<I',image,0x6800,n)
    image[0x6804+a]=1
    rng=Random(3157)
    for j,m in enumerate((x,y)):
        data=[1]*m+[0]*(n-m)
        rng.shuffle(data)
        image[0x6900+n*j:0x6900+n*(j+1)]=bytes(data)
    return image


def check(case,image,arms):
    a,n,x,y=case
    q=Fraction(1+(x if a==28 else y),n+2)
    pick=decide(ROWS,q)
    row=ROWS[pick]
    prefix=[]
    facts=[]
    for mode,(ev,raw) in enumerate(arms):
        types=[0]*a+[1]*(16+72*mode)+[0]*24
        masks=[65535]*a+[sum(1<<TOKENS.index(t) for t in literal(4,m)) for m in
                            row['prefix']+row['long' if mode else 'short']]
        require(len(masks)==len(types) and [v[0] for v in ev]==[2]+[3]*len(types)+[4]*24+[7]
                and masks==[v[1] for v in ev if v[0]==3] and ev[-1][1]==pick,'training or action')
        results=verify(raw,image,operations(masks,types))
        require([v[1] for v in ev if v[0]==4]==results,'final state')
        require(ev[-1][4]==len(raw)//28==16+a*208+row['cost'][mode],'charged work')
        edge=ev[a+16]
        prefix.append((ev[:a+17],raw[:28*edge[4]]))
        facts.append(dict(cycles=ev[-1][2],operations=ev[-1][4],raw=digest(raw)))
    require(prefix[0]==prefix[1],'future changed prefix')
    return dict(case=list(case),probability=str(q),choice=pick,distance=row['distance'],cycles_to_16=edge[2],
                prefix_ops=edge[4],prefix_sha=digest(prefix[0][1]),arms=facts)


def pair(r,exe,fw,case):
    image=prepare(fw.read_bytes(),case)
    checkpoint(r,exe,image)
    arms=[]
    for m in [0,1]:
        ev,_=arm(r,exe,m)
        arms.append((ev,(r.d/f'ops{m}.bin').read_bytes()))
    return dict(outcome=check(case,image,arms))


def run(root,hw):
    exe=load(hw,'bank')/'obj/Vsystem'
    sources={p:sha(p) for p in ['crossing/fork.py','crossing/fork.c','crossing/all_paths.json','crossing/frontier.py',
              'crossing/replay.py','crossing/odds.py','crossing/core.py','crossing/model.py','src/start.S','src/link.ld']}
    meta=json.loads((hw/'bank/complete.json').read_text())
    require(meta['eligible'] and sha(exe)==meta['files'][str(exe.relative_to(hw/'bank'))],'core')
    sources['sim']=sha(exe)
    stage(root,'build',build,sources)
    fw=load(root,'build')/'guest.bin'
    sources['binary']=sha(fw)
    rows=[]
    for i,case in enumerate(TESTS):
        r=stage(root,'pair'+str(i),lambda r:pair(r,exe,fw,case),sources)
        row=r['outcome']
        rows.append(row)
        print(i,row['probability'],row['distance'],row['prefix_ops'],[t['cycles'] for t in row['arms']],flush=True)
    return rows


if __name__=='__main__':run(*map(Path,sys.argv[1:]))
