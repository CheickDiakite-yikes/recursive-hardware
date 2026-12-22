"""Check a specified mask with one scalar read of a stable serial unit.

For a target M let S be M or its complement and r = |S|. Place S at
the low eight positions of a and put b = 1. Each matching puts b's single
one in a different position j. If h is the total input population, the
layer counts are h-2 on S and h elsewhere. With S=M, missing s intended
bits and adding t unintended bits changes the total by h(t-s)+2s.

Eight filler ones give h=r+9 > 2r, so cancellation is impossible. A
single parity filler instead makes h odd and h>r. Equality forces h to
divide 2s, hence s=0 and t=0. When S is the complement, interchange s
and t and negate the difference. Choosing the smaller side therefore works.
The low index placements suffice because these permutations send position
zero to distinct indices. The argument extends to any such family with a
spare coordinate and totals that do not alias in the returned field.

This verifies equality with a target. It cannot identify an unknown mask.
Three copies and majority of the equality bits tolerate one bad byte.
With two queries, feed a correct-mask response then a wrong-mask response
to either world. Each has at most one corruption, even with adaptivity.
"""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from edgepulse.serial import rtl


def probe(target,variant):
    if variant=='eight':
        return 0xff00 | target
    if variant=='smaller' and target.bit_count()>4:
        target ^= 255
    return target | ((target.bit_count()&1)<<8)


def oracle(a):
    # Direct endpoint counts, independent of the closed form and the RTL.
    d = (1<<32) | a
    edges = [sum((d & ((1<<i)|(1<<(32+(i^j))))).bit_count()==1 for i in range(32))
             for j in range(8)]
    lanes = sum(edges[i]<<(6*i) for i in range(4))
    scores = [d.bit_count()]
    for e in edges:
        scores += [x+e for x in scores]
    return [(score<<24) | lanes for score in scores]


BENCH = """
module bench;
reg clk,resetn,valid;
reg [31:0] op,a,b,sample;
wire done,wr,hold;
wire [31:0] z;
reg [31:0] probes [0:N-1];
integer actual,i,fd;
extension dut(clk,resetn,valid,op,a,b,done,wr,hold,z);
task tick(input ack,input stall,input result);
begin
    #1;
    if(done!==ack || wr!==ack || hold!==stall || (!result && z!==0))
        $fatal(1,"handshake at actual %0d query %0d",actual,i);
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
        for(i=0;i<N;i=i+1) begin
            op=32'h0000002b; a=probes[i]; b=1;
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


class KnownMaskTest(unittest.TestCase):
    def test_distinguish_each_target_and_range(self):
        for variant,maximum in [('eight',137),('odd',67),('smaller',39)]:
            largest = 0
            for target in range(256):
                a = probe(target,variant)
                scores = [word>>24 for word in oracle(a)]
                h = 1+a.bit_count()
                expected = h*(1+target.bit_count())-2*(a&target).bit_count()
                matches = [m for m,value in enumerate(scores) if value==expected]
                self.assertEqual(matches,[target],(variant,target))
                largest = max(largest,max(scores))
            self.assertEqual(largest,maximum)

    def test_missing_filler_can_hide_damage(self):
        # Without a filler the odd target 1 gives h=2 and its only layer
        # has zero cost. Removing it leaves the same total.
        self.assertEqual(oracle(1)[0],oracle(1)[1])

    def test_modular_limit_of_smaller_side_recipe(self):
        # A mathematical generalization, not a claim about a wider RTL unit.
        # For n matchings choose |S|=r<=n/2. A mask differing from S by
        # s removals and t additions gives this change, or its negative
        # when S denotes the complement. The n=36 box covers all n<=36.
        def delta(r,s,t):
            h = 1+r+(r&1)
            return h*(t-s)+2*s

        for r in range(19):
            for s in range(r+1):
                for t in range(36-r+1):
                    if s or t:
                        self.assertNotEqual(delta(r,s,t)%256,0,(r,s,t))
        # At n=37 choose seven intended positions, keep five and add
        # all thirty unintended positions. Both totals have the same byte.
        self.assertEqual(delta(7,2,30),256)

    def test_one_bad_byte(self):
        # An equality check reduces every actual/target case to two
        # possibilities. Sweep every expected byte and every substitution.
        for expected in range(256):
            other = expected^1
            for correct in (True,False):
                good = expected if correct else other
                for replacement in range(256):
                    votes = 2*(good==expected)+(replacement==expected)
                    self.assertEqual(votes>=2,correct)

    @unittest.skipUnless(shutil.which('iverilog') and shutil.which('vvp'),
                         'Icarus required to test emitted serial RTL')
    def test_all_requested_and_actual_masks(self):
        inputs = [probe(m,variant) for variant in ('eight','smaller') for m in range(256)]
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            (path/'probes.hex').write_text(''.join(f'{x:08x}\n' for x in inputs))
            bench = BENCH.replace('module bench;',f'module bench; localparam N={len(inputs)};')
            (path/'unit.v').write_text(rtl('serial',0)+bench)
            for cmd in (['iverilog','-g2012','-s','bench','-o','sim','unit.v'],['vvp','sim']):
                run = subprocess.run(cmd,cwd=path,capture_output=True,text=True,timeout=35)
                self.assertEqual(run.returncode,0,(run.stdout+run.stderr)[-500:])
            actual = [int(x,16) for x in (path/'answers.hex').read_text().splitlines()]
        self.assertEqual(len(actual),len(inputs)*256)
        for j,a in enumerate(inputs):
            target = j%256
            observed = actual[j::len(inputs)]
            self.assertEqual(observed,oracle(a),(j,target))
            expected = observed[target]>>24
            self.assertEqual([i for i,x in enumerate(observed) if x>>24==expected],[target])
