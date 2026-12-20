"""Independent scalar truth tables and trial generation for the eight-cell inverse problem."""
import hashlib
import random
import struct
from functools import lru_cache
from .logic import check,checked_id

def rot8(x,n):
    return ((x<<n)|(x>>(8-n)))&255

def neighbors(x,i):
    return (x>>((i-1)%8)&1)*4+(x>>i&1)*2+(x>>((i+1)%8)&1)

# The specification derives each position from scalar state bits, not packed masks.
def cellword(rule,x):
    return sum(((rule>>neighbors(x,j))&1)<<j for j in range(8))

@lru_cache(None)
def byte_table(rule):
    return bytes(cellword(checked_id(rule),x) for x in range(256))

def truth(seq,depth):
    check(len(seq)>0 and type(depth) is int and 1<=depth<=16,'schedule')
    table=bytes(range(256))
    last=bytes(256)
    for rule in tuple(seq)*depth:
        lut=byte_table(rule)
        last,table=table,bytes(lut[t]^p for t,p in zip(table,last))
    return table

def orbit(x):
    return sorted({rot8(x,i) for i in range(8)})
def make_groups():
    groups=[]
    for w in (8,4,2,1):
        members=[x for x in range(256) if len(orbit(x))==w and min(orbit(x))==x]
        for j in range(0,len(members),4):
            groups.append((w,tuple(members[j:j+4])))
    check(len({v for _,xs in groups for x in xs for v in orbit(x)})==256,'orbit coverage')
    return tuple(groups)
GROUPS=make_groups()

def validate(t):
    check(type(t) is bytes and len(t)==256,'expected a truth table without metadata')
    check(all(t[rot8(x,1)]==rot8(t[x],1) for x in range(256)),'rotation consistency')
    return t

def payload(t,depth):
    validate(t)
    check(type(depth) is int and 1<=depth<=16,'depth')
    # Round count and 11 words of target outputs. No other guest inputs.
    words=[depth]+[int.from_bytes(bytes(t[x] for x in xs),'little') for _,xs in GROUPS]
    return struct.pack('<12I',*words)

def digest(t):
    return hashlib.sha256(validate(t)).hexdigest()

def target(seq,depth,seed,flips=8):
    """Global-consistency-preserving corruption. One draw per independent orbit bit."""
    t=bytearray(truth(seq,depth))
    rng=random.Random(seed)
    for width,xs in GROUPS:
        for x in xs:
            mask=sum((rng.randrange(100)<flips)<<i for i in range(width))
            mask*=255//((1<<width)-1)
            v=t[x]^mask
            for j in range(8): t[rot8(x,j)]=rot8(v,j)
    return validate(bytes(t))

def eligible(rule):
    # Require all neighbors to matter, exclude affine maps from the teacher distribution.
    changes=[{(rule>>i ^ rule>>(i^j))&1 for i in range(8)} for j in (1,2,4)]
    return all(1 in c for c in changes) and any(0 in c for c in changes)
TEACHERS=tuple(r for r in range(256) if eligible(r))

def teacher(seed,count=8):
    return random.Random(seed).sample(TEACHERS,count)

def independent_scores(t,known,depth):
    # All 256 starts for every legal circuit, without orbit folding or pruning.
    validate(t)
    truth_int=int.from_bytes(t,'little')
    return [(truth_int^int.from_bytes(truth([*known,i],depth),'little')).bit_count() for i in range(256)]

def evaluate(t,known,depth,prune=True,order=None):
    """Reproduce lower-bound certificates in scalar arithmetic and verify every optimum."""
    validate(t)
    order=list(range(256)) if order is None else list(order)
    check(sorted(order)==list(range(256)),'candidate permutation')
    exact=[]; bounds=[]; best=2049; champion=None
    for i in order:
        prediction=truth([*known,i],depth)
        error=(int.from_bytes(t,'little')^int.from_bytes(prediction,'little')).bit_count()
        exact.append((error,i))
        score=0
        for j,(weight,xs) in enumerate(GROUPS,1):
            score+=weight*sum((t[x]^prediction[x]).bit_count() for x in xs)
            if prune and (score,i)>=(best,champion if champion is not None else 256):break
        check(score<=error and (j!=len(GROUPS) or score==error),'invalid orbit reduction')
        improved=(score,i)<(best,champion if champion is not None else 256)
        if improved:
            check(score==error,'unsafe early exit')
            best,champion=score,i
        bounds.append((i,score,j,int(improved)))
    exact.sort()
    check((best,champion)==exact[0],'argmin')
    return dict(scores=[v for v,i in sorted(exact,key=lambda z:z[1])],bounds=bounds,
                id=champion,loss=best,runner_up=exact[1][0],groups=sum(b[2] for b in bounds))
