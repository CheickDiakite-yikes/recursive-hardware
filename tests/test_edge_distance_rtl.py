"""A tailored probe returns the exact number of wrong layer settings.

Let q=2**width and h=q/2+1, width>=2. Pad a chosen subset S to h-1
ones using coordinates outside all n probe placements. Give the second
operand one bit whose images under the n matchings are distinct. The layer
values are h-2 on S and h elsewhere. Removing s intended and adding t
unintended positions changes the total by

    h*t - (h-2)*s = h*(t+s) - q*s.

Since h*h is 1 modulo q, multiplying the difference by h recovers the
distance from S modulo q. Use n<q for an exact integer. If S is the
target's complement, subtract the recovered distance from n. Taking the
smaller side always permits padding, given h-1 spare coordinates.

A fixed target has n+1 possible distances. Thus a single scalar reply
needs ceil(log2(n+1)) bits, regardless of how the query is tailored.
For n=8 the four useful bits are bits 27:24 of the PCPI result. This
does not reduce the physical width of the bus.
"""
from math import comb
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from edgepulse.serial import rtl


def query(target):
    fillers = 8-target.bit_count()
    return (1<<32) | ((1<<fillers)-1)<<8 | target


def expected_packets(word):
    # Count occupied endpoints directly. No use of the distance formula,
    # masking logic, bank accumulators, or assumed layer values 7 and 9.
    edges = [sum((word & ((1<<i)|(1<<(32+(i^j))))).bit_count()==1
                 for i in range(32)) for j in range(8)]
    lanes = sum(x<<(6*i) for i,x in enumerate(edges[:4]))
    scores = [word.bit_count()]
    for x in edges:
        scores += [s+x for s in scores]
    return [(s<<24) | lanes for s in scores]


def distance(target,packet):
    low_nibble = (packet>>24)&15
    return (9*(low_nibble-9-7*target.bit_count()))%16


BENCH = """
module bench;
reg clk,resetn,valid;
reg [31:0] op,a,b,sample;
wire done,wr,hold;
wire [31:0] z;
reg [63:0] probes [0:255];
integer actual,target,fd;
extension dut(clk,resetn,valid,op,a,b,done,wr,hold,z);

task tick(input ack,input stall,input result);
begin
    #1;
    if(done!==ack || wr!==ack || hold!==stall || (!result && z!==0))
        $fatal(1,"handshake at actual %0d target %0d",actual,target);
    sample=z;
    clk=1; #1; clk=0; #1;
end
endtask

initial begin
    $readmemh("probes.hex",probes);
    fd=$fopen("answers.hex","w");
    if(!fd) $fatal(1,"no output file");
    clk=0; resetn=0; valid=1; op=32'h0400002b; a=0; b=0;
    tick(0,0,0);
    resetn=1;
    for(actual=0;actual<256;actual=actual+1) begin
        op=32'h0400002b; a=actual; b=0;
        tick(1,0,0);
        for(target=0;target<256;target=target+1) begin
            op=32'h0000002b;
            {b,a}=probes[target];
            tick(0,1,0);
            tick(1,0,1);
            $fdisplay(fd,"%08h",sample);
        end
    end
    $fclose(fd);
    $finish;
end
endmodule
"""


class DistanceTest(unittest.TestCase):
    def test_every_eight_bit_mask(self):
        for target in range(256):
            word = query(target)
            self.assertEqual(word.bit_count(),9)
            self.assertEqual(word>>32,1)
            self.assertEqual(word&255,target)
            packets = expected_packets(word)
            self.assertLess(max(packets),1<<32)
            recovered = [distance(target,p) for p in packets]
            self.assertEqual(recovered,[(target^actual).bit_count() for actual in range(256)])
            self.assertEqual([recovered.count(d) for d in range(9)],[comb(8,d) for d in range(9)])

    def test_abstract_sizes_and_complement_orientation(self):
        # All cardinality triples, including targets larger than h-1.
        # For fixed target size r, all possible masks are represented by
        # the count u of present target bits and v of present non-targets.
        for width in range(2,7):
            q = 1<<width
            h = q//2+1
            self.assertEqual(h*h%q,1)
            for n in range(1,q):
                for r in range(n+1):
                    flip = r>n-r
                    selected = min(r,n-r)
                    self.assertTrue(0<=h-1-selected<=h-1)
                    reference = h+(h-2)*selected
                    for u in range(r+1):
                        for v in range(n-r+1):
                            inside,outside = (v,u) if flip else (u,v)
                            obs = (h+(h-2)*inside+h*outside)%q
                            decoded = h*(obs-reference)%q
                            if flip:
                                decoded = n-decoded
                            self.assertEqual(decoded,r-u+v,(width,n,r,u,v))

    def test_sharp_boundaries(self):
        for width in (2,3,4,5,8,16,31,64):
            q = 1<<width
            h = q//2+1
            # Target empty, actual all ones. At n=q the empty and full
            # masks have identical residues, and q+1 answers cannot fit.
            self.assertEqual((h+q*h)%q,h%q)
            self.assertEqual((h*((h+(q-1)*h)%q-h))%q,q-1)
        # Width one is outside the involution proof. h=2 is not invertible.
        self.assertEqual(2*2%2,0)
        # A full complement reverses the sign of the difference.
        # Invalid decoding against a size-8 target gives 15, not 1.
        self.assertEqual(9*((9+7*9)-(9+8*9))%16,15)

    @unittest.skipUnless(shutil.which('iverilog') and shutil.which('vvp'),
                         'Icarus required for emitted serial extension')
    def test_all_serial_distances(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            (path/'probes.hex').write_text(''.join(f'{query(m):016x}\n' for m in range(256)))
            (path/'unit.v').write_text(rtl('serial',0)+BENCH)
            for cmd in (['iverilog','-g2012','-s','bench','-o','sim','unit.v'],['vvp','sim']):
                run = subprocess.run(cmd,cwd=path,capture_output=True,text=True,timeout=25)
                self.assertEqual(run.returncode,0,(run.stdout+run.stderr)[-500:])
            packets = [int(p,16) for p in (path/'answers.hex').read_text().splitlines()]
        self.assertEqual(len(packets),65536)
        for target in range(256):
            observed = packets[target::256]
            self.assertEqual(observed,expected_packets(query(target)))
            for actual,packet in enumerate(observed):
                self.assertEqual(distance(target,packet),(target^actual).bit_count())
