"""PCPI emitter and an RV32 word-level reference, plus a faulty-output control."""
from .isa import MASK, signed
from tools.record import require

OPS = dict(add='+', sub='-', sll='<<', srl='>>', sra='>>>', slt='<', sltu='<',
           xor='^', **{'or':'|', 'and':'&'})


def evaluate(expr, x, y, units):
    if isinstance(expr, str):
        return x if expr == 'a' else y
    if isinstance(expr, int):
        return expr
    name, *children = expr
    a, b = [evaluate(item, x, y, units) for item in children]
    if name.startswith('unit'):
        return evaluate(units[int(name[4:])]['expr'], a, b, units)
    return dict(add=a+b, sub=a-b, sll=a << (b&31), srl=a >> (b&31),
                sra=signed(a) >> (b&31), slt=int(signed(a)<signed(b)),
                sltu=int(a<b), xor=a^b, **{'or':a|b, 'and':a&b})[name] & MASK


def emit(expr, lines, units, x='a', y='b'):
    if isinstance(expr, str):
        return x if expr == 'a' else y
    if isinstance(expr, int):
        return f"32'd{expr}"
    name, *children = expr
    a, b = [emit(item, lines, units, x, y) for item in children]
    if name.startswith('unit'):
        return emit(units[int(name[4:])]['expr'], lines, units, a, b)
    if name in ('sll', 'srl', 'sra'):
        b = f"({b} & 32'd31)"
    if name in ('sra', 'slt'):
        a = f'$signed({a})'
    if name == 'slt':
        b = f'$signed({b})'
    value = f'v{len(lines)}'
    rhs = f'{a} {OPS[name]} {b}'
    if name in ('slt', 'sltu'):
        rhs = "{31'b0, (" + rhs + ")}"
    lines.append(f'wire [31:0] {value} = {rhs};')
    return value


def rtl(units, faulty=False):
    lines = []
    vals = [emit(u['expr'], lines, units) for u in units]
    select = ''.join(f"op[31:25]==7'd{i} ? {v} : " for i, v in enumerate(vals))
    return """module extension(input resetn, valid, input [31:0] op,a,b,
 output done,wr,hold, output [31:0] z);
""" + '\n'.join(lines) + f"""
assign done = resetn && valid && op[6:0]==7'h2b && op[14:12]==0 && op[31:25]<7'd{len(vals)};
assign wr = done;
assign hold = 0;
assign z = done ? (({select}32'b0) ^ 32'd{int(faulty)}) : 32'b0;
endmodule
"""


def contract(units):
    # Interpret actual instruction words. Do not use the expression decoder.
    lines = []
    def interpret(index, a, b):
        u = units[index]
        registers = dict(zip(u['regs'], [a, b]))
        registers[0] = "32'b0"
        for w in u['words']:
            x = registers[w >> 15 & 31]
            y = registers[w >> 20 & 31] if w & 127 != 19 else "32'b0"
            if w & 127 == 43:
                require(w >> 25 < index, 'cyclic dependency')
                value = interpret(w >> 25, x, y)
            else:
                value = f's{len(lines)}'
                lines.append(f"wire [31:0] {value}=step(32'h{w:08x},{x},{y});")
            registers[w >> 7 & 31] = value
        return value
    vals = [interpret(i, 'a', 'b') for i in range(len(units))]
    sel = ''.join(f"op[31:25]=={i} ? {v} : " for i,v in enumerate(vals))
    return """module contract(input resetn,valid,input [31:0] op,a,b,output bad);
wire done,wr,hold;
wire [31:0] z;
extension dut(resetn,valid,op,a,b,done,wr,hold,z);
function [31:0] step;
input [31:0] w,x,rs2;
reg [31:0] y;
begin
 y = w[5] ? rs2 : {{20{w[31]}},w[31:20]};
 case(w[14:12])
 0: step = w[5] && w[30] ? x-y : x+y;
 1: step = x << y[4:0];
 2: step = $signed(x) < $signed(y);
 3: step = x < y;
 4: step = x ^ y;
 5: begin
    if(w[30]) step = $signed(x) >>> y[4:0];
    else step = x >> y[4:0];
 end
 6: step = x | y;
 7: step = x & y;
 endcase
end
endfunction
""" + '\n'.join(lines) + f"""
wire legal = valid && resetn && (op & 32'hfe00707f) < 32'h{len(units)<<25:08x}
             && (op & 32'h707f)==43;
wire [31:0] expected = legal ? ({sel}32'b0) : 32'b0;
assign bad = (legal!=done) || (wr!=legal) || hold || (z!=expected);
endmodule
"""


def prove(r, units, faulty=False):
    prefix = 'fault' if faulty else 'proof'
    v = r.d/('fault.v' if faulty else 'extension.v')
    v.write_text(rtl(units, faulty))
    spec = r.d/'spec.v'
    spec.write_text(contract(units))
    flag = '-falsify' if faulty else '-verify'
    log = r.call(prefix, 'yosys', '-p',
                 f'read_verilog {v} {spec}; prep -top contract -flatten; opt; '
                 f'sat {flag} -prove bad 0 -show-inputs -dump_json {r.d}/witness.json')
    require(('FAIL!' if faulty else 'SUCCESS!') in log, 'inconclusive')
    require((r.d/'witness.json').exists() == faulty, 'witness missing or unexpected')
