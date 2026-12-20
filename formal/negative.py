"""Prove the monitor can fail on hardware faults, saving the counterexamples."""
import sys
from pathlib import Path
sys.path.insert(0,'tools')
from record import Run,require,save
r=Run(sys.argv[1])
v=Path('runs/pilot01/core5/attempt0/extension.v')
src=v.read_text()
bad=r.d/'wrong.v'
bad.write_text(src.replace('(a & b)','(a | b)'))
log=r.call('sat','yosys','-p',f'read_verilog {bad} rtl/spec.v; chparam -set MASK 5 contract; prep -top contract -flatten; sat -falsify -prove bad 0 -show-inputs -dump_json {r.d}/fault.json')
require('FAIL!' in log and (r.d/'fault.json').is_file(),'verifier accepted mutation')
for kind,code in [('dead','assign done=0;'),('stall','assign done=0; assign hold=valid;')]:
    d=r.d/kind
    d.mkdir()
    m=d/'extension.v'
    text=src.replace(next(l for l in src.splitlines() if l.startswith('assign done=')),code)
    if kind=='stall':text=text.replace('assign hold=0;','')
    m.write_text(text)
    sby=d/'bad.sby'
    sby.write_text(Path('formal/check.sby').read_text().replace(str(v),str(m)).replace('mode bmc','mode bmc\nexpect fail'))
    out=r.call(kind,'sby','-d',d/'bmc',sby)
    require('DONE (FAIL, rc=0)' in out and list(d.glob('bmc/engine_0/*.vcd')),'missing negative witness')
    print(kind,'detected')
