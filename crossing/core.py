"""Whole cores for reconfigurable finite-state jobs and a permanent specialized control."""
from pathlib import Path
import random, json, sys
from tools.record import Run, require, save, sha
from bootstrap.experiment import fit
from tools.hardware import route
from shared.stage import stage
from .model import WORDS,BOX,parse

ALPHA=''.join(dict.fromkeys(''.join(WORDS)))


def machine():
    # Avoid accidental function aliases, including a composite that is a letter.
    alphabet=sorted({w[i:j] for w in WORDS for i in range(4) for j in range(i+1,5)})
    rng=random.Random(81251)
    for _ in range(100):
        rules={c:tuple(rng.sample(range(8),8)) for c in ALPHA}
        fn={}
        for word in alphabet:
            out=list(range(8))
            for c in word:out=[rules[c][x] for x in out]
            fn[word]=tuple(out)
        if len(set(fn.values())|{tuple(range(8))})==len(fn)+1:return fn
    raise ValueError('function collision')


FN=machine()


def bits(t):
    return sum(v<<(3*i) for i,v in enumerate(FN[t]))


def hardware(kind):
    bank=kind=='bank'
    names=ALPHA if bank else WORDS
    first=32 if bank else 0
    values='\n'.join(f"6'd{(i+first)%64}: lut = 24'h{bits(w):06x};" for i,w in enumerate(names))
    memory="""reg [23:0] mem[0:15];
always @(posedge clk) if (done && id[6:4]==1) mem[id[3:0]]<=a[23:0];
wire [23:0] d = id[6:4]==0 ? mem[id[3:0]] : lut;""" if bank else 'wire [23:0] d=lut;'
    return f"""module extension(input clk,resetn,valid,input [31:0] op,a,b,
output done,wr,hold,output [31:0] z);
wire [6:0] id=op[31:25];
reg [23:0] lut;
always @* begin
  case(id[5:0])
{values}
    default: lut=0;
  endcase
end
assign done=resetn && valid && op[6:0]==43 && op[14:12]==0 && id<{first+len(names)};
assign wr=done;
assign hold=0;
{memory}
assign z = done ? {{29'b0,d[a[2:0]*3 +: 3]}} : 0;
endmodule
"""


def spec(kind):
    bank=kind=='bank'
    first=32 if bank else 0
    names=ALPHA if bank else WORDS
    cases=[]
    for i,t in enumerate(names):
        for x in range(8):
            v=x
            for c in t:v=FN[c][v]
            cases.append(f"10'd{(i+first)*8+x}: want={v};")
    transitions="""
    reg past=0;
    reg [3:0] slot;
    reg [23:0] data;
    always @(posedge clk) begin
      past<=ok && id>=16 && id<32;
      slot<=id[3:0];
      data<=a[23:0];
    end
    wire check = !ok || id>=16 || (past && slot==id && ok);
    wire [31:0] expect_z = !ok ? 0 : id>=16 ? want : (data >> (3*a[2:0])) & 7;
""" if bank else 'wire check=1; wire [31:0] expect_z=ok ? want : 0;'
    return f"""module contract(input clk,resetn,valid,input [31:0] op,a,b,output bad);
wire done,wr,hold;
wire [31:0] z;
extension dut(clk,resetn,valid,op,a,b,done,wr,hold,z);
wire [6:0] id=op>>25;
wire ok=resetn && valid && ((op & 32'h707f)==43) && (op>>25)<{first+len(names)};
reg [31:0] want;
always @* begin
 case ({{id,a[2:0]}})
{chr(10).join(cases)}
 default: want=0;
 endcase
end
{transitions}
assign bad=(done!=ok)||(wr!=ok)||hold||(check && z!=expect_z);
endmodule
"""


def build(r,kind):
    v=r.d/'extension.v'
    v.write_text(hardware(kind))
    (r.d/'contract.v').write_text(spec(kind))
    for bad in [False,True]:
        name='fault' if bad else 'proof'
        dut=v
        if bad:
            dut=r.d/'broken.v'
            dut.write_text(v.read_text().replace("29'b0,d[a[2:0]*3 +: 3]","29'b0,d[a[2:0]*3 +: 3] ^ 3'd1"))
        flag='-falsify' if bad else '-verify'
        s=r.call(name,'yosys','-p',f'read_verilog {dut} {r.d}/contract.v; prep -top contract -flatten; memory_map; opt; sat -seq 2 {flag} -prove bad 0 -show-inputs -dump_json {r.d}/witness.json')
        require(('FAIL!' if bad else 'SUCCESS!') in s and (r.d/'witness.json').exists()==bad,'proof')
    wrapper=Path('rtl/system.v').read_text().replace('unit0(resetn,','unit0(clk,resetn,')
    (r.d/'system.v').write_text(wrapper)
    obj=r.d/'obj'
    r.call('compile','verilator','--cc','--exe','--build','--savable','-j','1',
           '-DRISCV_FORMAL','-Wno-fatal','--top-module','system','--Mdir',obj,
           r.d/'system.v',v,'vendor/picorv32.v','bootstrap/sim.cpp',timeout=180)
    # The standard router reads rtl/system.v. Adapt its local wrapper argument.
    from tools.hardware import route
    class Router:
        d=r.d
        def call(self,label,*args,**kwargs):
            args=[s.replace('rtl/system.v',str(r.d/'system.v')).replace('; synth_ecp5','; proc -norom extension; synth_ecp5') if isinstance(s,str) else s for s in args]
            return r.call(label,*args,**kwargs)
    rows=route(Router(),[7,19,41])
    return dict(routes=rows,eligible=fit(rows))


def cores(root):
    src={p:sha(p) for p in ['crossing/core.py','crossing/model.py','turning/boxes.json','rtl/system.v','bootstrap/sim.cpp',
            'vendor/picorv32.v','tools/hardware.py','tools/record.py','shared/stage.py','bootstrap/experiment.py']}
    for kind in ['bank','rom']:
        row=stage(root,kind,lambda r:build(r,kind),src)
        print(kind, row['eligible'],row['routes'][0]['TRELLIS_COMB'],min(r['mhz'] for r in row['routes']),flush=True)


if __name__=='__main__':cores(Path(sys.argv[1]))
