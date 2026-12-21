from pathlib import Path
import sys
from shared.stage import stage
from tools.record import sha,require
from .board import FILES

INPUTS=FILES+['src/start.S','src/link.ld','tools/flat.py','unseen/guest.c','unseen/sim.cpp','unseen/compile.py']


def compile_all(r,tests):
    obj=r.d/'obj'
    wrapper=Path('rtl/system.v').read_text().replace('unit0(resetn,','unit0(clk,resetn,')
    wrapper=wrapper.replace(',output rv,',',output [31:0] addr_trace,output rv,').replace('assign cycles=','assign addr_trace=addr;\nassign cycles=')
    (r.d/'system.v').write_text(wrapper)
    r.call('verilate','verilator','--cc','--exe','--build','--savable','-j','1','-DRISCV_FORMAL',
           '-Wno-fatal','--top-module','system','--Mdir',obj,r.d/'system.v','unseen/extension.v',
           'vendor/picorv32.v','unseen/sim.cpp',timeout=180)
    elf=r.d/'guest.elf'
    out=r.d/'guest.bin'
    r.call('compile','zig','cc','-target','riscv32-freestanding','-mcpu=generic_rv32','-mabi=ilp32',
           '-ffreestanding','-nostdlib','-fno-stack-protector','-O3','-mno-relax','-fomit-frame-pointer',
           '-g0','-Wl,-T,src/link.ld',f'-DTESTS={tests}','src/start.S','unseen/guest.c','-o',elf)
    r.call('flat','python3','-B','tools/flat.py',elf,out)
    require(out.stat().st_size<0x67fc,'firmware overflow')
    return dict(bytes=out.stat().st_size,sha=sha(out))


def compiler(root,n):
    sources={p:sha(p) for p in INPUTS}
    row=stage(root,'binary',lambda r:compile_all(r,n),dict(sources,tests=n))
    folder=root/'binary'/row['attempt']
    return folder/'obj/Vsystem',folder/'guest.bin'


if __name__=='__main__':print(compiler(Path(sys.argv[1]),int(sys.argv[2])))
