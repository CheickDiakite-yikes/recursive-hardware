"""Lower a fixed age/position rule to a pair of exits per reachable state."""
import json,sys
from pathlib import Path
from struct import pack
from tools.record import require,sha
from shared.stage import stage
from .replay import generate,writes,op,checkpoint,arm,verify,expected,load
from .model import series,simulate,delay,train,TEST

REPS=4


def minimize(policy):
    # Each state is the last capped context and the installed plan.
    states=[(-1,0)]
    exits=[]
    for c,i in states:
        row=[]
        for a in (0,1):
            ctx=min(c+1,a*8+7) if c//8==a else 8*a
            j=policy[ctx][i]
            require(abs(i-j)<=1,'unreachable action')
            if (ctx,j) not in states:states.append((ctx,j))
            row.append((i,j,states.index((ctx,j))))
        exits.append(row)
    group=[0]*len(states)
    while True:
        signatures=[tuple((i,j,group[d]) for i,j,d in row) for row in exits]
        unique=list(dict.fromkeys(signatures))
        refined=[unique.index(k) for k in signatures]
        if group==refined:break
        group=refined
    for s,row in enumerate(exits):
        require(all(unique[group[s]][a]==(i,j,group[d]) for a,(i,j,d) in enumerate(row)),'merge')
    return unique


def lower(table,rom,epochs):
    _,asm=generate(rom)
    lines=[asm,'.globl main','main:','li s3,65536','sw zero,4(s3)','lw s6,0(s3)','sw zero,8(s3)',
           'li s0,0x6800',f'li s1,{0x6800+epochs*4}','li s2,0x7500']
    if rom:lines.append('j fixed0')
    else:
        lines+=['li t0,1','beq s6,t0,shared','call init0','beqz s6,fixed0',
                'li t0,2','la s4,L0','beq s6,t0,online','la s4,F0',
                'online:','lw t0,0(s0)','mv a0,s2','slli t0,t0,3','add t0,t0,s4',
                'lw s4,0(t0)','lw t0,4(t0)','jalr ra,0(t0)','sw s5,12(s3)',
                'addi s0,s0,4','bne s0,s1,online','j finish','shared:','call init16','j fixed16']
    for i in ([0] if rom else [0,16]):
        lines+=[f'fixed{i}:',f'li s5,{i}',f'next{i}:','lw t0,0(s0)','mv a0,s2',
                f'bnez t0,b{i}',f'li a1,{7*REPS}',f'li a2,{3*REPS}',f'j call{i}',
                f'b{i}:',f'li a1,{6*REPS}',f'li a2,{5*REPS}',f'call{i}:',f'jal ra,run{i}',
                'sw s5,12(s3)','addi s0,s0,4',f'bne s0,s1,next{i}','j finish']
    lines+=['finish:']
    for j in range(24):lines+=[f'lw t0,{4*j}(s2)','sw t0,16(s3)']
    lines+=['sw s5,28(s3)','halt:','j halt']
    tables=[]
    targets={}
    if not rom:
        for label,policy in [('L',table),('F',delay(0))]:
            for idx,row in enumerate(minimize(policy)):
                tables+=[f'{label}{idx}:']
                for a,(i,j,d) in enumerate(row):
                    name=targets.setdefault((a,i,j),f'serve{len(targets)}')
                    tables.append(f'.word {label}{d},{name}')
        for (a,i,j),name in targets.items():
            lines.append(name+':')
            for code,bits in writes(i,j):
                lines+=[f'li t1,{bits}',f'.word {op(code,True)}']
            lines+=[f'li s5,{j}',f'li a1,{(7-a)*REPS}',f'li a2,{(3+2*a)*REPS}',f'j run{j}']
    return '\n'.join(lines+['.section .rodata','.balign 4']+tables)+'\n'


def build(r,table,rom,epochs):
    asm=r.d/'guest.S'
    asm.write_text(lower(table,rom,epochs))
    elf=r.d/'guest.elf'
    out=r.d/'guest.bin'
    r.call('compile','zig','cc','-target','riscv32-freestanding','-mcpu=generic_rv32','-mabi=ilp32',
           '-ffreestanding','-nostdlib','-mno-relax','-g0','-Wl,-T,src/link.ld','src/start.S',asm,'-o',elf,timeout=120)
    r.call('flat','python3','-B','tools/flat.py',elf,out)
    return dict(bytes=out.stat().st_size)


def equal_ops(a,b):
    return len(a)==len(b) and all(a[j::28]==b[j::28] for j in range(12,28))


def measure(r,exe,fw,trace,table,rom,previous):
    image=bytearray(fw.read_bytes().ljust(32768,b'\0'))
    image[0x6800:0x6800+len(trace)*4]=pack(f'<{len(trace)}I',*trace)
    image[0x7500:0x7560]=pack('<24I',*list(range(8))*3)
    checkpoint(r,exe,image)
    records={}
    for mode in ([0] if rom else [0,1,2,3]):
        ev,stats=arm(r,exe,mode)
        states=simulate(table if mode==2 else delay(0),trace)['state'] if mode>=2 else [16*mode]*len(trace)
        require([e[0] for e in ev]==[2]+[3]*len(trace)+[4]*24+[7] and
                [v for e,v,*_ in ev if e==3]==states and ev[-1][1]==states[-1],'positions')
        raw=(r.d/f'ops{mode}.bin').read_bytes()
        values=verify(raw,image,expected(trace,REPS,states,rom))
        require([v for e,v,*_ in ev if e==4]==values,'wrong result')
        if mode<3:
            prior=(previous/f'ops{mode}.bin').read_bytes()
            require(equal_ops(raw,prior),'dispatch changed work')
        if mode==2:
            corrupt=bytearray(raw)
            corrupt[24]^=1
            require(not equal_ops(corrupt,prior),'silent change')
            try:verify(corrupt,image,expected(trace,REPS,states,rom))
            except ValueError as e:require(str(e)=='transaction','wrong rejection')
            else:raise ValueError('corruption missed')
        records[['private','shared','learned','follow'][mode] if not rom else 'rom']=dict(stats,final=values)
    return records


def run(root,hw,original,pilot):
    training=json.loads((original/'train/complete.json').read_text())
    table=[training['table'][i:i+17] for i in range(0,272,17)]
    require(table==train()['learned']['policy'],'training differs')
    epochs=64 if pilot else 384
    sources={p:sha(p) for p in ['crossing/dispatch.py','crossing/freeze.json','crossing/replay.py',
                             'crossing/model.py','crossing/core.py','src/start.S','src/link.ld','tools/flat.py']}
    sources.update(training=sha(original/'train/complete.json'),epochs=epochs)
    fw={}
    exe={}
    for kind in ('bank','rom'):
        name='fw-'+kind
        exe[kind]=load(hw,kind)/'obj/Vsystem'
        sources[kind]=sha(exe[kind])
        ref=json.loads((hw/kind/'complete.json').read_text())
        require(ref['eligible'] and ref['files'][str(exe[kind].relative_to(hw/kind))]==sources[kind],'core')
        stage(root,name,lambda r:build(r,table,kind=='rom',epochs),sources)
        fw[kind]=load(root,name)/'guest.bin'
        sources[name]=sha(fw[kind])
    for seed in ([41000] if pilot else TEST):
        results={}
        for kind in ('bank','rom'):
            name=f'{seed}-{kind}'
            prev=load(original,name)
            row=stage(root,name,lambda r:measure(r,exe[kind],fw[kind],series(seed)[:epochs],
                  table,kind=='rom',prev),dict(sources,reference=sha(original/name/'complete.json')))
            results.update({k:v for k,v in row.items() if k in ('private','shared','learned','follow','rom')})
        require(len(set(tuple(x['final']) for x in results.values()))==1,'outputs disagree')
        print(seed,{k:v['cycles'] for k,v in results.items()},flush=True)


if __name__=='__main__':run(*map(Path,sys.argv[1:4]),'--pilot' in sys.argv)
