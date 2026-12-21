"""Temporal prediction, paid trades and exact fixed controls. No hardware estimates."""
from itertools import product
from pathlib import Path
from random import Random
import json, math, statistics, sys
from tools.record import require, save

TRADES=json.loads(Path('turning/boxes.json').read_text())['path']
WORDS=[a+b for a in ['AB','CD','EF','GH'] for b in ['IJ','KL','MN','OP']]
WORDS+=[''.join(chr(97+4*i+j) for j in range(4)) for i in range(8)]
JOBS=((7,3),(6,5))
T=384
H=96
TRAIN=range(31000,31032)
DEV=range(41000,41006)
TEST=range(51000,51032)


def path():
    current=WORDS[:16]
    yield current[:]
    index=16
    for trade in TRADES:
        dest=trade['take']
        if dest=='.':
            dest=WORDS[index]
            index+=1
        current[current.index(trade['give'])]=dest
        yield current[:]


BOX=list(path())


def parse(word,dictionary):
    parts=[()]*(len(word)+1)
    for end in range(1,len(word)+1):
        parts[end]=min((parts[j]+(word[j:end],) for j in range(end)
                        if j==end-1 or word[j:end] in dictionary),key=len)
    return parts[-1]


def price(box,h,l):
    return sum(len(parse(w,box))*(h if i<16 else l) for i,w in enumerate(WORDS))


COST=[[price(box,*job) for box in BOX] for job in JOBS]


def oracle(h,l):
    """Every partial stamp other than a row or column occurs in just one word."""
    pairs=BOX[-1]
    pairs=[s for s in pairs if len(s)==2]
    require(len(pairs)==8,'pair count')
    best=10**12
    for mask in range(256):
        first=[s for i,s in enumerate(pairs) if mask>>i&1]
        costs=[]
        for j,w in enumerate(WORDS):
            wt=h if j<16 else l
            n=len(parse(w,first))
            costs.append(wt*(n-1))
        # One press per copy plus residuals not covered by full words.
        best=min(best,16*h+8*l+sum(sorted(costs)[:8+len(first)]))
    return best


def series(seed,panel='test'):
    rng=Random(seed+(200000 if panel=='short' else 0))
    phase=rng.randrange(2)
    out=[]
    while len(out)<T:
        short=panel=='short' or rng.random()<.5
        out+=[phase]*rng.randint(*((1,5) if short else (48,112)))
        phase^=1
    out=out[:T]
    if panel=='shuffle':Random(seed+100000).shuffle(out)
    return out


def contexts(trace):
    age=0
    last=None
    for a in trace:
        age=min(7,age+1) if a==last else 0
        yield a*8+age
        last=a


def counts(streams,history=True):
    den=[0]*16
    flip=[0]*16
    for trace in streams:
        for i,c in enumerate(contexts(trace[:-1])):
            for j in [c] if history else range(c//8*8,c//8*8+8):
                den[j]+=1
                flip[j]+=trace[i]!=trace[i+1]
    return den,flip


def fit(streams,history=True):
    den,flip=counts(streams,history)
    # Laplace smoothing. Probability denominator 256, values in 1/256 presses.
    prob=[(256*(n+1)+(d+2)//2)//(d+2) for n,d in zip(flip,den)]
    v=[[0]*17 for _ in prob]
    for _ in range(H):
        new=[]
        policy=[]
        for c,p in enumerate(prob):
            a=c//8
            same=min(c+1,a*8+7)
            different=(1-a)*8
            cost=[COST[a][j]*256+((256-p)*v[same][j]+p*v[different][j]+128)//256 for j in range(17)]
            choice=[min((cost[j]+256*(j!=i),j!=i,j) for j in range(max(0,i-1),min(17,i+2))) for i in range(17)]
            new.append([t[0] for t in choice])
            policy.append([t[2] for t in choice])
        v=new
    return dict(den=den,flip=flip,prob=prob,policy=policy)


def delay(n):
    return [[i if c%8<n else max(0,min(16,i+(1 if c>=8 else -1))) for i in range(17)] for c in range(16)]


def simulate(policy,trace,block=False):
    pos=last_end=0
    total=up=changes=cross=0
    state=[]
    for c in contexts(trace):
        j=policy[c][pos]
        require(abs(j-pos)<=1,'illegal jump')
        f=COST[c//8]
        if block and f[j]>f[pos]:j=pos
        total+=f[j]+int(pos!=j)
        up+=int(f[j]>f[pos])
        changes+=pos!=j
        if j in (0,16) and j!=last_end:
            last_end=j
            cross+=1
        state.append(j)
        pos=j
    return dict(total=total,losses=up,moves=changes,crossings=cross,state=state)


def hindsight(trace):
    v=[0]*17
    for a in reversed(trace):
        v=[min(COST[a][j]+(i!=j)+v[j] for j in range(max(0,i-1),min(i+2,17))) for i in range(17)]
    return v[0]


def train():
    stream=[series(i) for i in TRAIN]
    learned=fit(stream)
    memoryless=fit(stream,False)
    costs=[sum(simulate(delay(n),s)['total'] for s in stream) for n in range(8)]
    return dict(learned=learned,memoryless=memoryless,wait=costs.index(min(costs)),tuning=costs,cost=COST)


def policies(tr):
    return dict(learned=tr['learned']['policy'],no_loss=tr['learned']['policy'],
                greedy=[[min(range(max(0,i-1),min(17,i+2)),key=lambda j:(COST[c//8][j]+(j!=i),i!=j,j))
                         for i in range(17)] for c in range(16)],follow=delay(0),delay=delay(tr['wait']),
                memoryless=tr['memoryless']['policy'])


def evaluate(trace,tr):
    n=sum(trace)
    h=(T-n)*7+n*6
    l=(T-n)*3+n*5
    fixed=[price(BOX[j],h,l) for j in (0,16)]
    require(min(fixed)==oracle(h,l),'endpoint argument failed')
    report={k:{a:b for a,b in simulate(p,trace,k=='no_loss').items() if a!='state'} for k,p in policies(tr).items()}
    report.update(fixed=min(fixed),ends=fixed,path=hindsight(trace),jump=sum(min(COST[a]) for a in trace),b=n)
    require(report['jump']<=report['path']<=min(v['total'] for v in report.values() if isinstance(v,dict)),'clairvoyance')
    return report


def interval(x):
    rng=Random(90210)
    n=len(x)
    b=sorted(sum(rng.choices(x,k=n))/n for _ in range(10000))
    return dict(mean=sum(x)/n,lo=b[249],hi=b[9749],wins=sum(v>0 for v in x),ties=x.count(0),
                worst=min(x),best=max(x))


def report(rows):
    def compare(a,b):return interval([(u-v)/u for u,v in zip(a,b,strict=True)])
    learned=[r['learned']['total'] for r in rows]
    keys=[k for k,v in rows[0].items() if isinstance(v,dict)]
    d={k:compare([r[k]['total'] for r in rows],learned) for k in keys if k!='learned'}
    d.update({k:compare([r[k] for r in rows],learned) for k in ('fixed','path','jump')})
    return d


if __name__=='__main__':
    t=train()
    print(COST,t['learned']['prob'],t['wait'])
    for k in ['learned','memoryless']:
        print(k,[''.join('=><'[row[i]-i] for i in range(17)) for row in t[k]['policy']])
    for i in DEV:
        x=evaluate(series(i),t)
        print(i,[x[k]['total'] for k in policies(t)],x['fixed'],x['path'],x['learned']['crossings'])
