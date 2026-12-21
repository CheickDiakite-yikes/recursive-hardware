"""Accelerator family obtained by conjugating sensor indices by an odd unit mod 32."""
from .units import Path, Run, sha, sys, unit, rot, require, route, fits, save, tree
from .compact import compressor

def slot(a,i):
    # a * (2*slot+1) = ±(2*i+1) modulo 32
    x=pow(a,-1,32)*(2*i+1)%32
    return min(x,32-x)//2

def offsets(k):
    kind,a=k[0],int(k[1:])
    require(kind in 'pq' and a in range(1,16,2),'odd multiplier')
    return [slot(a,i)%(2 if kind=='q' else 4) for i in range(8)]

def variant(k):
    # All operations are implemented. No Hamming bypass is needed.
    a=int(k[1:])
    delays=offsets(k)
    span=max(delays)+1
    code='\n'.join(f"  7'd{i}: slot=3'd{slot(a,i)};" for i in range(8))
    def wire(sign):
        m=8//span
        parts=[rot('x',sign*a*(1+2*i*span)) for i in range(m)]
        return ' : '.join([f'(slot/{span}=={i}) ? {x}' for i,x in enumerate(parts[:-1])]+[parts[-1]])
    return f"""module extension(input clk,resetn,valid,input [31:0] op,x,y,
 output done,wr,hold,output [31:0] z);
wire [6:0] id=op[31:25];
wire hit=resetn && valid && (op & 32'h707f)==32'h2b && id<8;
reg [2:0] slot;
always @* case(id)
{code}
 default: slot=3'd0;
endcase
reg [{span.bit_length()-2}:0] count;
reg [31:0] l,r;
wire [31:0] startL={wire(1)},startR={wire(-1)};
wire [31:0] L=count==0?startL:l,R=count==0?startR:r;
assign done=hit && count==slot[{span.bit_length()-2}:0];
assign wr=done;
assign hold=hit && !done;
always @(posedge clk) begin
 if(!hold) count<=0;
 else begin count<=count+1; l<={rot('L',2*a)};r<={rot('R',-2*a)};end
end
wire [31:0] v=(x^y)^((L^x)&(R^x));
wire [5:0] cost={tree(list(range(32)))};
assign z=done ? {{26'b0,cost}}:0;
endmodule
"""

if __name__=='__main__':
    from .units import system
    for tag in sys.argv[2:]:
        r=Run(Path(sys.argv[1])/tag)
        src=variant(tag)
        (r.d/'extension.v').write_text(src)
        (r.d/'system.v').write_text(system())
        rows=route(r,[7])
        print(tag,rows[0]['TRELLIS_COMB'],fits(rows),offsets(tag),flush=True)
        save(r.d/'report.json',dict(kind=tag,routes=rows,fits=fits(rows),source=sha(r.d/'extension.v')))
