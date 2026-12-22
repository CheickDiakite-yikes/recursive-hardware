"""Combinational PCPI units for binary digit differences and parity layers.

In a layer j, low bit i pairs with high bit i XOR j. The bank and tile
select the high-word permutation *before* counting to share the adders.
"""
import json
import random

from tools.record import require


def _validate(kind, mask):
    require(kind in ('wired','bank','tile'), 'unknown parity unit')
    require(type(mask) is int and 0<=mask<256 and (kind=='wired' or mask==0),
            '8-bit layer mask for wired only')


def _tree(values):
    if len(values)==1:
        return values[0]
    mid = len(values)//2
    return '('+_tree(values[:mid])+' + '+_tree(values[mid:])+')'


def _count(word):
    return _tree([f'{word}[{i}]' for i in range(32)])


def _permutation(word, j):
    if not j:
        return word
    return '{'+','.join(f'{word}[{i^j}]' for i in reversed(range(32)))+'}'


def rtl(kind: str, mask: int = 0) -> str:
    """Emit one selected circuit. All widths include the all-ones carry."""
    _validate(kind,mask)
    lines = ["""module extension(input clk,resetn,valid,input [31:0] op,a,b,
                 output done,wr,hold,output [31:0] z);
wire [6:0] k = op[31:25];
wire req = resetn && valid && op[6:0] == 7'd43 && op[14:12] == 0;
assign wr = done;
assign hold = 1'b0;""",
             f"wire [5:0] low = {_count('a')};",
             f"wire [5:0] high = {_count('b')};",
             "wire [6:0] population = low + high;",
             "wire [6:0] base = population;"]
    upper = 'b'
    if kind=='wired':
        lines.append('assign done = req && (k == 0 || k == 2);')
        layers = [j for j in range(8) if mask>>j & 1]
    else:
        width = 4 if kind=='bank' else 2
        layers = list(range(width))
        lines.append(f'assign done = req && k < {8//width};')
        for bit in range(1 if width==4 else 2):
            name = f'swap{bit}'
            perm = _permutation(upper,width<<bit)
            lines.append(f'wire [31:0] {name} = k[{bit}] ? {perm} : {upper};')
            upper = name
    for j in layers:
        lines.append(f'wire [31:0] x{j} = a ^ {_permutation(upper,j)};')
        lines.append(f'wire [5:0] e{j} = '+_count(f'x{j}')+';')
    if kind=='wired':
        extra = _tree([f'e{j}' if j in layers else "6'd0" for j in range(8)])
        lines.extend([f'wire [8:0] extra = {extra};',
                      'wire [8:0] total = base + extra;',
                      "wire [31:0] answer = k == 0 ? {23'b0,total} : {25'b0,base};"])
    else:
        fields = ["1'b0","base"] + (["12'b0"] if kind=='tile' else [])
        fields += [f'e{j}' for j in reversed(layers)]
        lines.append('wire [31:0] answer = {'+','.join(fields)+'};')
    lines += ["assign z = done ? answer : 32'b0;",'endmodule','']
    return '\n'.join(lines)


REFERENCE = """function [31:0] octet;
    input [7:0] x;
    begin
        octet = ((x[0]+x[1])+(x[2]+x[3])) + ((x[4]+x[5])+(x[6]+x[7]));
    end
endfunction
function [31:0] count;
    input [31:0] x;
    begin
        count = (octet(x[7:0]) + octet(x[15:8])) + (octet(x[23:16]) + octet(x[31:24]));
    end
endfunction
"""


def contract(kind,mask=0):
    """A 32-bit reference, absolute layer indexing, independent opcode decode."""
    _validate(kind,mask)
    lines = ["""module contract(input clk, resetn, valid, input [31:0] op,a,b, output bad);
wire [31:0] z;
wire done,wr,hold;
extension dut(clk,resetn,valid,op,a,b,done,wr,hold,z);
wire [31:0] cmd = op & 32'hfe00707f;
""",REFERENCE,"""wire [31:0] pixels = count(a)+count(b);
genvar i;"""]
    for j in range(8):
        lines.append(f'wire [31:0] p{j};')
        lines.append(f'for(i=0;i<32;i=i+1) assign p{j}[i] = b[i ^ {j}];')
    if kind=='wired':
        lines += ["wire [7:0] selected = 8'h%02x;" % mask]
        for j in range(8):
            lines.append(f'wire [31:0] d{j} = selected[{j}] ? count(a ^ p{j}) : 0;')
        lines.extend(["""wire legal = cmd==32'h0000002b || cmd==32'h0400002b;
wire [31:0] edges = ((d0+d1)+(d2+d3))+((d4+d5)+(d6+d7));
wire [31:0] want = cmd==32'h0000002b ? (pixels + edges) : pixels;"""])
    else:
        if kind=='bank':
            lines.append("wire legal = cmd==32'h0000002b || cmd==32'h0200002b;")
            rows = ['op[25] ? p4 : p0','op[25] ? p5 : p1',
                    'op[25] ? p6 : p2','op[25] ? p7 : p3']
        else:
            lines.append("""wire legal = cmd==32'h0000002b || cmd==32'h0200002b ||
             cmd==32'h0400002b || cmd==32'h0600002b;""")
            rows = ['op[26] ? (op[25] ? p6:p4) : (op[25] ? p2:p0)',
                    'op[26] ? (op[25] ? p7:p5) : (op[25] ? p3:p1)']
        fields = ['(pixels << 24)']
        for j,row in enumerate(rows):
            fields.append(f'(count(a ^ ({row})) << {6*j})')
        lines.append('wire [31:0] want = '+' | '.join(fields)+';')
    lines.append("""wire accept = legal && valid && resetn;
wire [31:0] reference = accept ? want : 0;
assign bad = (done != accept) || (wr != accept) || hold || (z != reference);
endmodule
""")
    return '\n'.join(lines)


def _miter(r,kind,mask):
    spec = r.d/'contract.v'
    spec.write_text(contract(kind,mask))
    witness = r.d/'witness.json'
    require(not witness.exists(), 'stale witness')
    for fault in (False,True):
        design = r.d/'extension.v'
        check = '-verify'
        if fault:
            text = design.read_text()
            site = 'base = population;'
            require(text.count(site)==1, 'mutation site')
            design = r.d/'fault.v'
            design.write_text(text.replace(site,"base = {1'b0,population[5:0]};"))
            check = '-falsify -set op 43 -set resetn 1 -set valid 1'
        command = (f'read_verilog {design} {spec}; prep -top contract -flatten; opt -full; techmap; opt -full; '
                   f'sat {check} -prove bad 0 -show-inputs -show z -show reference '
                   f'-dump_json {witness}')
        log = r.call('mutant' if fault else 'proof','yosys','-p',command,timeout=20)
        require(('FAIL!' if fault else 'SUCCESS!') in log and witness.exists()==fault,
                'proof or mutation witness missing')


def _layer(a,b,j):
    """Swap adjacent bits, pairs and nibbles within octets, then compare."""
    for amount,low in ((1,0x55555555),(2,0x33333333),(4,0x0f0f0f0f)):
        if j & amount:
            b = ((b & low)<<amount) | ((b>>amount) & low)
    return (a^b).bit_count()


def _score(kind,mask,mode,a,b):
    value = a.bit_count()+b.bit_count()
    if kind=='wired':
        if mode==0:
            value += sum(_layer(a,b,j) for j in range(8) if mask>>j&1)
        return value
    width = 4 if kind=='bank' else 2
    fields = [_layer(a,b,mode*width+j)<<(6*j) for j in range(width)]
    return (value<<24) | sum(fields)


def _vectors(kind,mask,witness):
    """Require the actual unique lost-carry operands, including output values."""
    waves = {s['name']:s for s in json.loads(witness.read_text())['signal']}

    def sample(name):
        return int(waves[name]['data'][0],2)

    op,a,b = map(sample,('op','a','b'))
    require(op==43 and a==b==0xffffffff and waves['valid']['wave'][0]=='1'
            and waves['resetn']['wave'][0]=='1' and sample('z')==0
            and sample('reference')==_score(kind,mask,0,a,b),'lost carry witness')
    modes = {'wired':(0,2),'bank':(0,1),'tile':(0,1,2,3)}[kind]
    rows = []

    def emit(op,a,b,resetn=True,valid=True,replay=False):
        k = op>>25
        ack = resetn and valid and (op&0x707f)==43 and k in modes
        z = _score(kind,mask,k,a,b) if ack else 0
        ctrl = (resetn<<3) | (valid<<2) | (ack<<1) | replay
        rows.append(f'{ctrl:x}{op:08x}{b:08x}{a:08x}{z:08x}')

    emit(op,a,b,replay=True)
    rng = random.Random(742)
    for k in modes:
        op = (k<<25) | 43
        emit(op,0,0)
        emit(op,0,0xffffffff)
        emit(op,0xffffffff,0)
        emit(op,a,b)
        emit(op,a,b,resetn=False)
        emit(op,a,b,valid=False)
        for bit in (0,1,2,3,4,5,6,12,13,14):
            emit(op^(1<<bit),a,b)
        for i in range(32):
            for j in range(8):
                emit(op,1<<i,1<<(i^j))
            emit(op,1<<i,1<<(i^16))
        for _ in range(128):
            emit(op | (rng.getrandbits(32)&0x01ff8f80),rng.getrandbits(32),rng.getrandbits(32))
    for k in range(128):
        emit(k<<25 | 0x01ff8fab,0x55aa55aa,0x02040a30)
    return rows


def _traffic(r,kind,mask):
    rows = _vectors(kind,mask,r.d/'witness.json')
    vectors, bench = r.d/'traffic.hex',r.d/'traffic.v'
    vectors.write_text('\n'.join(rows)+'\n')
    fault = (r.d/'fault.v').read_text().replace('module extension(', 'module broken(')
    bench.write_text(fault+"""module traffic;
reg clk,resetn,valid,ack,replay;
reg [31:0] op,a,b,expected;
wire done,wr,hold;
wire [31:0] z,corrupt;
extension dut(clk,resetn,valid,op,a,b,done,wr,hold,z);
broken fault(clk,resetn,valid,op,a,b,,,,corrupt);
parameter N = """ + str(len(rows)) + """;
reg [131:0] samples [0:N-1];
integer i, errors;
string filename;
initial begin
    if (!$value$plusargs("file=%s",filename)) $fatal(1,"missing file");
    $readmemh(filename,samples);
    errors=0;
    for(i=0;i<N;i=i+1) begin
        clk=i[0];
        {resetn,valid,ack,replay,op,b,a,expected}=samples[i];
        #1;
        if(done!==ack || wr!==ack || hold!==0 || z!==expected) $fatal(1,"reference mismatch %d",i);
        if(replay) begin
            if(corrupt!==0 || expected===0) $fatal(1,"lost carry mismatch");
            $display("WITNESS index=%0d want=%0d mutant=%0d",i,expected,corrupt);
            errors=errors+1;
        end
    end
    if(errors!=1) $fatal(1,"missing replay");
    $display("PASS %0d transactions",N);
    $finish;
end
endmodule
""")
    exe = r.d/'traffic.vvp'
    r.call('traffic-build','iverilog','-g2012','-s','traffic','-o',exe,
           r.d/'extension.v',bench,timeout=20)
    log = r.call('traffic','vvp',exe,f'+file={vectors}',timeout=20)
    require(f'PASS {len(rows)} transactions' in log and 'WITNESS ' in log,'traffic evidence')


def prove(r,kind,mask=0):
    """Check the actual generated file against a universal combinational contract."""
    source = rtl(kind,mask)
    require((r.d/'extension.v').read_text()==source,'wrong extension')
    _miter(r,kind,mask)
    _traffic(r,kind,mask)
