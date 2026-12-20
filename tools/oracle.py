from itertools import combinations,product
import random
from record import require

def pack(fn):
    return sum(int(fn(*[(row>>i)&1 for i in range(5)]))<<row for row in range(32))
SMOKE=pack(lambda a,b,c,d,e: a^b if d else b&c)
FAULT=pack(lambda a,b,c,d,e: a|b if d else b&c)

# Independent row-by-row evaluation. Enumerate the Cartesian product, no mask minimization.
def leaves(*x):
    row=list(x)
    for a,b in combinations(x,2): row.extend((min(a,b),max(a,b),int(a!=b)))
    return row
BANK=[pack(lambda *x:leaves(*x)[i]) for i in range(35)]
def truth(s,h,l):
    require(0<=s<5 and 0<=h<35 and 0<=l<35,'invalid circuit')
    return (BANK[s]&BANK[h])|(~BANK[s]&BANK[l])
def optimum(t):
    return min(((t^truth(s,h,l)).bit_count(),s,h,l)
               for s,h,l in product(range(5),range(35),range(35)))
def check(t,w):
    result=tuple(w>>shift&255 for shift in (24,16,8,0))
    require(result==optimum(t),'nonoptimal or incorrect score')
    return result

def tasks(seed,n=4):
    rng=random.Random(seed)
    seen=set()
    while len(seen)<n:
        s=rng.randrange(5)
        h,l=rng.sample(range(5,35),2)
        val=truth(s,h,l)
        if val!=SMOKE and val not in BANK: seen.add(val)
    return sorted(seen)
def validate(ts):
    require(type(ts)==list and 0<len(ts)<=60 and all(type(x)==int and 0<=x<2**32 for x in ts),'labels or invalid task')
    require(len(set(ts))==len(ts),'duplicates')
def verify(trace,ts,known):
    validate(ts)
    require([a for a,b in trace]==[1,2]+[3]*len(ts)+[4,5,6,6,6,7],'incomplete or reordered')
    answers=[check(t,b) for t,(a,b) in zip(ts,trace[2:])]
    x,y=35*len(ts),175*len(ts)
    require(trace[-6:-4]==[(4,x),(5,y)],'counts')
    gains={1:15*(x*int(not known&2)+y*int(not known&4)),2:x*(1 if known&1 else 16),4:y*(1 if known&1 else 16)}
    for op in gains:
        if known&op: gains[op]=0
    require(trace[-4:-1]==[(6,(op<<24)+v) for op,v in gains.items()],'proposal scores')
    win=max(gains,key=gains.get) if max(gains.values()) else 0
    require(trace[-1]==(7,win),'selection')
    return answers
