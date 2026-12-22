"""Try to fit the entire family in a fixed processor.

parallel gives both banks the full total. split returns one subtotal
per bank, charging the base on bank zero. dual instead couples two
query lanes to a hard-wired total. Scores in the top byte are mod 256.
"""
from .hardware import rtl as unit, _permutation, _count, REFERENCE
from tools.record import require


def rtl(kind, mask=0):
    require(kind in ('parallel', 'split', 'dual') and type(mask) is int
            and 0 <= mask < 256 and (kind=='dual' or mask==0), 'fold type')
    static = kind=='dual'
    lines = [unit('wired',0).split('assign done')[0]]
    if static:
        lines += ["assign done=req && k<4;", f"wire [7:0] active=8'h{mask:02x};"]
    else:
        lines += ["""assign done=req && k<=2;
reg [7:0] active;
always @(posedge clk) begin
    if(!resetn) active<=8'b0;
    else if(done && k==2) active<=a[7:0];
end"""]
    upper = 'b'
    if kind!='parallel':
        for bit in range(2 if static else 1):
            order = _permutation(upper,(2 if static else 4)<<bit)
            upper2 = f'u{bit}'
            lines.append(f'wire [31:0] {upper2}=k[{bit}] ? {order}:{upper};')
            upper = upper2
    def tree(w,j,name):
        lines.append(f'wire [31:0] x{name}=a ^ {_permutation(w,j)};')
        lines.append(f'wire [5:0] {name}='+_count('x'+name)+';')
    for j in range(4 if kind=='split' else 8):
        tree('b' if static else upper,j,'e'+str(j))
    if static:
        for j in (0,1):
            tree(upper,j,'q'+str(j))
    if kind=='split':
        lines += ["wire [3:0] sel=k[0] ? active[7:4]:active[3:0];",
                  "wire [7:0] subtotal=k[0] ? 0:base;"]
    else:
        lines += ["wire [7:0] sel=active;", "wire [7:0] subtotal=base;"]
    for j in range(4 if kind=='split' else 8):
        lines.append(f"wire [5:0] v{j}=sel[{j}] ? e{j}:6'b0;")
    lines.append("wire [7:0] low_sum=(v0+v1)+(v2+v3);")
    if kind=='split':
        lines += ["wire [7:0] total=subtotal+low_sum;", "wire [23:0] lanes={e3,e2,e1,e0};"]
    else:
        lines += ["wire [7:0] high_sum=(v4+v5)+(v6+v7);", "wire [7:0] total=subtotal+(low_sum+high_sum);",
                  "wire [23:0] lanes={12'b0,q1,q0};" if static else
                  "wire [23:0] lanes=k[0] ? {e7,e6,e5,e4}:{e3,e2,e1,e0};"]
    gate = 'done' if static else 'done && k!=2'
    lines += ['assign z=('+gate+') ? {total,lanes}:0;', 'endmodule','']
    return '\n'.join(lines)


def contract(kind, mask):
    lines = ["""module contract(input clk,resetn,valid,input [31:0] op,a,b,output bad);
wire [31:0] z;
wire done,wr,hold;
wire [7:0] active;
wire [31:0] cmd=op & 32'hfe00707f;
wire w=(cmd==32'h0400002b);
wire read0=(cmd==43);
wire read1=(cmd==32'h0200002b);
""", REFERENCE]
    if kind=='dual':
        lines += [f"assign active=8'h{mask:02x};",
                  """extension dut(clk,resetn,valid,op,a,b,done,wr,hold,z);
wire ack=resetn && valid && (read0 || read1 || w || cmd==32'h0600002b);
wire [7:0] target=active;
wire write=0;"""]
    else:
        lines += ["""extension dut(clk,resetn,valid,op,a,b,done,wr,hold,z,active);
wire ack=valid && resetn && (read0 || read1 || w);
reg [7:0] target;
always @(posedge clk) target<= !resetn ? 0 : (w && valid) ? a[7:0] : active;
wire write=w;"""]
    lines += ['genvar i;']
    for j in range(8):
        lines += [f'wire [31:0] p{j};',
                  f'for(i=0;i<32;i=i+1) assign p{j}[i]=b[i^{j}];']
    if kind=='dual':
        for j in range(2):
            lines += [f'wire [31:0] q{j}=count(a ^ (op[26] ? (op[25] ? p{j+6}:p{j+4}) : (op[25] ? p{j+2}:p{j})));']
        lanes = 'q0 | (q1<<6)'
    else:
        for j in range(4):
            lines.append(f'wire [31:0] q{j}=count(a ^ (op[25] ? p{j+4}:p{j}));')
        lanes = 'q0 | (q1<<6) | (q2<<12) | (q3<<18)'
    if kind=='split':
        for j in range(4):
            lines.append(f'wire [31:0] t{j}=(op[25] ? target[{j+4}]:target[{j}]) ? q{j} : 0;')
        total = '(op[25] ? 0 : (count(a)+count(b)))+((t0+t1)+(t2+t3))'
    else:
        for j in range(8):
            lines.append(f'wire [31:0] t{j}=target[{j}] ? count(a ^ p{j}) : 0;')
        total = '(count(a)+count(b))+(((t0+t1)+(t2+t3))+((t4+t5)+(t6+t7)))'
    return '\n'.join(lines+[f"""wire [31:0] reference=ack && !write ? (({total}) << 24) | ({lanes}) : 0;
assign bad=active!=target || z!=reference || hold || done!=ack || wr!=ack;
endmodule
"""])


def prove(r,kind,mask=0):
    design = r.d/'extension.v'
    require(design.read_text()==rtl(kind,mask),'wrong circuit')
    spec = r.d/'contract.v'
    spec.write_text(contract(kind,mask))
    witness = r.d/'witness.json'
    require(not witness.exists(),'stale proof')
    static = kind=='dual'
    for mutant in (False,True):
        path = design
        check = '-verify'
        if mutant:
            path = r.d/'fault.v'
            if static:
                path.write_text(design.read_text().replace('q1,q0','q0,q1'))
                check = '-falsify -set resetn 1 -set op 43 -set valid 1 -set a 1 -set b 1'
            else:
                path.write_text(design.read_text().replace('active<=a[7:0]',"active<={1'b0,a[6:0]}"))
                check = ('-falsify -set-at 1 resetn 1 -set-at 1 valid 1 -set-at 1 op 67108907 '
                         '-set-at 1 a 128 -set-at 2 resetn 1 -set-at 2 valid 1 -set-at 2 op 33554475 '
                         '-set-at 2 a 1 -set-at 2 b 0')
        expose = '' if static else 'expose extension/active;'
        seq = '' if static else '-seq 2 -prove-skip 1'
        script = (f'read_verilog {path}; {expose} read_verilog {spec}; prep -top contract -flatten; '
                  f'opt -full; techmap; opt -full; sat {seq} {check} -prove bad 0 '
                  f'-show-inputs -show active -show z -show reference -dump_json {witness}')
        log = r.call('mutant' if mutant else 'proof','yosys','-p',script,timeout=35)
        require(('FAIL!' if mutant else 'SUCCESS!') in log and witness.exists()==mutant,'fold miter')
    bench = r.d/'traffic.v'
    setup = '' if static else """op=67108907; a=128; b=0; #1 clk=1; #1 clk=0; #1;"""
    probe = 'op=43; a=1; b=1;' if static else 'op=33554475; a=1; b=0;'
    expect = (2<<6) + ((2 + 2*(mask & 254).bit_count())<<24) if static else 0x41041 | ((1 if kind=='split' else 2)<<24)
    bench.write_text((r.d/'fault.v').read_text().replace('module extension','module mutant')+f"""
module traffic;
reg clk,resetn,valid;
reg [31:0] op,a,b;
wire [31:0] z,f;
extension dut(clk,resetn,valid,op,a,b,,,,z);
mutant broken(clk,resetn,valid,op,a,b,,,,f);
initial begin
 clk=0; resetn=0; valid=1; #1 clk=1; #1 clk=0; resetn=1; #1;
 {setup}
 {probe}
 #1;
 if(z!==32'd{expect} || ^f===1'bx || z===f) $fatal(1,"counterexample");
 $display("WITNESS %0d %0d",z,f);
 $finish;
end
endmodule
""")
    r.call('traffic-build','iverilog','-g2012','-s','traffic','-o',r.d/'traffic.vvp',design,bench)
    require('WITNESS' in r.call('traffic','vvp',r.d/'traffic.vvp'),'witness replay')
