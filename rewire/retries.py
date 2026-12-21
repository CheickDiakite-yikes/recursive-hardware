"""Condition on the 33 rescued draws. Compare against uniform probe retries exactly."""
import math,sys,json
from collections import Counter
from itertools import combinations
from .questions import params,make
from .capacity import rectangles
from .model import rand
from .costs import table
from .audit import csvfile
from .study import BASE
from tools.record import require


def draw(seed,i,a):
    rng=rand(seed,i,4)
    for _ in range(256):rng.getrandbits(32)
    prev=rng.sample(range(32),12)
    parts=rectangles(a,range(32))
    maps=set()
    for _ in range(2000):
        w=0
        for j in rng.sample(range(32),rng.randint(16,23)):w|=parts[j]
        maps.add(w)
    return sorted(maps),prev


def canon(xs):
    ids={}
    return tuple(ids.setdefault(v,len(ids)) for v in xs)


def tallies(graphs,rows=32,size=12,target=24):
    # The only thing that matters about a probe is its partition of the sampled graphs.
    # Keep multiplicities even for repeated partitions and inputs with constant output.
    columns=[canon((x>>(32*j))&0xffffffff for x in graphs) for j in range(rows)]
    columns.sort(key=lambda t:-max(t))
    states=Counter({((0,)*len(graphs),0):1})
    wins=0
    for j,c in enumerate(columns):
        todo=rows-j-1
        nxt=Counter()
        for (old,w),qty in states.items():
            if w+todo>=size:nxt[old,w]+=qty
            if w==size:continue
            new=canon(zip(old,c))
            if max(new)+1>=target:
                wins+=qty*math.comb(todo,size-w-1)
            elif w+1+todo>=size:nxt[new,w+1]+=qty
        states=nxt
        require(len(states)<200000,'state cap')
    require(wins+sum(states.values())==math.comb(rows,size),'subset mass')
    return wins


def hitting_sets(graphs):
    # With exactly 24 maps, each pair must differ on at least one selected row.
    require(len(graphs)==24,'all required')
    clauses={sum(1<<k for k in range(32) if (a^b)>>(32*k)&0xffffffff)
             for a,b in combinations(graphs,2)}
    minimal=sorted(x for x in clauses if not any(y!=x and y&x==y for y in clauses))
    require(len(minimal)<=20,'independent check size')
    ways=0
    for k in range(len(minimal)+1):
        for z in combinations(minimal,k):
            excluded=0
            for x in z:excluded|=x
            ways+=(-1)**k*math.comb(32-excluded.bit_count(),12)
    return ways,[[j for j in range(32) if x>>j&1] for x in minimal]


def run():
    _,seed=params()
    total=math.comb(32,12)
    rows=[]
    for r in table('probe'):
        if r['accepted']!='1':continue
        i=int(r['i'])
        _,a=make(seed,i)
        graphs,prev=draw(seed,i,a)
        require(len(graphs)==int(r['potential']),'draw')
        chosen=list(map(int,r['chosen'].split()))
        def count(indices):
            mask=sum(0xffffffff<<(32*j) for j in indices)
            return len(set(x&mask for x in graphs))
        require(count(prev)==int(r['observed']) and count(chosen)>=24,'probes')
        # Recompute exact greedy budget. One scored partition per candidate input.
        for k,j in enumerate(chosen):
            require(max((count(chosen[:k]+[u]),-u) for u in range(32) if u not in chosen[:k])[1]==-j,'greedy')
        budget=sum(32-k for k in range(len(chosen)))
        wins=tallies(graphs)
        if len(graphs)==24:
            independent,groups=hitting_sets(graphs)
            require(wins==independent,'inclusion and exclusion')
        if i==107:
            require(len(graphs)==24 and len(set(sum(groups,[])))==len(sum(groups,[])),'disjoint')
            hardest_groups=groups
        p=wins/total
        require(0<p<1,'both outcomes')
        rows.append(dict(i=i,graphs=len(graphs),greedy=len(chosen),budget=budget,winning=wins,all_subsets=total,
                         random_one=p,random_four=1-(1-p)**4,random_83=1-(1-p)**83,random_equal=1-(1-p)**budget,
                         expected_work=(1-(1-p)**budget)/p))
    req=min(rows,key=lambda x:x['random_one'])
    require(len(rows)==33,'subset')
    return rows,dict(cases=len(rows),total=total,hardest=req['i'],minimum=req['random_one'],
                     case107=hardest_groups,all_equal=math.prod(r['random_equal'] for r in rows),
                     **{k:sum(r[k] for r in rows) for k in ['random_one','random_four','random_83','random_equal','budget','expected_work']})


if __name__=='__main__':
    records,report=run()
    print(report)
    for name,txt in [('retries.csv',csvfile(records)),('retries.json',json.dumps(report,sort_keys=True,indent=2)+'\n')]:
        if '--write' in sys.argv:(BASE/name).write_text(txt)
        else:require(txt==(BASE/name).read_text(),'exact retry comparison')
