"""Host benchmark maker. No truth table of a target is among the demonstrations."""
import hashlib,json,random,struct
from tools.record import require

IDENTITY=tuple(tuple(range(8)) for _ in range(4))


def encode(table):
    return tuple(sum(z<<(3*i) for i,z in enumerate(col)) for col in table)


def roll(f,word,n):
    x=word&7
    for i in range(n):x=f[(word>>(3+2*i))&3][x]
    return x


def ids(g):
    return [32*p+4*q+i for p in range(g+1) for q in range(g+1)
            if p!=q or p==0 for i in range(4)]


def candidate(past,new,k):
    a,b=new[(k>>1)&1],new[2+(k&1)]
    p,q=past[k>>5],past[(k>>2)&7]
    return tuple(tuple(q[s][b[s][a[s][p[s][x]]]] for x in range(8)) for s in range(4))


def primitive(rng,held):
    cols=[rng.sample(range(8),8) for _ in range(4)]
    if held:
        j=rng.randrange(4)
        a,b=rng.sample(range(8),2)
        cols[j][a]=cols[j][b]
    return tuple(map(tuple,cols))


def seedof(root,panel,index):
    return int.from_bytes(hashlib.sha256(f'{root}/{panel}/{index}'.encode()).digest()[:8],'little')


def create(root,panel,index,ntest):
    seed=seedof(root,panel,index)
    rng=random.Random(seed)
    held=panel not in ('dev','pilot')
    past=[IDENTITY]
    previous=set(past)
    jobs=[]
    for g in range(4):
        order=ids(g)
        choices=order[:]
        if panel=='flat':choices=[i for i in order if i<4]
        if panel=='chain' and g:
            choices=[k for k in order if g in (k>>5,(k>>2)&7) and
                     (g==1 or (k>>5 and (k>>2)&7))]
        target=rng.choice(choices)
        rng.shuffle(order)
        for attempt in range(1000):
            prim=[primitive(rng,held) for _ in range(4)]
            pool={k:candidate(past,prim,k) for k in order}
            all_maps=set(prim)|set(pool.values())
            if len(all_maps)==len(prim)+len(pool) and previous.isdisjoint(all_maps):break
        else:raise ValueError('unable to generate distinct functions')
        previous.update(all_maps)
        goal=pool[target]
        demos=[w+(roll(goal,w,6)<<15) for w in rng.sample(range(1<<15),12)]
        tests=rng.sample(range(1<<27),ntest)
        past.append(goal)
        jobs.append(dict(prim=prim,examples=demos,order=order,target=target,reference=goal,tests=tests,regenerated=attempt))
    return dict(phase=panel,index=index,seed=seed,jobs=jobs)


def ram(fw,task):
    image=bytearray(fw.ljust(32768,b'\0'))
    for g,job in enumerate(task['jobs']):
        pos=0x6800+1024*g
        for off,data in [(0,sum((encode(t) for t in job['prim']),())),(64,job['examples']),(112,[len(job['order'])]),
                         (128,job['order']),(384,encode(job['reference'])),(400,job['tests'])]:
            struct.pack_into('<'+str(len(data))+'I',image,pos+off,*data)
    return image


def reference(job,past):
    # All losing and winning examples, independent of packed maps or the guest code.
    trial=[]
    for k in job['order']:
        fn=candidate(past,job['prim'],k)
        for pos,ex in enumerate(job['examples']):
            x=roll(fn,ex,6)
            if x!=ex>>15:
                trial.append((k<<16)+(x<<8)+pos)
                break
        else:
            trial.append((k<<16)+12)
            break
    require(trial and trial[-1]&255==12,'no consistent choice')
    correct=fn==job['reference']
    out=[roll(fn,w,12) for w in job['tests']]
    return dict(trial=trial,fn=fn,k=k,correct=correct,output=out)
