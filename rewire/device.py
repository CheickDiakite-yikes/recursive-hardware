"""Generate the actual RISC-V coprocessors. Opcode 0 = two hops, 1 = write, 2 = one hop."""
from pathlib import Path
from .fabric import table

HEADER="""module extension(input clk,resetn,valid,input [31:0] op,a,b,output done,wr,hold,output [31:0] z);
wire [6:0] k=op[31:25];
wire req=resetn && valid && op[6:0]==43 && op[14:12]==0;
"""

def system(debug=False):
    s=Path('rtl/system.v').read_text().replace('unit0(resetn,','unit0(clk,resetn,')
    s=s.replace('.ENABLE_COUNTERS64(0)', '.ENABLE_COUNTERS(0),.ENABLE_COUNTERS64(0)').replace('.BARREL_SHIFTER(1)', '.BARREL_SHIFTER(0)')
    if debug:
        s=s.replace(',output rv,',',output [31:0] observed,output rv,')
        s=s.replace('assign cycles=core.count_cycle[31:0];','''reg [31:0] elapsed;
always @(posedge clk) elapsed<=resetn ? elapsed+1 : 0;
assign cycles=elapsed;
assign observed=addr;''')
    return s


def program():
    ram=table().split('reg [31:0] tab0')[1]
    ram='reg [31:0] tab0'+ram[:ram.index('assign z=')]
    lookup=' | '.join(f'tab{i}[x[{4*i+3}:{4*i}]]' for i in range(8))
    return HEADER+"""wire write=k==1;
reg pending;
reg [31:0] stage;
wire [31:0] x=pending ? stage:a;
assign hold=req && k==0 && !pending;
assign done=req && k<=2 && !hold;
assign wr=done;
"""+ram+f"""wire [31:0] value={lookup};
always @(posedge clk) begin
  pending<=hold;
  if(hold) stage<=value & b;
end
assign z=done && !write ? value : 0;
endmodule
"""


def wires(rows):
    if len(rows)!=32 or any(type(x)!=int or x<0 or x>=1<<32 for x in rows):raise ValueError('invalid graph')
    lines=[HEADER,"assign done=req && (k==0 || k==2); assign hold=0; assign wr=done;",
           "wire [31:0] first,second; wire [31:0] open=first & b;"]
    for src,dst in [('a','first'),('open','second')]:
        for i in range(32):
            terms=[f'{src}[{j}]' for j,w in enumerate(rows) if w>>i&1]
            rhs=' | '.join(terms) or "1'b0"
            lines.append(f'assign {dst}[{i}]={rhs};')
    return '\n'.join(lines+['assign z=done ? (k==0 ? second:first) : 0;', 'endmodule',''])
