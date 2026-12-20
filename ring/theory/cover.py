"""Exact minimum sets of input states that separate every observable pair."""
import itertools,sys,json
from pathlib import Path
from collections import Counter
from ring.rules.oracle import truth,orbit
from ring.measure import require,save

def partition(tables):
    groups={}
    for i,table in enumerate(tables):groups.setdefault(table,[]).append(i)
    return list(groups.values())

def difference_masks(tables,starts):
    # Construct one bit per rule pair. Ignore indistinguishable pairs.
    reps=[g[0] for g in partition(tables)]
    pairs=list(itertools.combinations(reps,2))
    masks=[]
    for x in starts:
        flags=bytearray((len(pairs)+7)//8)
        for p,(i,j) in enumerate(pairs):
            if tables[i][x]!=tables[j][x]:flags[p//8]|=1<<(p%8)
        masks.append(int.from_bytes(flags,'little'))
    return masks,(1<<len(pairs))-1

def cover(tables,starts):
    masks,allpairs=difference_masks(tables,starts)
    # Keep only differences still required. Count every optimum up to rotations.
    def visit(left,k,a):
        if k==0:
            if not left:yield ()
            return
        for i in range(a,len(starts)+1-k):
            miss=left&~masks[i]
            if k==1 and miss:continue
            for chosen in visit(miss,k-1,i+1):yield (starts[i],*chosen)
    for k in range(7):
        found=list(visit(allpairs,k,0))
        if found:
            return dict(k=k,first=found[0],count=len(found))
    raise ValueError('minimum exceeds current search limit')

def census():
    starts=[i for i in range(256) if min(orbit(i))==i]
    require(len(starts)==36,'rotation reduction')
    all_tables={d:[truth([r],d) for r in range(256)] for d in range(1,17)}
    single={}
    for d,tables in all_tables.items():
        classes=partition(tables)
        dist=Counter((int.from_bytes(a,'little')^int.from_bytes(b,'little')).bit_count()
                     for a,b in itertools.combinations(tables,2))
        single[str(d)]=dict(unique=len(classes),collisions=[g for g in classes if len(g)>1],
          minimum=cover(tables,starts),identical_pairs=dist[0],minimum_positive_distance=min(v for v in dist if v>0))
    pair={}
    for i,j in itertools.combinations(range(2,14),2):
        pair[f'{i}+{j}']=len(set(zip(all_tables[i],all_tables[j])))
    return dict(single=single,pairs=pair,starts=starts)

if __name__=='__main__':
    data=census()
    save(Path(sys.argv[1]),data)
    for k,h in data['single'].items():print(k,h['unique'],h['minimum'],h['minimum_positive_distance'])
