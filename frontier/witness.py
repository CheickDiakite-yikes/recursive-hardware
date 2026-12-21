"""Six synthetic RV32I words realizing the tight loss on the measured CPU."""
from pathlib import Path
import sys
from .study import Run,save,sha,require,hw,compile_guest,read_guest,BASES,image,oracle,collapse,unit
from bootstrap.isa import move, MASK, rewrite
from bootstrap.experiment import parse
from bootstrap.units import evaluate
import json
import struct

N=257


def imm(d,x,v,f=0):
    return ((v&4095)<<20)|(x<<15)|(f<<12)|(d<<7)|19


def words():
    def binary(y,f):
        return (y<<20)|(5<<15)|(f<<12)|(5<<7)|51
    return [imm(5,5,1),imm(5,5,3,1),binary(6,4),imm(5,5,2,5),binary(7,7),imm(5,5,-2)]


def wrap(body):
    # D, A, B, counter. Backedge enters the first instruction of the body.
    return [imm(5,0,11),imm(6,0,53),imm(7,0,1023),imm(8,0,N)]+body+[
        imm(8,8,-1),move((8<<15)|(1<<12)|99,-len(body)-1),
        (5<<20)|(10<<15)|(2<<12)|(28<<7)|35,111]


def reference():
    d=11
    for _ in range(N):
        d=(((((((d+1)<<3)&MASK)^53)>>2)&1023)-2)&MASK
    return d


def centered():
    s=Path('bootstrap/miner.c').read_text()
    return s.replace('U best = 0','U distance = ~0u, best = 0').replace(
        'if (score > best) {', '''U p=i+j+1, gap=(p>n?p-n:n-p);
            if (score>best || (score==best && gap<distance)) { distance=gap;''')


def selection(r,exe,solver,code,units,rule):
    profile=[N]*len(code)
    candidates=oracle(code,profile,len(units))
    def priority(row):
        i,n=divmod(row[0],256)
        return (-row[1], abs(2*i+n-len(code)) if rule=='center' else 0, i)
    site=min(candidates,key=priority)[0]
    im=r.d/'image.bin'
    im.write_bytes(image([solver,solver],code,profile))
    state=r.d/'state'
    r.call('boot',exe,state,-1,0,im)
    log=r.call('arm0',exe,state,0,5000000,r.d/'ops.bin')
    es=[list(map(int,l.split()[1:])) for l in log.splitlines() if l.startswith('E ')]
    expected=[(2,0)]+[(e,v) for row in candidates for e,v in zip((3,4),row)]+[(7,site)]
    require([(e,v) for e,v,*_ in es]==expected and not (r.d/'ops.bin').stat().st_size,'tie rule')
    return es[-1][1]


def execution(log,ops,path,base,units,expected_hits):
    events=[list(map(int,l.split()[1:])) for l in log.splitlines() if l.startswith('E ')]
    require([(e,x) for e,x,*_ in events]==[(2,0),(7,reference())],'wrong loop result')
    m,=[list(map(int,l.split()[1:])) for l in log.splitlines() if l.startswith('M ')]
    require(m[0]==m[2]-m[1]==events[-1][2] and m[4]==m[5]==sum(expected_hits),'cycles')
    hits=[0]*len(units)
    for issue,retire,pc,op,a,b,z in struct.iter_unpack('<7I',ops):
        i=op>>25
        require(base<=pc<base+4*len(path) and path[(pc-base)//4]==op,'bad opcode')
        require(issue<retire<m[0] and z==evaluate(units[i]['expr'],a,b,units),'bad output')
        hits[i]+=1
    require(hits==expected_hits,'uses')
    return dict(cycles=m[0],retired=m[3],hits=hits,result=reference())


def run(root,src,rule):
    r=Run(root)
    if rule=='first':
        solver=compile_guest(r,'-O3')
    else:
        c=r.d/'center.c'
        c.write_text(centered())
        args=['zig','cc','-target','riscv32-freestanding','-mcpu=generic_rv32','-mabi=ilp32',
              '-ffreestanding','-nostdlib','-fno-stack-protector','-fno-unroll-loops',
              '-O3','-mno-relax','-fomit-frame-pointer','-g0','-fno-jump-tables']
        r.call('compile',*args,'-Wl,-T,src/link.ld','src/start.S',c,'-o',r.d/'guest.elf')
        r.call('extract','python3','-B','tools/flat.py',r.d/'guest.elf',r.d/'guest.bin')
        solver=read_guest((r.d/'guest.bin').read_bytes())
    base=src/'base/try0/obj/Vsystem'
    code=words()
    spans=[(i,i+1) for i in range(6)]
    units=[]
    for g in range(2):
        site=selection(Run(r.d/f's{g}'),base,solver,code,units,rule)
        units.append(unit(code,site))
        code,_,spans=collapse(code,[N]*len(code),spans,site,g)
    exe,result=hw(r,units)
    require(result['eligible'],'cap failure')
    paths=[wrap(words()),wrap(code)]
    im=r.d/'image.bin'
    im.write_bytes(image(paths,[],[]))
    state=r.d/'state'
    r.call('boot',exe,state,-1,0,im)
    stamp=sha(state)
    arms=[]
    for i,path in enumerate(paths):
        ops=r.d/f'ops{i}.bin'
        log=r.call(f'arm{i}',exe,state,i,5000000,ops)
        require(stamp==sha(state),'state modified')
        expect=[N*sum(w&127==43 and w>>25==j for w in path) for j in range(len(units))]
        arms.append(execution(log,ops.read_bytes(),path,BASES[i],units,expect))
    saving=arms[0]['retired']-arms[1]['retired']
    require(saving==N*(4 if rule=='first' else 3),'witness failed')
    result.update(code=code,rule=rule,arms=arms,spans=spans,checkpoint=stamp)
    save(r.d/'witness-run.json',result)
    print(rule,spans,saving,arms,flush=True)


if __name__=='__main__':
    for rule in ('first','center'):
        run(Path(sys.argv[1])/rule,Path(sys.argv[2]),rule)
