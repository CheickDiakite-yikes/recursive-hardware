"""Exact min-tree-cost synthesis of ternary bitwise functions, unit operation cost."""
from functools import lru_cache

def check(ok, msg):
    if not ok:
        raise ValueError(msg)

def checked_id(value):
    check(type(value) is int and 0<=value<256,'rule must be an unsigned byte')
    return value

def canonical(ids):
    check(isinstance(ids,(tuple,list)), 'expected a list of rules')
    result=tuple(sorted(checked_id(x) for x in ids))
    check(len(result)==len(set(result)),'duplicate rule')
    return result

@lru_cache(None)
def library():
    # Symbols L, C and R are packed words. Tie order is fully deterministic.
    expressions={0:'0u',255:'(~0u)',240:'L',204:'C',170:'R'}
    layers=[tuple(expressions)]
    costs={i:0 for i in expressions}
    while len(costs)<256:
        cost=len(layers)
        new={}
        def offer(k,s):
            if k not in costs and k not in new:
                new[k]=s
        for x in layers[-1]:
            offer(255^x,'(~'+expressions[x]+')')
        for d in range((cost+1)//2):
            for x in layers[d]:
                for y in layers[cost-1-d]:
                    for z,op in [(x&y,'&'),(x|y,'|'),(x^y,'^')]:
                        offer(z,'('+expressions[x]+op+expressions[y]+')')
        check(new,'unreachable ternary functions')
        layers.append(tuple(sorted(new)))
        expressions.update(new)
        costs.update({v:cost for v in new})
    return expressions,costs

def formula(id,rtl=False):
    term=library()[0][checked_id(id)]
    return term.replace("0u","32'b0") if rtl else term

def rotate(x):
    return (((x&0x7f7f7f7f)<<1)|((x&0x80808080)>>7),
            ((x&0xfefefefe)>>1)|((x&0x01010101)<<7))

def rtl(ids):
    ids=canonical(ids)
    # Specialize constant choices, use a variable bit selector for the fixed bank.
    if len(ids)==256:
        implementation="""wire allowed=1;
genvar j;
generate for(j=0;j<32;j=j+1) begin: bits
 assign out[j]=id[{L[j],C[j],R[j]}];
end endgenerate"""
    else:
        allowed=' || '.join(f"id==8'd{k}" for k in ids) or "1'b0"
        mux=''.join(f"id==8'd{k} ? {formula(k,True)} : " for k in ids)
        implementation=f"wire allowed={allowed};\nassign out={mux}32'b0;"
    return f"""`timescale 1ns/1ps
module extension(input resetn,valid,input [31:0] op,C,B,
 output done,wr,hold,output [31:0] z);
wire [7:0] id={{op[12],op[31:25]}};
wire [31:0] L=((C&32'h7f7f7f7f)<<1)|((C&32'h80808080)>>7);
wire [31:0] R=((C&32'hfefefefe)>>1)|((C&32'h01010101)<<7);
wire [31:0] out;
{implementation}
assign done=resetn && valid && op[6:0]==7'h2b && op[14:13]==0 && allowed;
assign wr=done;
assign hold=0;
assign z=done ? (B^out) : 0;
endmodule
"""
