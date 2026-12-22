"""Compile a 64-pixel distance operation for PicoRV32's PCPI port.

Operands are the low and high halves of the XOR difference image. Mode
0 measures the selected pixels. Mode 2 always measures all 64 pixels.
Only the programmable circuit accepts mode 1, an atomic mask replacement.
"""
import json

from tools.record import require

FULL = (1 << 64) - 1


def rtl(mask: int | None) -> str:
    """None selects a writable register. Every integer specializes the tree."""
    require(mask is None or (type(mask) is int and 0 <= mask <= FULL), '64-bit mask')
    lines = ["""module extension(input clk,resetn,valid,input [31:0] op,a,b,
                 output done,wr,hold,output [31:0] z);
wire [6:0] k = op[31:25];
wire req = resetn && valid && op[6:0] == 7'd43 && op[14:12] == 0;
wire [63:0] raw = {b,a};
assign wr = done;
assign hold = 1'b0;"""]
    if mask is None:
        lines.append("""reg [63:0] active;
assign done = req && k <= 7'd2;
always @(posedge clk) begin
    if (!resetn) active <= 64'hffffffffffffffff;
    else if (done && k == 7'd1) active <= raw;
end
wire [63:0] bits = raw & (active | {64{k == 7'd2}});""")
    else:
        lines.append("""assign done = req && (k == 0 || k == 7'd2);
wire [63:0] bits = raw;""")

    # Keep one adder per distinct nonempty subtree, sharing unchanged
    # subtrees with the full-popcount instruction. Seven bits include 64.
    names = {}

    def tree(lo, size, select):
        if not select:
            return "7'd0"
        if size == 1:
            return "{6'b0, bits[%d]}" % lo
        half = size // 2
        low = select & ((1 << half) - 1)
        high = select >> half
        if not low:
            return tree(lo+half, half, high)
        if not high:
            return tree(lo, half, low)
        pair = tree(lo, half, low), tree(lo+half, half, high)
        if pair not in names:
            name = f'sum{len(names)}'
            lines.append(f'wire [6:0] {name} = {pair[0]} + {pair[1]};')
            names[pair] = name
        return names[pair]

    masked = tree(0, 64, FULL if mask is None else mask)
    plain = tree(0, 64, FULL)
    lines.extend([f'wire [6:0] score = (k == 0) ? {masked} : {plain};',
                  "assign z = (done && k != 1) ? {25'b0,score} : 32'b0;",
                  'endmodule', ''])
    return '\n'.join(lines)


def contract(mask):
    """Independent packed-opcode decoder and population sum by octets."""
    pins = ',.active(active)' if mask is None else ''
    write = 'command == 32\'h0200002b' if mask is None else "1'b0"
    lines = [f"""module contract(input clk, resetn, valid, input [31:0] op, a, b, output bad);
wire [31:0] z;
wire done, wr, hold;
wire [63:0] active;
extension dut(.clk(clk),.resetn(resetn),.valid(valid),.op(op),.a(a),.b(b),
  .done(done),.wr(wr),.hold(hold),.z(z){pins});
wire [31:0] command = op & 32'hfe00707f;
wire masked = command == 32'h0000002b;
wire write = {write};
wire plain = command == 32'h0400002b;
wire accept = valid && resetn && (masked || write || plain);
wire [63:0] data = {{b,a}};"""]
    if mask is None:
        lines.append("""reg [63:0] expected;
always @(posedge clk)
    expected <= !resetn ? ~64'b0 : (write && valid) ? data : active;
wire mismatch = expected != active;""")
    else:
        lines.append(f"""assign active = 64'h{mask:016x};
wire [63:0] expected = active;
wire mismatch = 1'b0;""")
    lines.append("""function [31:0] octet;
    input [7:0] x;
    begin
        octet = ((x[0]+x[1])+(x[2]+x[3])) + ((x[4]+x[5])+(x[6]+x[7]));
    end
endfunction
function [31:0] count;
    input [63:0] x;
    begin
        count = ((octet(x[7:0]) + octet(x[15:8])) + (octet(x[23:16]) + octet(x[31:24])))
              + ((octet(x[39:32]) + octet(x[47:40])) + (octet(x[55:48]) + octet(x[63:56])));
    end
endfunction
wire [31:0] distance = count(plain ? data : data & expected);
wire [31:0] reference = (accept && !write) ? distance : 32'b0;
assign bad = mismatch || (done != accept) || (wr != accept) || hold || (z != reference);
endmodule
""")
    return '\n'.join(lines)


def _miter(r, mask):
    """A universal single-step transition check, or combinational for static."""
    design = r.d/'extension.v'
    spec = r.d/'contract.v'
    spec.write_text(contract(mask))
    witness = r.d/'witness.json'
    require(not witness.exists(), 'stale witness')
    # Expose the register for observation only. Its initial value and both
    # cycles of input are unconstrained. Compare next state to the previous
    # state's specified transition, and current outputs to that state's count.
    expose = 'expose extension/active;' if mask is None else ''
    seq = '-seq 2 -prove-skip 1' if mask is None else ''
    for fault in (False, True):
        source = design
        replay = ''
        if fault:
            source = r.d/'fault.v'
            old, new = (('active <= raw;', 'active <= {active[63:32],a};') if mask is None else
                        ("{25'b0,score}", "{26'b0,score[5:0]}"))
            require(design.read_text().count(old) == 1, 'mutation site')
            source.write_text(design.read_text().replace(old, new))
            # Only constrain the mutant. Seek a reachable witness after
            # reset, with the very next operation reading the upper half.
            if mask is None:
                replay = ("-set-at 1 active 64'hffffffffffffffff -set-at 2 resetn 1 "
                          "-set-at 2 valid 1 -set-at 2 op 43 -set-at 2 a 0 -set-at 2 b 32'hffffffff")
        command = (f'read_verilog {source}; {expose} read_verilog {spec}; '
                   f'prep -top contract -flatten; opt -full; '
                   f'sat {"-falsify" if fault else "-verify"} {seq} {replay} -prove bad 0 '
                   f'-show-inputs -show z -show reference -show active -dump_json {witness}')
        log = r.call('mutant' if fault else 'proof', 'yosys', '-p', command, timeout=30)
        require(('FAIL!' if fault else 'SUCCESS!') in log and witness.exists() == fault,
                'missing proof or mutation witness')


def _vectors(mask, witness):
    """Replay the SAT witness then drive back-to-back transactions."""
    waves = {s['name']: s for s in json.loads(witness.read_text())['signal']}

    def first(name):
        return int(next(s for s in waves[name]['data'] if s), 2)

    active = FULL if mask is None else mask
    rows = []

    def emit(op, data, resetn=True, valid=True, replay=False):
        nonlocal active
        code = op & 0xfe00707f
        ack = resetn and valid and (code in (43, 0x0400002b)
                                    or (code == 0x0200002b and mask is None))
        z = 0
        if not resetn:
            active = FULL if mask is None else mask
        elif ack and code == 0x0200002b:
            active = data
        elif ack:
            z = (data & active if code == 43 else data).bit_count()
        ctrl = (resetn << 3) | (valid << 2) | (ack << 1) | replay
        rows.append(f'{ctrl:x}{op:08x}{data:016x}{z:08x}')

    emit(43, 0, resetn=False)
    op, data = first('op'), first('a') | first('b') << 32
    if mask is None:
        require(op & 0xfe00707f == 0x0200002b and data >> 32 != 0xffffffff, 'torn write witness')
        emit(op, data)
        emit(43, 0xffffffff00000000, replay=True)
    else:
        require(data == FULL and (op & 0xfe00707f == 0x0400002b or
                (mask == FULL and op & 0xfe00707f == 43)), 'carry witness')
        emit(op, data, replay=True)
    write = 0x0200002b
    emit(write, 0)
    emit(43, FULL)
    emit(write, 0, resetn=False)
    emit(43, FULL)
    emit(0x0400002b, FULL)
    for i in range(64):
        bit = 1 << i
        emit(write, FULL ^ bit)
        emit(write, bit)
        emit(write, 0, valid=False)
        emit(write | 0x1000, 0)
        emit(write ^ 1, 0)
        emit(43, bit)
        emit(43, FULL ^ bit)
        emit(0x0400002b, bit)
    for k in range(128):
        emit((k << 25) | 0x01ff8fab, FULL)
    return rows


def _traffic(r, mask):
    rows = _vectors(mask, r.d/'witness.json')
    vectors, bench = r.d/'traffic.hex', r.d/'traffic.v'
    vectors.write_text('\n'.join(rows) + '\n')
    fault = (r.d/'fault.v').read_text().replace('module extension(', 'module broken(')
    bench.write_text(fault + """module traffic;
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
    clk=0;
    errors=0;
    for(i=0;i<N;i=i+1) begin
        {resetn,valid,ack,replay,op,b,a,expected} = samples[i];
        #1;
        if (done!==ack || wr!==ack || hold!==0 || z!==expected) $fatal(1,"reference mismatch %d",i);
        if (replay) begin
            if (^corrupt===1'bx || corrupt===expected) $fatal(1,"fault survived");
            $display("WITNESS index=%0d want=%0d mutant=%0d",i,expected,corrupt);
            errors=errors+1;
        end
        #1 clk=1;
        #1 clk=0;
    end
    if (errors!=1) $fatal(1,"missing replay");
    $display("PASS %0d transactions",N);
    $finish;
end
endmodule
""")
    exe = r.d/'traffic.vvp'
    r.call('traffic-build', 'iverilog', '-g2012', '-s', 'traffic', '-o', exe,
           r.d/'extension.v', bench, timeout=20)
    log = r.call('traffic', 'vvp', exe, f'+file={vectors}', timeout=20)
    require(f'PASS {len(rows)} transactions' in log and 'WITNESS ' in log, 'traffic evidence')


def prove(r, mask):
    """Require that the verified file matches the compiler output."""
    path = r.d/'extension.v'
    source = rtl(mask)
    if not path.exists():
        path.write_text(source)
    require(path.read_text() == source, 'wrong extension')
    _miter(r, mask)
    _traffic(r, mask)
