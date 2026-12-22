"""Four probes identify a stable eight-bit mask despite one arbitrary bad total.

Lower bound, including adaptive queries: one probe cannot separate the 70
weight-four masks. Each E is a sum of XORs across a perfect matching, so
all E have parity popcount(x) mod 2. Four E values sum to one of the 65 even
integers from 0 through 128. Adding the common base and packing the byte
cannot create more outcomes. The low lanes are mask-independent.

Pick two masks that tie on the strategy's first query. Answer the second
query truthfully for the first mask and the third truthfully for the second
mask. The strategy sees the same transcript with at most one substitution
in either world, even when it chooses each query from preceding replies.
This also rules out earlier stopping. It assumes no other source of mask
information, an unchanged mask, and at most one corrupted high byte.
"""
from itertools import combinations
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from edgepulse.serial import rtl


PROBES = (0x98a865f0fd07a60f, 0x9b870fdb894bffe1,
          0x7ba17a87ae4ea8c8, 0x74c34fbb71c35ce2)
# All matchings have distinct counts on this additional diagnostic input.
SINGLETON = 0x5a3724e958a6172d


def layers(word):
    # Independent reference. Each matching counts pairs with exactly one
    # occupied endpoint. No bank selection, XOR of words, or temporal fold.
    return tuple(sum((word & ((1<<i) | (1<<(32+(i^j))))).bit_count()==1
                     for i in range(32)) for j in range(8))


def expected(word,mask):
    edges = layers(word)
    score = word.bit_count()+sum(e for i,e in enumerate(edges) if mask & (1<<i))
    # Check the complete mode-zero word, including the four packed lanes.
    return (score<<24) | sum(e<<(6*i) for i,e in enumerate(edges[:4]))


def signatures():
    return [tuple(expected(w,m)>>24 for w in PROBES) for m in range(256)]


def triples(code):
    a,b,c,d = code
    return ((b,c,d),(a,c,d),(a,b,d),(a,b,c))


def erasure_decoder(codes):
    # Ignore each possible fault location. Two different masks passing
    # these checks would agree on at least two coordinates, which is excluded.
    by_missing = [{} for _ in range(4)]
    for mask,code in enumerate(codes):
        for table,key in zip(by_missing,triples(code)):
            if key in table:
                raise ValueError('nonunique triple')
            table[key] = mask

    def decode(received):
        for table,key in zip(by_missing,triples(received)):
            if key in table:
                return table[key]
        return None

    return decode


BENCH = """
module bench;
reg clk,resetn,valid;
reg [31:0] op,a,b,sample;
wire done,wr,hold;
wire [31:0] z;
reg [63:0] probes [0:3];
integer m,j;
extension dut(clk,resetn,valid,op,a,b,done,wr,hold,z);

task tick(input ack,input stall,input result);
begin
    #1;
    if(done!==ack || wr!==ack || hold!==stall || (!result && z!==0))
        $fatal(1,"bad handshake at mask %0d query %0d",m,j);
    sample=z;
    clk=1; #1; clk=0; #1;
end
endtask

initial begin
    $readmemh("probes.hex",probes);
    clk=0; resetn=0; valid=1; op=32'h0400002b; a=0; b=0;
    tick(0,0,0);
    resetn=1;
    for(m=0;m<256;m=m+1) begin
        op=32'h0400002b; a=m; b=0;
        tick(1,0,0);
        for(j=0;j<4;j=j+1) begin
            op=32'h0000002b;
            {b,a}=probes[j];
            tick(0,1,0);
            tick(1,0,1);
            $display("READ %0d %0d %08h",m,j,sample);
        end
    end
    $finish;
end
endmodule
"""


class SignatureTest(unittest.TestCase):
    def test_all_six_pairs_and_range(self):
        codes = signatures()
        # These particular inputs fit without truncation even at all ones.
        self.assertEqual(codes[-1],(164,168,159,163))
        for i,j in combinations(range(4),2):
            self.assertEqual(len({(c[i],c[j]) for c in codes}),256)
        for i in range(4):
            self.assertLess(len({c[i] for c in codes}),256)

    def test_complete_single_substitution_channel(self):
        codes = signatures()
        decode = erasure_decoder(codes)
        count = 0
        for mask,word in enumerate(codes):
            self.assertEqual(decode(word),mask)
            for i in range(4):
                for delta in range(1,256):
                    damaged = word[:i]+(word[i]^delta,)+word[i+1:]
                    self.assertEqual(decode(damaged),mask)
                    count += 1
        self.assertEqual(count,261120)
        # Sharpness: there are words at distance three. Two substitutions
        # can impersonate a different mask with one error.
        a,b = next((i,j) for i,j in combinations(range(256),2)
                   if sum(x!=y for x,y in zip(codes[i],codes[j]))==3)
        changed = [k for k in range(4) if codes[a][k]!=codes[b][k]]
        forged = list(codes[a])
        for k in changed[:2]:
            forged[k] = codes[b][k]
        self.assertEqual(decode(forged),b)

    def test_weight_restrictions(self):
        # Weight three allows <=49 totals for 56 masks. Weight four allows
        # <=65 for 70. Complementation preserves a subset-sum collision.
        for weight in (3,4):
            self.assertLess(16*weight+1,sum(m.bit_count()==weight for m in range(256)))
        # Weight two: equal E values immediately collide by pairing with
        # a common third index. Otherwise subtract their common parity and
        # divide by two. Even this larger space admits no 8-element set
        # with all 28 distinct-index pair sums different.
        for eight in combinations(range(17),8):
            self.assertLess(len({a+b for a,b in combinations(eight,2)}),28)
        # Weight one and seven are exceptions. Repeat a separating probe
        # three times and take a majority to correct one bad reply.
        for weight in (1,7):
            values = [expected(SINGLETON,m)>>24 for m in range(256)
                      if m.bit_count()==weight]
            self.assertEqual(len(set(values)),8)
            self.assertLess(max(values),256)

    @unittest.skipUnless(shutil.which('iverilog') and shutil.which('vvp'),
                         'Icarus required to test emitted serial RTL')
    def test_all_1024_serial_reads(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            (path/'probes.hex').write_text(''.join(f'{x:016x}\n' for x in PROBES))
            (path/'circuit.v').write_text(rtl('serial',0)+BENCH)
            for cmd in (['iverilog','-g2012','-s','bench','-o','sim','circuit.v'],
                        ['vvp','sim']):
                out = subprocess.run(cmd,cwd=path,capture_output=True,text=True,timeout=15)
                self.assertEqual(out.returncode,0,out.stdout+out.stderr)
            rows = [row.split() for row in out.stdout.splitlines() if row.startswith('READ ')]
            self.assertEqual(len(rows),1024)
            observed = [[] for _ in range(256)]
            for index,(_,mask,probe,value) in enumerate(rows):
                m,j = divmod(index,4)
                self.assertEqual((int(mask),int(probe)),(m,j))
                raw = int(value,16)
                self.assertEqual(raw,expected(PROBES[j],m))
                observed[m].append(raw>>24)
            self.assertEqual(list(map(tuple,observed)),signatures())
