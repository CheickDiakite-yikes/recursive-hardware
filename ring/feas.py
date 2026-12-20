"""Proof and whole-core route screen, before any input generation."""
import sys,json
from pathlib import Path
sys.path.insert(0,'tools')
from record import Run,save,require
from hardware import route
from ring.rules.logic import rtl,canonical

def prove(r,ids):
    bits=sum(1<<x for x in canonical(ids))
    v=r.d/'extension.v'
    cmd=f"read_verilog {v} ring/design/spec.v; chparam -set legal 256'h{bits:064x} contract; prep -top contract -flatten; opt; techmap; opt; abc -g AND; sat -verify -prove mismatch 0 -show-inputs -dump_json {r.d}/counterexample.json"
    log=r.call('proof','yosys','-p',cmd,timeout=60)
    require('SAT proof finished - no model found: SUCCESS!' in log,'proof unresolved')

if __name__=='__main__':
    root=Path(sys.argv[1])
    for name,ids in [('all',list(range(256))),('example',[22,58,150])]:
        r=Run(root/name)
        (r.d/'extension.v').write_text(rtl(ids))
        prove(r,ids)
        data=route(r,[7])
        save(r.d/'screen.json',data)
        print(name,{k:data[0][k] for k in ('TRELLIS_COMB','TRELLIS_FF','mhz','DP16KD')},flush=True)
