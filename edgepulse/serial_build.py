"""Match the parallel interface with an extra wait on reads. No changes to Pulse."""
from pathlib import Path
import sys
from time import monotonic_ns

from rewire.device import system
from rewire.fabric import route
from shared.stage import stage
from tools.record import sha
from . import serial
from .chips import FILES, LOCK, guard

SOURCES = FILES+['edgepulse/serial_build.py','edgepulse/serial.py']


def build(r):
    start = monotonic_ns()
    src = serial.rtl()
    (r.d/'extension.v').write_text(src)
    elapsed = monotonic_ns()-start
    serial.prove(r)
    info = route(r,src,LOCK['route_seeds'],system())
    if info['fit']:
        (r.d/'debug.v').write_text(system(True))
        r.call('simulator','verilator','--cc','--exe','--build','--savable','-j','1',
               '-DRISCV_FORMAL','-Wno-fatal','--top-module','system','--Mdir',r.d/'obj',
               r.d/'debug.v',r.d/'extension.v','vendor/picorv32.v','pulse/bench.cpp',timeout=180)
    return dict(info,generate_ns=elapsed)


def prepare(root):
    guard()
    return stage(root,'serial',build,{f:sha(f) for f in SOURCES})


if __name__=='__main__':
    prepare(Path(sys.argv[1]))
