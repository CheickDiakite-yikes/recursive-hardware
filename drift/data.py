"""Paired sensor streams. Ground truth is raw observed data before sensor corruption."""
import hashlib,random,struct,zipfile
from pathlib import Path
from .units import require,sha

COUNT=96
SCREEN=8
NTEST=96
DIGEST='0d7b054fea010270e9b3f06411c654c5e59547732ad626381980baffe0a23fb0'
def rng(*tags):
    return random.Random('|'.join(map(str,tags)))

def pack(rows):
    return b''.join(struct.pack('<II',x,y) for x,y in rows)

def corrupt(r,y,rate):
    return y ^ sum((r.randrange(100)<rate)<<i for i in range(32))

def synthetic(seed,regime,batch,part):
    stride=2*rng('layouts',seed).sample(range(8),4)[regime]+1
    r=rng('signals',seed,regime,batch,part)
    out=[]
    for _ in range(COUNT if part=='fit' else NTEST):
        # Clean signal has a random number of circular runs, independent of the filters.
        cuts=set(r.sample(range(32),r.choice([2,4,6])))
        bit=r.randrange(2)
        y=0
        for i in range(32):
            bit ^= int(i in cuts)
            y |= bit << ((i*stride)%32)
        out.append((corrupt(r,y,18),y))
    return out

def digits(path,part):
    require(sha(path)==DIGEST,'UCI archive drift')
    require(part in ('tra','tes'),'digit split')
    with zipfile.ZipFile(path) as z:
        rows=z.read('optdigits.'+part).decode().splitlines()
    require(len(rows)==dict(tra=3823,tes=1797)[part],'UCI split size')
    out=[]
    for row in rows:
        x=list(map(int,row.split(',')[:-1]))
        require(len(x)==64 and all(0<=z<=16 for z in x),'digit features')
        out.append(tuple(sum((v>=8)<<j for j,v in enumerate(x[i:i+32])) for i in (0,32)))
    return out

def digit_batch(images,part,batch,layout,rate):
    r=rng('uci-injections',part,batch,rate)
    subset=images[48*batch:48*(batch+1)]
    require(len(subset)==48,'digit batch')
    out=[]
    for image in subset:
        for word in image:
            x=corrupt(r,word,rate)
            def layout_word(w):
                return sum(((w>>i)&1)<<((i*layout)%32) for i in range(32))
            out.append((layout_word(x),layout_word(word)))
    return out

def filt(i,x):
    s=2*i+1
    a=((x>>s)|(x<<(32-s)))&0xffffffff
    b=((x<<s)|(x>>(32-s)))&0xffffffff
    return (a&b)|(x&a)|(x&b)

def oracle(rows):
    require(len(rows)==COUNT,'shape')
    errors=[[(filt(i,x)^y).bit_count() for x,y in rows] for i in range(8)]
    screen=[sum(e[:SCREEN]) for e in errors]
    full=list(map(sum,errors))
    race=sorted(range(8),key=screen.__getitem__)[:2]
    choice=min(race,key=lambda i:(full[i],i))
    trace=[(2,0)]+[(3,(i<<24)+screen[i]) for i in range(8)]
    trace+=[(3,(i<<24)+full[i]) for i in race]+[(7,(choice<<24)+full[choice])]
    return dict(choice=choice,loss=full[choice],scores=full,short=screen,race=race,trace=trace,
                raw=sum((x^y).bit_count() for x,y in rows))
