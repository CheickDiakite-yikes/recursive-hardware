"""Generate candidate PCPI units and retain whole-core capacity measurements."""
import json, sys, time
from pathlib import Path
from ring.measure import Run, require, save, sha, LIMITS
from hardware import tree

def system():
    return Path('rtl/system.v').read_text().replace('extension unit0(resetn,','extension unit0(clk,resetn,')

def rot(x, n):
    n %= 32
    return f"{{{x}[{31-n}:0],{x}[31:{32-n}]}}" if n else x

def unit(kind):
    # id 8 is plain Hamming. The first three bits of funct7 select a topology.
    spec = kind[0]
    arg = kind[1:]
    require(spec in 'dsb' and all(c in '01234567' for c in arg),'topology')
    wires = ''
    allowed = ["id==8"]
    if spec == 'd':
        require(len(set(arg)) == len(arg),'duplicates')
        expr = 'x'
        for ch in arg:
            i = int(ch)
            a,b = rot('x',2*i+1),rot('x',-2*i-1)
            wires += f'wire [31:0] m{i}=({a}&{b}) | (x&({a}|{b}));\n'
            allowed.append(f'id=={i}')
            expr=f'id=={i}? m{i} : '+expr
        wires+=f'wire [31:0] filtered={expr};\nwire ready=1;'
    else:
        allowed.append('id<8')
        require(arg in ('1','2','4'),'starts')
        k=int(arg)
        span=8//k
        bits=(span-1).bit_length()
        # Decode one of k start positions and shift both neighbors by two per tick.
        def start(sign):
            out=rot('x',sign)
            for j in range(1,k):
                out=f'(id[{bits+1}:{bits}]=={j}) ? '+rot('x',sign*(2*j*span+1))+' : '+out
            return out
        wires+=f"""
reg [2:0] count;
reg [31:0] l,r;
wire [31:0] initL={start(1)}, initR={start(-1)};
wire [31:0] L=count==0?initL:l, R=count==0?initR:r;
wire ready=id==8 || count=={{{{{3-bits}{{1'b0}}}},id[{bits-1}:0]}};
wire [31:0] filtered=id==8?x: (L&R)|(x&(L|R));
always @(posedge clk) begin
 if (!hold) count<=0;
 else begin count<=count+1; l<={rot('L',2)}; r<={rot('R',-2)}; end
end
"""
    return f"""module extension(input clk, resetn, valid, input [31:0] op,x,y,
 output done,wr,hold,output [31:0] z);
wire [6:0] id=op[31:25];
wire hit=resetn && valid && (op & 32'h707f)==32'h2b && ({' || '.join(allowed)});
{wires}
wire [31:0] v=filtered^y;
wire [5:0] cost={tree(list(range(32)))};
assign done=hit && ready;
assign wr=done;
assign hold=hit && !ready;
assign z=done ? {{26'b0,cost}}:0;
endmodule
"""

def route(r,seeds):
    net=r.d/'net.json'
    r.call('synth','yosys','-p',f'read_verilog vendor/picorv32.v {r.d}/extension.v {r.d}/system.v; synth_ecp5 -top system -json {net}',timeout=90)
    rows=[]
    for seed in seeds:
        rpt=r.d/f'route{seed}.json'
        r.call('pnr'+str(seed),'nextpnr-ecp5','--25k','--package','CABGA381','--speed','6','--freq','25',
               '--seed',seed,'--threads','1','--json',net,'--report',rpt,'--timing-allow-fail','--lpf-allow-unconstrained',timeout=90)
        obj=json.loads(rpt.read_text())
        f,=obj['fmax'].values()
        util={k:obj['utilization'][k]['used'] for k in LIMITS}
        rows.append(dict(seed=seed,mhz=f['achieved'],**util))
    return rows

def fits(rows):
    return bool(rows) and all(e['mhz']>=25 and all(e[k]<=v for k,v in LIMITS.items()) for e in rows)

def pilot(root,kinds):
    base=Path(root)
    base.mkdir(exist_ok=True,parents=True)
    for kind in kinds:
        r=Run(base/kind)
        (r.d/'extension.v').write_text(unit(kind))
        (r.d/'system.v').write_text(system())
        rows=route(r,[7])
        doc=dict(kind=kind,routes=rows,fits=fits(rows),source=sha(r.d/'extension.v'))
        save(r.d/'report.json',doc)
        print(kind,rows[0],fits(rows),flush=True)

if __name__=='__main__':pilot(sys.argv[1],sys.argv[2:])
