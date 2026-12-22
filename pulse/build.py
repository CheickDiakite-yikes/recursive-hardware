"""Local serial firmware, proof, simulation and routing with immutable checkpoints."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import time

from rewire.device import system
from rewire.fabric import route, BASE
from shared.stage import stage
from tools.record import require, save, sha
from .hardware import prove, rtl
from .data_model import model
from .split import FULL, partition, fingerprint

LOCK = json.loads(Path('pulse/lock.json').read_text())
SOURCES = BASE + ['rewire/device.py','pulse/bench.cpp','pulse/build.py','pulse/hardware.py',
                  'src/link.ld','src/start.S','pulse/guest.c','tools/flat.py','pulse/lock.json']


def guard():
    require(all(sha(f)==h for f,h in LOCK['inputs'].items()), 'input drift')
    require(LOCK['split']==fingerprint(), 'split drift')


def sources():
    return {f:sha(f) for f in SOURCES}


def firmware(r):
    elf = r.d/'guest.elf'
    r.call('compiler','zig','cc','-target','riscv32-freestanding','-mcpu=generic_rv32',
           '-mabi=ilp32','-ffreestanding','-nostdlib','-fno-stack-protector','-O3',
           '-mno-relax','-fomit-frame-pointer','-g0','-Wl,-T,src/link.ld',
           'src/start.S','pulse/guest.c','-o',elf)
    r.call('flat','python3','-B','tools/flat.py',elf,r.d/'guest.bin')
    require((r.d/'guest.bin').stat().st_size < 0x4800,'code overflow')
    return {'binary':sha(r.d/'guest.bin')}


def build(r,mask,seeds):
    t = time.monotonic_ns()
    source = rtl(mask)
    (r.d/'extension.v').write_text(source)
    generate = time.monotonic_ns()-t
    prove(r,mask)
    result = route(r, source, seeds, system())
    require(result['fit'] and all(m['mhz']>=LOCK['common_mhz'] and all(
        m[k]<=v for k,v in LOCK['cap'].items()) for m in result['routes']), 'route infeasible')
    (r.d/'debug.v').write_text(system(True))
    r.call('simulator','verilator','--cc','--exe','--build','--savable','-j','1','-DRISCV_FORMAL',
           '-Wno-fatal','--top-module','system','--Mdir',r.d/'obj',r.d/'debug.v',r.d/'extension.v',
           'vendor/picorv32.v','pulse/bench.cpp',timeout=180)
    return dict(result,generate_ns=generate)


def location(root, key, result):
    return root/key/result['attempt']


def prepare(root, mask, seeds):
    name = 'live' if mask is None else f'fixed-{mask:016x}'
    inputs = sources()
    fw = stage(root,'fw',firmware,inputs)
    binary = (location(root,'fw',fw)/'guest.bin').read_bytes()
    chip = stage(root,name,lambda r:build(r,mask,seeds),dict(inputs,mask=mask,seeds=seeds))
    return binary, location(root,name,chip)/'obj/Vsystem'


def image(fw, physical, start, windows, services, centers):
    n = len(services)
    require(len(windows)==n and n>0 and len(centers)==10 and len(fw)<0x4800,'image size')
    require(all(len(w)==len(windows[0]) for w in windows) and all(
        len(s)==len(services[0]) for s in services),'nonuniform windows')
    require(n==1 or (physical is None and len(windows[0])>0), 'multi-stage board')
    require(start==physical or physical is None,'wrong starting circuit')
    buf = bytearray(32768)
    buf[:len(fw)] = fw
    task = bytearray(struct.pack('<4I11Q', int(physical is None), n, len(services[0]),
                                 len(windows[0]), start, *centers))
    for rows, service in zip(windows,services,strict=True):
        for x,_ in service:
            task.extend(struct.pack('<Q',x))
        for x,y in rows:
            task.extend(struct.pack('<QI',x,y))
    require(0x4800+len(task)<=0x7800,'job overlaps stack')
    buf[0x4800:0x4800+len(task)] = task
    return bytes(buf), 0x4800+len(task)


def execute(r,fw,exe,physical,start,windows,services,arms,seed):
    ram,end = image(fw, physical, start, windows, services, model())
    (r.d/'image.bin').write_bytes(ram)
    trace = r.call('sim',exe,r.d/'image.bin',r.d/'state',seed,LOCK['limit_cycles'],end,
                   arms,timeout=150)
    return trace


def pilot(root):
    guard()
    w,s,_ = partition(True)
    fw,exe = prepare(root,None,[7])
    r = stage(root,'pilot',lambda r:dict(lines=len(execute(
        r,fw,exe,None,FULL,w[:1],s[:1],'012345',83).splitlines())),sources())
    print(location(root,'pilot',r),r['lines'],'trace lines')


if __name__ == '__main__':
    import sys
    pilot(Path(sys.argv[1]))
