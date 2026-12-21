"""Independent all-vector proof for the exact compressor text used in the comparison."""
import re
from tools.check_pilot import BDD
from .units import require

def audit(src):
    # Parse only a sequence of two-bit sums, followed by a six-bit concatenation.
    head=src.index('wire [1:0] u0=')
    tail=src.index('assign done=',head)
    body=src[head:tail].strip().splitlines()
    g=BDD()
    wires={f'v[{i}]':g.bit(i) for i in range(32)}
    xor=lambda a,b:g.apply('^',a,b)
    both=lambda a,b:g.apply('&',a,b)
    for num,line in enumerate(body[:-1]):
        prefix=f'wire [1:0] u{num}='
        require(line.startswith(prefix) and line.endswith(';'),'unparsed adder')
        terms=line[len(prefix):-1].split(' + ')
        require(len(terms) in (2,3),'adder range')
        parts=[]
        for expr in terms:
            m=re.fullmatch(r"\{1'b0,([uv][0-9]*\[[0-9]+\])\}",expr)
            require(m and m[1] in wires,'unknown term')
            parts.append(wires[m[1]])
        a,b,c=(parts+[0])[:3]
        wires[f'u{num}[0]']=xor(xor(a,b),c)
        wires[f'u{num}[1]']=xor(both(a,b),both(c,xor(a,b)))
    m=re.fullmatch(r'wire \[5:0\] cost=\{([^}]+)\};',body[-1])
    require(m and len(m[1].split(','))==6,'sum bits')
    got=[wires[k] for k in reversed(m[1].split(','))]
    # Reference accumulates a word one bit at a time with ripple carry.
    target=[0]*6
    for j in range(32):
        c=g.bit(j)
        for b in range(6):target[b],c=xor(target[b],c),both(target[b],c)
        require(c==0,'reference overflow')
    require(target==got,'population count disagreement')
    ans=dict(rows=1<<32,roots=target,nodes=len(g.nodes))
    g.apply.cache_clear()
    return ans
