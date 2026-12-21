"""Two physical realizations of a Boolean relation. Every route produces an ECP5 image."""
import json,sys
from pathlib import Path
from tools.record import require,sha
from shared.stage import stage
from bootstrap.experiment import fit

BASE=['rewire/shared.lpf','rewire/fabric.py','rtl/system.v','vendor/picorv32.v','bootstrap/experiment.py','tools/record.py','shared/stage.py']


def table(banks=8):
    lines=['module extension(input clk,resetn,valid,input [31:0] op,a,b,output done,wr,hold,output [31:0] z);',
           "wire write=op[31:25]==1;",
           "assign done=resetn && valid && op[6:0]==43 && op[14:12]==0 && op[31:25]<2;",
           'assign wr=done; assign hold=0;']
    for i in range(banks):
        lines += [f'reg [31:0] tab{i} [0:15];',
                  f'always @(posedge clk) if (done && write && b[6:4]=={i}) tab{i}[b[3:0]]<=a;']
    pieces=[f'tab{i}[a[{4*i+3}:{4*i}]]' for i in range(banks)]
    return '\n'.join(lines+['assign z=done && !write ? ('+' | '.join(pieces)+') : 0;','endmodule',''])


def route(r,rtl,seeds,system=None):
    (r.d/'extension.v').write_text(rtl)
    (r.d/'system.v').write_text(system or Path('rtl/system.v').read_text().replace('unit0(resetn,','unit0(clk,resetn,'))
    net=r.d/'net.json'
    r.call('synth','yosys','-p',f'read_verilog vendor/picorv32.v {r.d}/extension.v {r.d}/system.v; synth_ecp5 -nowidelut -top system -json {net}',timeout=120)
    routes=[]
    for s in seeds:
        rpt=r.d/f'route{s}.json'
        config=r.d/f'route{s}.config'
        bit=r.d/f'route{s}.bit'
        r.call(f'pnr{s}','nextpnr-ecp5','--25k','--package','CABGA381','--speed','6','--freq','25',
               '--seed',s,'--threads','1','--json',net,'--report',rpt,'--textcfg',config,'--timing-allow-fail',
               '--lpf','rewire/shared.lpf',timeout=150)
        r.call(f'pack{s}','ecppack','--compress',config,bit)
        rep=json.loads(rpt.read_text())
        f,=rep['fmax'].values()
        counts={k:v['used'] for k,v in rep['utilization'].items()}
        routes.append(dict(seed=s,mhz=f['achieved'],bytes=bit.stat().st_size,bit=sha(bit),**counts))
    print(r.d,[(x['TRELLIS_COMB'],x['TRELLIS_FF'],round(x['mhz'],1),x['bytes']) for x in routes],fit(routes),flush=True)
    return dict(fit=fit(routes),routes=routes,net=sha(net),rtl=sha(r.d/'extension.v'))


if __name__=='__main__':
    root=Path(sys.argv[1])
    for b in [8,4]:
        row=stage(root,'b'+str(b),lambda r:route(r,table(b),[7]),{p:sha(p) for p in BASE})
        if row['fit']:break
