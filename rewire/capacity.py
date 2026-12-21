"""Two independent counts for a blocked generation and finite attempts to refute the nesting law."""
from itertools import product
from collections import Counter
from math import comb
from pathlib import Path
from tools.record import require
from .study import read,params,BASE
from .model import rand
import sys,json


def rectangles(a,probes):
    # A gate at j adds a complete rectangle of source-destination pairs.
    return [sum(a[j]<<(32*i) for i in probes if a[i]>>j&1) for j in range(32)]


def census(a,probes):
    parts=rectangles(a,probes)
    # Polynomial coefficient counts for each OR result and weight.
    hist=Counter({(0,0):1})
    for v in parts:
        add=Counter()
        for (state,k),n in hist.items():
            if k<23:add[state|v,k+1]+=n
        hist.update(add)
        require(len(hist)<500000,'enumeration reserve')
    out=Counter()
    for (s,k),n in hist.items():
        if k>=16:out[s]+=n
    require(sum(out.values())==sum(comb(32,i) for i in range(16,24)),'masks')
    # Second implementation, no rectangle arithmetic. Enumerate live subsets
    # and multiply by the number of ways to choose invisible vertices.
    live=[j for j in range(32) if a[j] and any(a[i]>>j&1 for i in probes)]
    require(len(live)<=16,'subset cap')
    check=Counter()
    for mask in product([False,True],repeat=len(live)):
        k=sum(mask)
        weight=sum(comb(32-len(live),j) for j in range(33-len(live)) if 16<=j+k<=23)
        word=0
        for i in probes:
            for bit in range(32):
                if any(opened and a[i]>>j&1 and a[j]>>bit&1 for j,opened in zip(live,mask)):
                    word+=1<<(i*32+bit)
        check[word]+=weight
    require(out==check,'cross-count')
    return dict(live=live,total=sum(out.values()),distinct=len(out),classes=sorted(out.values()))


def product_mask(a,m):
    n=len(a)
    out=[]
    for row in a:
        v=0
        for j in range(n):
            if row & m & (1<<j):v|=a[j]
        out.append(v)
    return tuple(out)


def small(n):
    # All directed graphs, including self loops, all gates and all parent choices.
    maps={a:[product_mask(a,m) for m in range(1<<n)] for a in product(range(1<<n),repeat=n)}
    changes=0;total=0;equal=0;collapse=0;counter=None;projection=None
    for a,images in maps.items():
        for m,b in enumerate(images):
            after=maps[b]
            seen={};local={}
            for k,(x,y) in enumerate(zip(images,after)):
                total+=1
                require(seen.setdefault(x,y)==y,'separated choices')
                if projection is None and local.setdefault(x[0],(y[0],k))[0]!=y[0]:
                    projection=dict(a=a,chosen=m,b=b,left=local[x[0]][1],right=k)
            if len(set(after))==len(seen):equal+=1
            else:collapse+=1
            if b!=a:changes+=1
            # Stronger assertion: all later graphs themselves were available earlier.
            if counter is None and set(after)-set(images):
                counter=dict(a=a,chosen=m,b=b,later=min(set(after)-set(images)))
    return dict(n=n,graphs=len(maps),factorizations=total,strict=collapse,equal=equal,changed=changes,
                not_subset=counter,projection_violation=projection)


def compute(root):
    plan,seed=params()
    report={}
    for p in sorted(root.glob('stop*.json')):
        info=read(p);g=info['g'];i=info['index'];a=info['rows']
        require(a==read(root/f'l{i}g{g-1}w/complete.json')['next'],'blocked graph provenance')
        rng=rand(seed,i,g+1)
        for _ in range(256):rng.getrandbits(32)
        sample=rng.sample(range(32),12)
        report[str(i)]=dict(probes=sample,full=census(a,range(32)),seen=census(a,sample))
    return dict(blocks=report,exhaustive=[small(k) for k in range(1,4)])


if __name__=='__main__':
    data=compute(Path(sys.argv[1]))
    path=BASE/'capacity.json'
    packed=json.dumps(data,sort_keys=True,indent=2)+'\n'
    if '--write' in sys.argv:path.write_text(packed)
    else:require(path.read_text()==packed,'capacity result')
    print(data)
