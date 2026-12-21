"""One physical envelope, one deployment, no test constants."""
from pathlib import Path
import sys
from tools.record import require,sha
from shared.stage import stage
from bootstrap.experiment import fit
from tools.hardware import route

FILES=['unseen/board.py','unseen/extension.v','unseen/contract.v','rtl/system.v',
       'vendor/picorv32.v','tools/hardware.py','tools/record.py','shared/stage.py','bootstrap/experiment.py']


def build(r):
    v=Path('unseen/extension.v').read_text()
    (r.d/'extension.v').write_text(v)
    (r.d/'system.v').write_text(Path('rtl/system.v').read_text().replace('unit0(resetn,','unit0(clk,resetn,'))
    for name,source in [('proof',v),('fault',v.replace('slots[b[3:0]]<=','slots[b[3:0]^1]<=',1))]:
        broken=name=='fault'
        dut=r.d/(name+'.v')
        # Observe the selected physical row. Prove the RAM and datapath claims separately.
        observed=source.replace('output [31:0] z);','output [31:0] z, output [23:0] seen);').replace(
            'endmodule','assign seen=stored; endmodule')
        dut.write_text(observed)
        flag='-falsify' if broken else '-verify'
        result=r.call(name,'yosys','-p',f'read_verilog {dut} unseen/contract.v; prep -top contract -flatten; memory_map; opt; sat -seq 3 {flag} -prove bad 0 -show-inputs -dump_json {r.d}/witness.json')
        require(('FAIL!' if broken else 'SUCCESS!') in result and (r.d/'witness.json').exists()==broken,'proof')
    class Routed:
        d=r.d
        def call(self,label,*args,**kwargs):
            args=[s.replace('rtl/system.v',str(r.d/'system.v')).replace('synth_ecp5 -top','synth_ecp5 -nowidelut -top') if isinstance(s,str) else s for s in args]
            return r.call(label,*args,**kwargs)
    rows=route(Routed(),[7,19,41])
    return dict(routes=rows,fit=fit(rows))


if __name__=='__main__':
    data=stage(Path(sys.argv[1]),'core',build,{p:sha(p) for p in FILES})
    print(data['fit'],[(r['TRELLIS_COMB'],r['TRELLIS_FF'],r['DP16KD'],r['mhz']) for r in data['routes']])
