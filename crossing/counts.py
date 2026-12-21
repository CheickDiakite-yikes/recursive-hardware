"""RV32 cross-check of all shortest-path costs and all possible training counts."""
from pathlib import Path
from random import Random
from struct import pack
import json,sys
from tools.record import require,sha,save
from shared.stage import stage
from .model import COST
from .replay import checkpoint,arm,load


def execute(r,exe):
    elf=r.d/'guest.elf'
    out=r.d/'guest.bin'
    r.call('compile','zig','cc','-target','riscv32-freestanding','-mcpu=generic_rv32','-mabi=ilp32',
           '-ffreestanding','-nostdlib','-fno-stack-protector','-fno-unroll-loops','-O3','-mno-relax',
           '-fomit-frame-pointer','-g0','-Wl,-T,src/link.ld','src/start.S','crossing/odds.c','-o',elf)
    r.call('flat','python3','-B','tools/flat.py',elf,out)
    image=bytearray(out.read_bytes().ljust(32768,b'\0'))
    rng=Random(16388)
    for i in range(17):
        values=[1]*i+[0]*(16-i)
        rng.shuffle(values)
        image[0x6800+16*i:0x6810+16*i]=bytes(values)
    image[0x7000:0x7088]=pack('<34I',*sum(COST,[]))
    checkpoint(r,exe,image)
    events,stats=arm(r,exe,0)
    compare(events)
    return dict(stats=stats)


def compare(events):
    rows=json.loads(Path('crossing/odds.json').read_text())['rows']
    require([e[0] for e in events]==[2]+[3]*51+[4]*34+[7],'count events')
    costs=[v for e,v,*_ in events if e==3]
    decisions=[v for e,v,*_ in events if e==4]
    expected=[]
    for row in rows:
        a=row['first']
        expected.extend([a,row['cost'][0]-a,row['cost'][1]-a])
    require(costs==expected,'independent cost disagreement')
    for i in range(17):
        score,pos=min(((17-i)*r['cost'][0]+(1+i)*r['cost'][1],r['position']) for r in rows)
        require(decisions[2*i:2*i+2]==[pos,score],'count policy')


if __name__=='__main__':
    root,hw=map(Path,sys.argv[1:])
    exe=load(hw,'bank')/'obj/Vsystem'
    inputs={str(p):sha(p) for p in ['crossing/odds.c','crossing/odds.json','crossing/counts.py','src/link.ld',
             'src/start.S','crossing/model.py','tools/flat.py','crossing/replay.py']}
    data=stage(root,'counts',lambda r:execute(r,exe),dict(inputs,sim=sha(exe)))
    print(data['stats'])
