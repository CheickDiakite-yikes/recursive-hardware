"""Drive guest decisions, then and only then build the emitted circuits."""
import struct
import sys
from pathlib import Path
from tools.record import require, sha
from shared.stage import stage
from pulse.build import image
from pulse.data_model import model
from pulse.split import partition
from pulse import transfer
from .chips import chip, guard, name, LOCK, KINDS, FIXED
from .check import verify

FW_INPUTS = ['edgepulse/guest.c','src/start.S','src/link.ld','tools/flat.py','edgepulse/run.py']
INPUTS = FW_INPUTS+['edgepulse/oracle.py','edgepulse/check.py','pulse/build.py','pulse/check.py',
                    'edgepulse/lock.json','pulse/bench.cpp']


def dataset(key):
    if key=='semeion':
        _,centers,w,s,v,_ = transfer.partition()
    elif key=='zero':
        centers,w,s,v = (0,)*10,[[(0,0)]*128]*4,[[(0,0)]*32]*4,None
    else:
        require(key in ('optical','pilot'),'dataset')
        centers = model()
        w,s,v = partition(key=='pilot')
        if key=='pilot':
            w,s = [w[0][:8]], [s[0][:2]]
    return centers,w,s,v


def firmware(r,kind):
    elf = r.d/'guest.elf'
    r.call('compiler','zig','cc','-target','riscv32-freestanding','-mcpu=generic_rv32',
           '-mabi=ilp32','-ffreestanding','-nostdlib','-fno-stack-protector','-O3',
           '-mno-relax','-fomit-frame-pointer','-g0','-Wl,-T,src/link.ld',
           '-DKIND='+str(KINDS.index(kind)),'src/start.S','edgepulse/guest.c','-o',elf)
    r.call('flat','python3','-B','tools/flat.py',elf,r.d/'guest.bin')
    require((r.d/'guest.bin').stat().st_size < 0x4800,'code overflow')
    return {'binary':sha(r.d/'guest.bin')}


def memory(fw,physical,start,w,s,c):
    ram,end = image(fw,None,start,w,s,c)
    image_bytes = ram[:0x4800]+struct.pack('<I',physical)+ram[0x4804:]
    require(image_bytes[:len(fw)]==fw,'corrupted instructions')
    return image_bytes,end


def scenario(data,g,span):
    c,w,s,_ = dataset(data)
    if g==4:
        require(span==1 and len(w)==4,'terminal')
        return c,[[]],[s[-1]]
    require(0<=g<4 and g+span<=len(w) and span>0,'range')
    return c,w[g:g+span],s[g:g+span]


def key_for(data,g,span,kind,physical,start):
    return f'fork-{data}-{g}-{span}-{name(kind,physical)}-{start:02x}'


def fork(root,data,g,kind,physical,start,span=1):
    pilot = data=='pilot'
    board,exe = chip(root,kind,physical,pilot)
    require(board['fit'], 'ineligible processor')
    key = 'fw-'+kind
    info = stage(root,key,lambda r:firmware(r,kind),dict(
        files={p:sha(p) for p in FW_INPUTS},kind=kind,code=KINDS.index(kind)))
    fw = (root/key/info['attempt']/'guest.bin').read_bytes()
    c,w,s = scenario(data,g,span)
    arms = '0124' if kind=='wired' else '014'
    # Randomize each control separately from the architectural treatment.
    seed = LOCK['arm_seed'] + (0 if pilot else ('optical','semeion','zero').index(data)*10000) + g*100 + physical + KINDS.index(kind)
    params = dict(kind=kind,physical=physical,start=start,data=data,g=g,span=span,arms=arms,seed=seed)
    def run(r):
        ram,end = memory(fw,physical,start,w,s,c)
        (r.d/'image.bin').write_bytes(ram)
        text = r.call('sim',exe,r.d/'image.bin',r.d/'state',seed,LOCK['limit_cycles'],end,arms,timeout=150)
        result = verify(text,fw,kind,physical,start,w,s,c,arms)
        print(data,g,span,kind,physical,start,result['choice'],
              [a['cycles'] for a in result['arms'].values()],flush=True)
        return dict(params=params,**result)
    return stage(root,key_for(data,g,span,kind,physical,start),run,
                 dict(params=params,processor=sha(exe),binary=info['binary'],
                      files={p:sha(p) for p in INPUTS}))


def run(root,data):
    guard()
    if data=='pilot':
        fork(root,data,0,'wired',0,0)
        return
    path = [0]
    for g in range(4):
        current = path[-1]
        result = fork(root,data,g,'wired',current,current)
        # Take the guest's actual validated output. No oracle-generated layer
        # is passed to the circuit builder.
        nxt = result['choice']
        require(chip(root,'wired',nxt)[0]['fit'],'successor cap')
        path.append(nxt)
        for retained in sorted({0,path[1],path[g-1]}-{current}) if g else []:
            fork(root,data,g,'wired',retained,current)
    fork(root,data,4,'wired',path[-1],path[-1])
    for kind in ('wired',*FIXED):
        if not chip(root,kind)[0]['fit']:
            continue
        require(fork(root,data,0,kind,0,0,4)['choice']==path[-1],'continuous divergence')
        fork(root,data,4,kind,0,path[-1])
    print(data,'guest path',path,flush=True)


if __name__=='__main__':
    for data in sys.argv[2:]:
        run(Path(sys.argv[1]),data)
