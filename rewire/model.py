"""Independent unpacked relation oracle. The guest only sees a list of gates and 12 demonstrations."""
from hashlib import sha256
import random,struct
from tools.record import require

def digest(b):return sha256(b).hexdigest()

def bits(word):return [i for i in range(32) if word & (1<<i)]
def pack(states):return sum(1<<i for i in set(states))
def expand(rows,x):return pack(y for i in bits(x) for y in bits(rows[i]))
def relay(rows,x,gate):return expand(rows,expand(rows,x)&gate)
def child(rows,m):return [expand(rows,r&m) for r in rows]

def rand(seed,i,g):
    return random.Random(int(digest(f'{seed}/{i}/{g}'.encode())[:16],16))


def initial(seed,i):
    rng=rand(seed,i,0)
    a=rng.sample(range(32),32)
    while True:
        b=rng.sample(range(32),32)
        if all(x!=y for x,y in zip(a,b)):return [pack([x,y]) for x,y in zip(a,b)]


def job(seed,i,g,rows,fixed):
    rng=rand(seed,i,g)
    work=[[rng.getrandbits(32),rng.getrandbits(32)] for _ in range(128)]
    # Restrict the generator before choosing a target. No ambiguity on the 12 demos.
    probes=[1<<j for j in rng.sample(range(32),12)]
    gates=[];seen=set()
    for attempt in range(2000):
        m=pack(rng.sample(range(32),rng.randint(16,23)))
        signature=tuple(relay(rows,x,m) for x in probes)
        if signature not in seen:
            seen.add(signature)
            gates.append(m)
        if len(gates)==24:break
    require(len(gates)==24,'not enough distinct candidates')
    selected=rng.randrange(24)
    demos=[[x,relay(rows,x,gates[selected])] for x in probes]
    # No selected index or target table is written to input memory.
    return dict(index=i,generation=g,rows=rows,fixed=fixed,work=work,order=gates,demos=demos,rejected_draws=attempt+1-24)


def image(task,fw):
    values=[int(task['fixed'])]+task['rows']+sum(task['work'],[])+task['order']+sum(task['demos'],[])
    older=task.get('older',[])
    values+=[len(older)]+older+[0]*(2-len(older))
    require(len(fw)<0x6800,'firmware size')
    raw=bytearray(fw.ljust(32768,b'\0'))
    struct.pack_into(f'<{len(values)}I',raw,0x6800,*values)
    return raw


def reference(task):
    rows=task['rows']
    result=[]
    for m in task['order']:
        score=next((j for j,(x,y) in enumerate(task['demos']) if relay(rows,x,m)!=y),12)
        result.extend([(4,m),(5,score)])
        if score==12:
            return result+[(6,r) for r in child(rows,m)],m
    raise ValueError('impossible task')
