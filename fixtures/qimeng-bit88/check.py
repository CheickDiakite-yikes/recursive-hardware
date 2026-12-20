"""Offline checker for QiMeng-v1 cluster 1, output 88. Python 3.10+."""
from pathlib import Path
import re
from verify_qimeng import inputs_and_expected, simulate, URL

root = Path(__file__).resolve().parent
src = (root/'regenerated.v').read_text()
print('Reference link', URL+'module_output_bit_88.v')
# The independent load test includes a deliberately incorrect wire as a control.
data, want, n = inputs_and_expected()
mask = (1<<n)-1
diff = (simulate(src,data,mask)^want[88]).bit_count()
control = (simulate(src.replace('i[1784]', 'i[1785]'),data,mask)^want[88]).bit_count()
print(f'Independent load cases {n:,} | differences {diff:,} | faulty wire differences {control:,}')
if diff or not control:
    raise SystemExit('Check failed.')

def support(source):
    return set(map(int,re.findall(r'\bi\[(\d+)\]', ''.join(source.split()))))

def planes(bits):
    n=2**len(bits)
    mask=(1<<n)-1
    result={}
    for i,bit in enumerate(sorted(bits)):
        block=1<<i
        # Repeated 0-block/1-block, with one variable changing per binary digit.
        result[f'i[{bit}]']=mask//((1<<block)+1)<<block
    return result,mask

def load_check():
    # All legal scalar load opcodes in this test. The value is supplied at
    # the load-data interface. At bit 7, signed and unsigned loads coincide.
    fixed=set(range(1721,1728))|{1713,1714,1715}
    free=(support(src)|{88,1784}|set(range(1716,1721)))-fixed
    if len(free)>22: raise ValueError('Unexpected number of relevant bits')
    x,m=planes(free)
    wr=m
    for k in range(5):
        bit=x[f'i[{1720-k}]']
        wr &= bit if (2>>k)&1 else m^bit
    target=(wr&x['i[1784]'])|((m^wr)&x['i[88]'])
    errors=0
    for f3 in (0,1,2,4,5):
        inst=(f3<<12)|3
        for b in fixed:
            x[f'i[{b}]']=m if (inst>>(1727-b))&1 else 0
        errors+=(simulate(src,x,m)^target).bit_count()
    print(f'Exhaustive projected loads {5*m.bit_length():,} | differences {errors:,}')
    if errors: raise SystemExit('Load equivalence failed.')

load_check()
# Supply the upstream file next to this script for an optional unrestricted
# bit-equivalence check. Both Verilog files must use QiMeng's assignment grammar.
ref=root/'published.v'
if ref.exists():
    original=ref.read_text()
    bits=support(src)|support(original)
    if len(bits)>23: raise ValueError('Too many bits to enumerate here.')
    x,m=planes(bits)
    errors=(simulate(src,x,m)^simulate(original,x,m)).bit_count()
    print(f'Published vs regenerated | {len(bits)} referenced inputs | {m.bit_length():,} combinations | {errors:,} differences')
    if errors: raise SystemExit('Published circuit differs.')
else:
    print('Optional comparison skipped. Supply the reference as published.v for that test.')
