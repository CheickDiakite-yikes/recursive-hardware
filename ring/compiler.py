"""Mechanical C and RV32I generation. Only previously selected byte IDs enter this module."""
from pathlib import Path
import sys
sys.path.insert(0,'tools')
from record import Run,sha,save,require
from .rules.logic import canonical,formula
from .rules.oracle import GROUPS

def array(kind,name,values):
    return f"static const {kind} {name}[]={{"+','.join(str(x) for x in values)+'};'

def header(prefix,order=None):
    canonical(prefix)
    if order is None:order=list(range(256))
    require(sorted(order)==list(range(256)),'permutation')
    s=[array('U','start',[int.from_bytes(bytes(xs),'little') for w,xs in GROUPS]),
       array('U','mask',[hex((1<<(8*len(xs)))-1) for w,xs in GROUPS]),
       array('Byte','weight',[w.bit_length()-1 for w,xs in GROUPS]),
       array('Byte','order',order),
       '#ifdef BYTE_LOOKUP',array('Byte','lut',[i.bit_count() for i in range(256)]),'#endif']
    for i in range(256):
        s.append(f'NOINLINE U s{i}(U L,U C,U R,U B){{return B^{formula(i)};}}')
    s.append(array('step_fn','soft',['s'+str(i) for i in range(256)]))
    s.append('#ifndef NATIVE')
    for i in range(256):
        s.append(f'NOINLINE U h{i}(U L,U C,U R,U B){{return FASTSTEP({i},C,B);}}')
    s.extend([array('step_fn','allhw',['h'+str(i) for i in range(256)]),
              '#else','#define allhw soft','#undef FASTSTEP',
              '#define FASTSTEP(n,c,b) soft[n](left(c),c,right(c),b)','#endif'])
    steps=[]
    for j,i in enumerate(prefix):
        # path 1 uses all learned ops, path 2 disables only the newest, path 3 all opcodes.
        active='(path!=0)' if j+1<len(prefix) else '(path==1||path==3)'
        steps.append(f'{{ U C=c,L=left(c),R=right(c);U out={active}?FASTSTEP({i},c,b):(b^{formula(i)}); b=c;c=out; }}')
    s.append('#define PREFIX(path,c,b) '+' '.join(steps))
    return '\n'.join(s)+'\n'

def compile_fw(r,prefix,order=None,flags=(),asm=False):
    (r.d/'bank.h').write_text(header(prefix,order))
    dest=r.d/'guest'
    args=['zig','cc','-target','riscv32-freestanding','-mcpu=generic_rv32','-mabi=ilp32',
        '-ffreestanding','-nostdlib','-fno-stack-protector','-fno-unroll-loops','-O3',
        '-mno-relax','-fomit-frame-pointer','-g0','-I'+str(r.d),*flags]
    r.call('compile',*args,'-Wl,-T,src/link.ld','src/start.S','ring/design/search.c','-o',str(dest)+'.elf')
    if asm:r.call('assembly',*args,'-S','ring/design/search.c','-o',str(dest)+'.s')
    r.call('extract','python3','-B','tools/flat.py',str(dest)+'.elf',str(dest)+'.bin')
    save(r.d/'firmware.json',dict(prefix=prefix,flags=flags,sha=sha(str(dest)+'.bin'),size=(r.d/'guest.bin').stat().st_size))
    return r.d/'guest.bin'

if __name__=='__main__':
    r=Run(sys.argv[1])
    path=compile_fw(r,[int(i) for i in sys.argv[2:]],asm=True)
    print(path,path.stat().st_size)
