"""Fold the full parallel instruction across two PCPI cycles.

A read first tallies the *other* bank, retaining one byte. PicoRV32 holds
the request and operands through the wait. The second cycle supplies the
requested four lanes and the combined total mod 256. Writes take one cycle.
"""
import json
import random

from tools.record import require
from . import fold
from .hardware import REFERENCE


def rtl(kind='serial',mask=0):
    require(kind=='serial' and type(mask) is int and mask==0,'serial unit')
    # Keep the split selector, counters and final adder. The first cycle
    # includes the base regardless of which bank was requested.
    source = fold.rtl('split')
    changes = (
        ("assign hold = 1'b0;", """reg busy;
reg [7:0] saved;
wire read = req && k<2;
wire bank = busy ? k[0] : !k[0];
assign hold = read && !busy;"""),
        ('assign done=req && k<=2;', 'assign done=(read && busy) || (req && k==2);'),
        ('wire [31:0] u0=k[0] ?', 'wire [31:0] u0=bank ?'),
        ('wire [3:0] sel=k[0] ?', 'wire [3:0] sel=bank ?'),
        ('wire [7:0] subtotal=k[0] ? 0:base;', "wire [7:0] subtotal=busy ? saved:{1'b0,base};"),
        ('endmodule',"""always @(posedge clk) begin
    busy <= hold;
    if (!resetn) saved <= 8'd0;
    else if (hold) saved <= total;
end
endmodule"""))
    for before,after in changes:
        require(source.count(before)==1,'split datapath changed')
        source = source.replace(before,after)
    return source


def contract():
    """Prove both phases, cancellation, reset and preservation for all states.

    Given the PCPI stable-request rule, the two independently checked sums
    partition the eight layers. The first adds the base exactly once. The
    requested lanes come from the second sum. No stability premise is needed
    to prove the local transition or output equations themselves.
    """
    lines = ["""module contract(input clk,resetn,valid,input [31:0] op,a,b,output bad);
wire [31:0] z;
wire done,wr,hold,busy;
wire [7:0] active,saved;
extension dut(.clk(clk),.resetn(resetn),.valid(valid),.op(op),.a(a),.b(b),
              .done(done),.wr(wr),.hold(hold),.z(z),
              .active(active),.busy(busy),.saved(saved));
wire [31:0] cmd=op & 32'hfe00707f;
wire load=valid && resetn && cmd==32'h0400002b;
wire query=valid && resetn && (cmd==32'h0000002b || cmd==32'h0200002b);
wire first=query && !busy;
reg expected_busy;
reg [7:0] expected_mask, expected_saved;
""", REFERENCE, 'genvar i;']
    for j in range(8):
        lines.append(f'wire [31:0] p{j};')
        lines.append(f'for(i=0;i<32;i=i+1) assign p{j}[i]=b[i^{j}];')
    # First cycle selects the complementary bank. Second cycle selects
    # the requested bank. Generate absolute pair indices independently.
    lines.append('wire high_bank=busy ? op[25]:!op[25];')
    for j in range(4):
        lines.append(f"""wire [31:0] q{j}=count(a ^ (high_bank ? p{j+4}:p{j}));
wire [31:0] t{j}=(high_bank ? active[{j+4}]:active[{j}]) ? q{j}:0;""")
    lines.append("""wire [31:0] part=(t0+t1)+(t2+t3);
wire [31:0] combined=(busy ? saved : (count(a)+count(b)))+part;
always @(posedge clk) begin
    expected_busy <= first;
    expected_mask <= !resetn ? 0 : load ? a[7:0] : active;
    expected_saved <= !resetn ? 0 : first ? combined[7:0] : saved;
end
wire returning=query && expected_busy;
wire ack=load || returning;
wire [31:0] total=expected_saved+part;
wire [31:0] lanes=q0 | (q1<<6) | (q2<<12) | (q3<<18);
(* keep *) wire [31:0] reference=returning ? (total<<24) | lanes : 0;
wire [31:0] result=returning ? (combined<<24) | lanes : 0;
assign bad=active!=expected_mask || busy!=expected_busy || saved!=expected_saved ||
           hold!=(query && !expected_busy) || done!=ack || wr!=ack || z!=result || z!=reference;
endmodule
""")
    return '\n'.join(lines)


def _miter(r):
    spec = r.d/'contract.v'
    spec.write_text(contract())
    witness = r.d/'witness.json'
    require(not witness.exists(),'stale witness')
    for fault in (False,True):
        path = r.d/'extension.v'
        check = '-verify'
        if fault:
            text = path.read_text()
            site = 'saved <= total;'
            require(text.count(site)==1,'mutation site')
            path = r.d/'fault.v'
            path.write_text(text.replace(site,"saved <= {1'b0,total[6:0]};"))
            check = ("-falsify -set-at 1 active 240 -set-at 1 busy 0 -set resetn 1 "
                     "-set valid 1 -set op 43 -set a 32'hffffffff -set b 0")
        script = (f'read_verilog {path}; expose extension/active extension/busy extension/saved; '
                  f'read_verilog {spec}; prep -top contract -flatten; opt -full; techmap; opt -full; '
                  f'sat -seq 2 -prove-skip 1 {check} -prove bad 0 -show-inputs -show active '
                  f'-show busy -show saved -show z -show reference -dump_json {witness}')
        log = r.call('mutant' if fault else 'proof','yosys','-p',script,timeout=24)
        require(('FAIL!' if fault else 'SUCCESS!') in log and witness.exists()==fault,
                'serial proof or mutation witness missing')


def _word(mask,k,a,b):
    """Count all eight matchings directly, with no bank decomposition."""
    edges = [sum(((a>>i)^(b>>(i^j)))&1 for i in range(32)) for j in range(8)]
    total = a.bit_count()+b.bit_count()+sum(x for j,x in enumerate(edges) if mask>>j&1)
    lanes = sum(edges[4*k+j]<<(6*j) for j in range(4))
    return ((total&255)<<24) | lanes


def _vectors(witness):
    waves = {s['name']:s for s in json.loads(witness.read_text())['signal']}

    def values(name):
        return [int(x,2) for x in waves[name]['data'] if x]

    # In WaveJSON an unchanged bus appears once for the two clocks.
    for key,value in [('active',240),('a',0xffffffff),('b',0),('op',43)]:
        require(set(values(key))=={value},'wrong lost-carry input')
    expected = _word(240,0,0xffffffff,0)
    mutant = expected^(1<<31)
    require(values('reference')[-1]==expected and values('z')==[0,mutant]
            and waves['busy']['wave']=='401'
            and all(waves[k]['wave'] in ('41.','411') for k in ('valid','resetn')),
            'wrong lost-carry output')
    rows = []
    active = 0

    def emit(op,a,b,resetn=1,valid=1,cancel=False):
        nonlocal active
        def clock(done,hold,z):
            control = (resetn<<3)|(valid<<2)|(done<<1)|hold
            rows.append(f'{control:x}{op:08x}{b:08x}{a:08x}{z:08x}')

        cmd = op&0xfe00707f
        if not resetn:
            active = 0
        if resetn and valid and cmd in (43,0x0200002b):
            clock(0,1,0)
            if not cancel:
                clock(1,0,_word(active,op>>25,a,b))
        elif resetn and valid and cmd==0x0400002b:
            active = a&255
            clock(1,0,0)
        else:
            clock(0,0,0)

    write = 0x0400002b
    emit(write,255,0,resetn=0)
    emit(write,values('active')[0],0)
    emit(values('op')[0],values('a')[0],values('b')[0])
    emit(write,0,0,valid=0)
    emit(write^1,0,0)
    emit(write|0x1000,0,0)
    emit(43,0xffffffff,0)
    emit(43,1,2,cancel=True)
    emit(43,1,2,resetn=0)
    emit(43,1,2)
    rng = random.Random(715)
    for mask in range(256):
        emit(write,mask|(rng.getrandbits(24)<<8),rng.getrandbits(32))
        a,b = rng.getrandbits(32),rng.getrandbits(32)
        for k in (0,1):
            op = (k<<25)|43|(rng.getrandbits(32)&0x01ff8f80)
            emit(op,a,b)
            emit(op,0xffffffff,0)
    for k in range(128):
        emit((k<<25)|0x01ff8fab,0x54022347,0xf9003040)
    return rows,mutant


def _traffic(r):
    rows,mutant = _vectors(r.d/'witness.json')
    vectors,bench = r.d/'traffic.hex',r.d/'traffic.v'
    vectors.write_text('\n'.join(rows)+'\n')
    broken = (r.d/'fault.v').read_text().replace('module extension(', 'module broken(')
    parallel = fold.rtl('parallel').replace('module extension(', 'module parallel(')
    bench.write_text(broken+parallel+f"""
module traffic;
localparam N={len(rows)};
reg clk,resetn,valid,ack,stall;
reg [31:0] op,a,b,expected;
wire done,wr,hold;
wire [31:0] z,corrupt,instant;
extension dut(clk,resetn,valid,op,a,b,done,wr,hold,z);
broken fault(clk,resetn,valid,op,a,b,,,,corrupt);
parallel rival(clk,resetn,valid,op,a,b,,,,instant);
reg [131:0] samples [0:N-1];
integer i;
string filename;
initial begin
    if (!$value$plusargs("file=%s",filename)) $fatal(1,"missing file");
    $readmemh(filename,samples);
    clk=0;
    for(i=0;i<N;i=i+1) begin
        {{resetn,valid,ack,stall,op,b,a,expected}}=samples[i];
        #1;
        if(done!==ack || wr!==ack || hold!==stall || z!==expected)
            $fatal(1,"transaction %0d got %h expected %h",i,z,expected);
        if(!stall && instant!==expected) $fatal(1,"parallel mismatch %0d",i);
        if(i==3) begin
            if(corrupt!==32'h{mutant:08x} || corrupt===z) $fatal(1,"missing mutation");
            $display("WITNESS %0d %0d",z,corrupt);
        end
        clk=1; #1; clk=0; #1;
    end
    $display("PASS %0d clocks",N);
    $finish;
end
endmodule
""")
    exe = r.d/'traffic.vvp'
    r.call('traffic-build','iverilog','-g2012','-s','traffic','-o',exe,
           r.d/'extension.v',bench,timeout=20)
    log = r.call('traffic','vvp',exe,f'+file={vectors}',timeout=20)
    require(f'PASS {len(rows)} clocks' in log and 'WITNESS ' in log,'serial traffic')


def prove(r,kind='serial',mask=0):
    require((r.d/'extension.v').read_text()==rtl(kind,mask),'wrong serial unit')
    _miter(r)
    _traffic(r)
