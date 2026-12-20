from record import require
def tree(xs):
    if len(xs)==1: return "{5'b0,v["+str(xs[0])+"]}"
    mid=len(xs)//2
    return '('+tree(xs[:mid])+'+'+tree(xs[mid:])+')'

def generate(mask):
    require(type(mask)==int and mask in range(8),'unknown extension')
    funcs={1:'a',2:'a ^ b',4:'a & b'}
    keys=[k for k in funcs if k&mask]
    dec=' || '.join(f'op[14:12]=={k}' for k in keys) or "1'b0"
    expr=''.join(f'op[14:12]=={k} ? ({funcs[k]}) : ' for k in keys)+"32'b0"
    return f"""module extension(input resetn,valid,input [31:0] op,a,b,
 output done,wr,hold,output [31:0] z);
assign done=resetn && valid && op[6:0]==7'h2b && op[31:25]==0 && ({dec});
assign wr=done;
assign hold=0;
wire [31:0] v={expr};
wire [5:0] count={tree(list(range(32)))};
assign z=done ? {{26'b0,count}} : 32'b0;
endmodule
"""

def build(r,mask):
    v=r.d/'extension.v'
    v.write_text(generate(mask))
    obj=r.d/'obj'
    r.call('verilate','verilator','--cc','--exe','--build','--savable','-j','1','-DRISCV_FORMAL','-Wno-fatal','--top-module','system','--Mdir',obj,'rtl/system.v',v,'vendor/picorv32.v','src/sim.cpp',timeout=180)
    return obj/'Vsystem'

def prove(r,mask):
    v=r.d/'extension.v'
    log=r.call('proof','yosys','-p',f'read_verilog {v} rtl/spec.v; chparam -set MASK {mask} contract; prep -top contract -flatten; opt; techmap; opt; abc -g AND; sat -verify -prove bad 0 -show-inputs -dump_json {r.d}/cex.json',timeout=40)
    require('SUCCESS!' in log,'proof unknown')

def route(r,seeds):
    import json
    net=r.d/'net.json'
    r.call('synth','yosys','-p',f'read_verilog vendor/picorv32.v {r.d}/extension.v rtl/system.v; synth_ecp5 -top system -json {net}',timeout=120)
    result=[]
    for seed in seeds:
        rpt=r.d/f'route{seed}.json'
        r.call('pnr'+str(seed),'nextpnr-ecp5','--25k','--package','CABGA381','--speed','6','--freq','25','--seed',seed,'--threads','1','--json',net,'--report',rpt,'--timing-allow-fail','--lpf-allow-unconstrained',timeout=180)
        rep=json.loads(rpt.read_text())
        f,=rep['fmax'].values()
        util={k:v['used'] for k,v in rep['utilization'].items()}
        result.append(dict(seed=seed,mhz=f['achieved'],**util))
    return result
