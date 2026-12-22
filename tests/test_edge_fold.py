"""PCPI traffic and post-clock state with an independent, bit-pair score model."""
import random
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from edgepulse.fold import rtl


# Build 256 two-bit masks. A pair contributes precisely when its masked
# population is one, independently of swaps, lane multiplexers and RTL sums.
PAIRS = tuple(tuple((1<<i) | (1<<(32+(i^j))) for i in range(32)) for j in range(8))
WORD = (1<<32)-1


def counts(d):
    return [sum((pair & d).bit_count()==1 for pair in layer) for layer in PAIRS]


def answer(kind,mask,k,d):
    edges = counts(d)
    n = 2 if kind=='dual' else 4
    query = range(k*n,(k+1)*n)
    visible = query if kind=='split' else range(8)
    subtotal = 0 if kind=='split' and k==1 else d.bit_count()
    subtotal += sum(edges[j] for j in visible if mask>>j&1)
    packed = sum(edges[j]<<(6*slot) for slot,j in enumerate(query))
    return packed | ((subtotal & 255)<<24)


def traffic(kind,mask):
    """Emit requests, expected signals before clock, mask after clock."""
    rng = random.Random(5309)
    fixed = kind=='dual'
    reads = range(4 if fixed else 2)
    active = mask
    rows = []

    def emit(k,d,resetn=1,valid=1,flip=0):
        nonlocal active
        op = (k<<25 | 43 | (rng.getrandbits(32)&0x01ff8f80)) ^ flip
        # flip only targets opcode or funct3. Never derive expected behavior
        # from the DUT decoder or a previously observed response.
        read = k in reads
        write = not fixed and k==2
        ok = int(resetn and valid and flip==0 and (read or write))
        z = answer(kind,active,k,d) if ok and read else 0
        if not fixed:
            if not resetn:
                active = 0
            elif ok and write:
                active = d & 255
        control = resetn*8+valid*4+ok*2
        rows.append(f'{control:x}{op:08x}{d:016x}{z:08x}{active:02x}')

    # Reset dominates even a valid write. Function 2 is a read on dual.
    emit(2,WORD,resetn=0)
    emit(0,WORD)
    emit(2,0x8091)
    emit(2,0x4022)
    emit(2,WORD,valid=0)
    for k in reads:
        for d in (0,WORD,WORD<<32,(1<<64)-1,0x8000000000000001):
            emit(k,d)
        emit(k,WORD,valid=0)
    for k in range(4):
        for bit in (0,1,2,3,4,5,6,12,13,14):
            emit(k,WORD,flip=1<<bit)
    for k in range(128):
        emit(k,rng.getrandbits(64))
    emit(2,0xff)
    emit(0,WORD,resetn=0,valid=0)
    emit(1,WORD)

    if not fixed:
        for subset in range(256):
            emit(2,(rng.getrandbits(56)<<8) | subset)
            # A single asymmetric input catches wrong selected-layer routing.
            d = rng.getrandbits(64)
            for k in reads:
                emit(k,d)
                emit(k,WORD)
    # Pair cancellations exercise every low-bit to high-bit connection.
    for layer in PAIRS:
        for pair in layer:
            for k in reads:
                emit(k,pair)
    for _ in range(32):
        d = rng.getrandbits(64)
        for k in reads:
            emit(k,d)
    return rows


BENCH = """
module bench;
reg clk, resetn, valid, ack, unused;
reg [31:0] op, a, b, expected;
reg [7:0] after_mask;
wire done, wr, hold;
wire [31:0] z;
extension dut(clk,resetn,valid,op,a,b,done,wr,hold,z);
reg [139:0] rows [0:N-1];
integer i;
initial begin
    $readmemh("rows.hex",rows);
    clk = 0;
    for (i=0; i<N; i=i+1) begin
        {resetn,valid,ack,unused,op,b,a,expected,after_mask}=rows[i];
        #1;
        if (done!==ack || wr!==ack || hold!==0 || z!==expected)
            $fatal(1,"row %0d op=%h a=%h b=%h z=%h want=%h signals=%b%b%b",
                   i,op,a,b,z,expected,done,wr,hold);
        clk=1;
        #1;
        if (dut.active!==after_mask)
            $fatal(1,"row %0d op=%h active=%h want=%h",i,op,dut.active,after_mask);
        clk=0;
        #1;
    end
    $display("PASS %0d",N);
    $finish;
end
endmodule
"""


class FoldTest(unittest.TestCase):
    def test_parameter_domain(self):
        for kind,mask in [('dual',256),('dual',-1),('dual',True),('dual',None),
                          ('split',1),('parallel',128),('tile',0)]:
            with self.subTest(kind=kind,mask=mask), self.assertRaises(ValueError):
                rtl(kind,mask)

    def test_total_byte_scope(self):
        # One matching plus the base costs at most two per pair. Every
        # additional matching costs at most 32. WORD attains this bound.
        for lo in (0,1):
            for hi in (0,1):
                self.assertLessEqual(lo+hi+(lo^hi),2)
        for mask in range(256):
            n = mask.bit_count()
            exact = 32+32*n
            parts = sum(answer('split',mask,k,WORD)>>24 for k in (0,1))
            self.assertEqual(parts,exact)
            if n<=4:
                self.assertLessEqual(exact,160)
            for kind in ('dual','parallel'):
                self.assertEqual(answer(kind,mask,0,WORD)>>24,exact%256)
        self.assertEqual(answer('parallel',0x7f,0,WORD)>>24,0)
        self.assertEqual(answer('dual',255,3,WORD)>>24,32)

    @unittest.skipUnless(shutil.which('iverilog') and shutil.which('vvp'),
                         'Icarus Verilog required for RTL traffic')
    def test_independent_traffic(self):
        for kind,mask in [('parallel',0),('split',0),('dual',0),('dual',0xa5),
                          ('dual',0x7f),('dual',255)]:
            with self.subTest(kind=kind,mask=mask), tempfile.TemporaryDirectory() as d:
                samples = traffic(kind,mask)
                path = Path(d)
                (path/'rows.hex').write_text('\n'.join(samples)+'\n')
                bench = BENCH.replace('module bench;',f'module bench; localparam N={len(samples)};')
                (path/'test.v').write_text(rtl(kind,mask)+bench)
                for cmd in (['iverilog','-g2012','-s','bench','-o','test.vvp','test.v'],
                            ['vvp','test.vvp']):
                    out = subprocess.run(cmd,cwd=path,capture_output=True,text=True,timeout=15)
                    self.assertEqual(out.returncode,0,out.stdout+out.stderr)
                self.assertIn(f'PASS {len(samples)}',out.stdout)


if __name__=='__main__':
    unittest.main()
