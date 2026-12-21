"""Generate the same firmware for both bank endpoints and the online rule."""
from pathlib import Path
from struct import iter_unpack, pack, unpack_from
import json, sys
from .core import ALPHA, FN, bits, BOX, WORDS, parse
from .model import JOBS, COST, T, TRAIN, series, train, simulate
from shared.stage import stage
from tools.record import require, save, sha


def op(idx,write=False):
    return (idx<<25) | ((6 if write else 5)<<15) | (5<<7) | 43


def writes(src,dest):
    return [(i+16,bits(t)) for i,t in enumerate(BOX[dest]) if src is None or t!=BOX[src][i]]


def plans(pos,rom):
    if rom:return [[(i,w)] for i,w in enumerate(WORDS)]
    box=BOX[pos]
    return [[(32+ALPHA.index(t) if len(t)==1 else box.index(t),t)
             for t in parse(w,box)] for w in WORDS]


def generate(rom):
    h=[]
    asm=['.text']
    def sub(name,commands):
        h.append(f'extern void {name}(void);')
        asm.extend([f'.globl {name}',name+':'])
        for i,value in commands:asm.extend([f'li t1,{value}',f'.word {op(i,True)}'])
        asm.append('ret')
    if not rom:
        for pos in (0,16):sub(f'init{pos}',writes(None,pos))
        for i in range(16):
            sub(f'u{i}',writes(i,i+1))
            sub(f'd{i}',writes(i+1,i))
        for name,prefix in [('up','u'),('down','d')]:
            h.append('static const trade '+name+'[]={'+','.join(prefix+str(i) for i in range(16))+'};')
    for pos in range(1 if rom else 17):
        h.append(f'extern void run{pos}(U*,U,U);')
        asm.extend([f'.globl run{pos}',f'run{pos}:'])
        jobs=plans(pos,rom)
        for loop,lo,hi in [(1,0,16),(2,16,24)]:
            asm.append(f'{loop}:')
            for i in range(lo,hi):
                asm.append(f'lw t0,{4*i}(a0)')
                asm.extend(f'.word {op(code)}' for code,t in jobs[i])
                asm.append(f'sw t0,{4*i}(a0)')
            asm.extend([f'addi a{loop},a{loop},-1',f'bnez a{loop},{loop}b'])
        asm.append('ret')
    if not rom:h.append('static const job plans[]={'+','.join(f'run{i}' for i in range(17))+'};')
    return '\n'.join(h)+'\n','\n'.join(asm)+'\n'


def compile_guest(r,kind,reps,epochs):
    if kind=='trainer':
        src=['crossing/trainer.c']
        header='static const U cost[2][17]='+json.dumps(COST).replace('[','{').replace(']','}')+';\n'
    else:
        header,asm=generate(kind=='rom')
        (r.d/'plans.S').write_text(asm)
        src=['crossing/guest.c',r.d/'plans.S']
        if kind=='rom':src+=['-DROM']
    (r.d/'plans.h').write_text(header)
    elf=r.d/'guest.elf'
    out=r.d/'guest.bin'
    r.call('compile','zig','cc','-target','riscv32-freestanding','-mcpu=generic_rv32','-mabi=ilp32',
           '-ffreestanding','-nostdlib','-fno-stack-protector','-fno-unroll-loops','-O3','-mno-relax',
           '-fomit-frame-pointer','-g0','-Wl,-T,src/link.ld',f'-DEPOCHS={epochs}',f'-DREPS={reps}',
           '-I',r.d,'src/start.S',*src,'-o',elf,timeout=120)
    r.call('flat','python3','-B','tools/flat.py',elf,out)
    require(out.stat().st_size<=(0x3000 if kind=='trainer' else 0x6800),'data overlap')
    return dict(bytes=out.stat().st_size)


def load(root,name):
    d=root/name
    return d/json.loads((d/'complete.json').read_text())['attempt']


def arm(r,exe,mode):
    out=r.d/f'ops{mode}.bin'
    lines=r.call('arm'+str(mode),exe,r.d/'state',mode,150000000,out,timeout=180).splitlines()
    ev=[list(map(int,l.split()[1:])) for l in lines if l.startswith('E ')]
    c,start,end,retired,accepted,custom,reads,stores,fetch,waits=map(int,lines[-1].split()[1:])
    require(lines[-1].startswith('M ') and end==start+c and accepted==custom==out.stat().st_size//28
            and not waits and ev[0][0]==2 and ev[0][2]==0 and ev[-1][0]==7 and ev[-1][2]==c
            and sum(int(l.split()[2]) for l in lines if l.startswith('P '))==retired,'counters')
    return ev,dict(cycles=c,retired=retired,ops=custom,reads=reads,stores=stores,fetch=fetch,
                   raw=sha(out),events=sha(r.d/f'arm{mode}.out'))


def checkpoint(r,exe,image):
    require(len(image)==32768,'image width')
    (r.d/'image.bin').write_bytes(image)
    r.call('save',exe,r.d/'state',-1,0,r.d/'image.bin')


def training(r,exe,fw,tr):
    image=bytearray(fw.read_bytes().ljust(32768,b'\0'))
    image[0x3000:0x6000]=bytes(v for i in TRAIN for v in series(i))
    checkpoint(r,exe,image)
    ev,stats=arm(r,exe,0)
    expected=tr['learned']
    require([row[0] for row in ev]==[2]+[3]*16+[4]*272+[7] and not stats['ops'],'trainer events')
    p=[v for e,v,*_ in ev if e==3]
    a=[v for e,v,*_ in ev if e==4]
    require(p==expected['prob'] and a==sum(expected['policy'],[]),'guest training differs')
    return dict(stats=stats,prob=p,table=a)


def expected(trace,reps,states,rom):
    values=[i%8 for i in range(24)]
    table=[plans(i,rom) for i in range(1 if rom else 17)]
    def write(old,new):
        for code,data in writes(old,new):yield op(code,True),data,0,0
    pos=0 if states[0]!=16 else 16
    if not rom:yield from write(None,pos)
    for a,j in zip(trace,states,strict=True):
        if j!=pos:
            yield from write(pos,j)
            pos=j
        for n,lo,hi in zip(JOBS[a],[0,16],[16,24]):
            for _ in range(n*reps):
                for i in range(lo,hi):
                    x=values[i]
                    old=x
                    for code,t in table[j][i]:
                        y=FN[t][x]
                        yield op(code),x,0,y
                        x=y
                    for c in WORDS[i]:old=FN[c][old]
                    require(old==x,'wrong composition')
                    values[i]=x
    yield values


def verify(raw,image,spec):
    retired=-1
    for issue,end,pc,ins,a,b,z in iter_unpack('<7I',raw):
        require(retired<issue<end and pc%4==0 and pc<0x6800 and unpack_from('<I',image,pc)[0]==ins,'operation timing or PC')
        require(next(spec)==(ins,a,b,z),'transaction')
        retired=end
    result=next(spec)
    require(isinstance(result,list) and next(spec,None) is None,'truncated')
    return result


def replay(r,exe,fw,trace,reps,table,rom):
    image=bytearray(fw.read_bytes().ljust(32768,b'\0'))
    for addr,data in [(0x6800,trace),(0x7000,table),(0x7500,[i%8 for i in range(24)])]:
        image[addr:addr+4*len(data)]=pack(f'<{len(data)}I',*data)
    checkpoint(r,exe,image)
    policy=[table[i:i+17] for i in range(0,len(table),17)]
    records={}
    for mode in ([0] if rom else [0,1,2]):
        ev,stats=arm(r,exe,mode)
        states=simulate(policy,trace)['state'] if mode==2 else [16*mode]*len(trace)
        require([e[0] for e in ev]==[2]+[3]*len(trace)+[4]*24+[7] and
                [v for e,v,*_ in ev if e==3]==states and ev[-1][1]==states[-1],'positions')
        raw=(r.d/f'ops{mode}.bin').read_bytes()
        values=verify(raw,image,expected(trace,reps,states,rom))
        require([v for e,v,*_ in ev if e==4]==values,'output')
        records[['private','shared','learned'][mode] if not rom else 'rom']=dict(stats,final=values)
    return records


def run(root,hw,seeds,reps,epochs):
    sources={p:sha(p) for p in ['crossing/replay.py','crossing/guest.c','crossing/trainer.c','crossing/core.py',
             'crossing/model.py','src/start.S','src/link.ld','tools/flat.py','turning/boxes.json','shared/stage.py','tools/record.py']}
    sources.update(repetitions=reps,epochs=epochs)
    exe={}
    fw={}
    for kind in ('bank','rom'):
        meta=hw/kind/'complete.json'
        exe[kind]=load(hw,kind)/'obj/Vsystem'
        info=json.loads(meta.read_text())
        require(info['eligible'] and info['sources']['crossing/core.py']==sha('crossing/core.py') and
                info['files'][str(exe[kind].relative_to(hw/kind))]==sha(exe[kind]),'ineligible core')
        sources[kind]=sha(meta)
    for kind in ('trainer','bank','rom'):
        name='fw-'+kind
        stage(root,name,lambda r:compile_guest(r,kind,reps,epochs),sources)
        fw[kind]=load(root,name)/'guest.bin'
        sources[name+'-sha']=sha(fw[kind])
    tr=train()
    t=stage(root,'train',lambda r:training(r,exe['bank'],fw['trainer'],tr),sources)
    print('training',t['stats']['cycles'],flush=True)
    for seed in seeds:
        trace=series(seed)[:epochs]
        row={}
        for kind in ('bank','rom'):
            row.update({k:v for k,v in stage(root,f'{seed}-{kind}',lambda r:replay(
                r,exe[kind],fw[kind],trace,reps,t['table'],kind=='rom'),sources).items() if k in ('private','shared','learned','rom')})
        require(len(set(tuple(x['final']) for x in row.values()))==1,'outputs diverge')
        print(seed,{k:v['cycles'] for k,v in row.items()},flush=True)


if __name__=='__main__':
    path,hw,first,n,reps,epochs=sys.argv[1:]
    run(Path(path),Path(hw),range(int(first),int(first)+int(n)),int(reps),int(epochs))
