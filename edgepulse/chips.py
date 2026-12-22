"""Build and route complete processors in bounded, immutable serial stages."""
import json
from pathlib import Path
import sys
from time import monotonic_ns
from tools.record import require, sha
from shared.stage import stage
from rewire.device import system
from rewire.fabric import route, BASE
from . import hardware, fold

LOCK = json.loads(Path('edgepulse/lock.json').read_text())
FIXED = ('bank','tile','parallel','split')
KINDS = ('wired','bank','tile','parallel','split','dual')
FILES = BASE + ['edgepulse/lock.json','edgepulse/chips.py','edgepulse/hardware.py',
                'edgepulse/fold.py','rewire/device.py','pulse/bench.cpp']


def guard():
    require(all(sha(f)==h for f,h in LOCK['inputs'].items()),'protocol inputs')


def name(kind,mask):
    require(kind in KINDS and 0 <= mask < 256 and mask.bit_count()<=4 and
            (kind not in FIXED or mask==0),'configuration')
    return f'{kind}-{mask:02x}'


def generate(r,kind,mask,seeds):
    codec = hardware if kind in KINDS[:3] else fold
    start = monotonic_ns()
    src = codec.rtl(kind,mask)
    (r.d/'extension.v').write_text(src)
    elapsed = monotonic_ns()-start
    codec.prove(r,kind,mask)
    info = route(r,src,seeds,system())
    eligible = all(x['mhz']>=LOCK['common_mhz'] and all(
        x[k]<=n for k,n in LOCK['cap'].items()) for x in info['routes'])
    require(info['fit']==eligible,'route cap mismatch')
    if eligible:
        (r.d/'debug.v').write_text(system(True))
        r.call('simulator','verilator','--cc','--exe','--build','--savable','-j','1',
               '-DRISCV_FORMAL','-Wno-fatal','--top-module','system','--Mdir',r.d/'obj',
               r.d/'debug.v',r.d/'extension.v','vendor/picorv32.v','pulse/bench.cpp',timeout=180)
    return dict(info,kind=kind,mask=mask,generate_ns=elapsed)


def chip(root,kind,mask=0,pilot=False):
    guard()
    seeds = LOCK['route_seeds'][:1] if pilot else LOCK['route_seeds']
    key = name(kind,mask)
    info = stage(root,key,lambda r:generate(r,kind,mask,seeds),
                 dict(files={p:sha(p) for p in FILES},kind=kind,mask=mask,seeds=seeds))
    return info,root/key/info['attempt']/'obj/Vsystem'


if __name__=='__main__':
    for kind in sys.argv[2:]:
        chip(Path(sys.argv[1]),kind,pilot='pilot' in sys.argv[1])
