"""Check every box in the paper, without deleting dominated stamps or using graph formulas."""
from collections import Counter
from itertools import combinations
from math import comb
from pathlib import Path
import json,sys
from tools.record import require,save

OUT=Path('turning/boxes.json')


def cost(word,chosen):
    # Independent shortest path over letter positions. One edge per legal press.
    dist=[0]
    for end in range(1,len(word)+1):
        dist.append(min(dist[start]+1 for start in range(end)
                        if start==end-1 or word[start:end] in chosen))
    return dist[-1]


def merge(table,state,presses,winners,count):
    # Counts are arbitrary-precision integers, including all nonwinning boxes.
    if state not in table:
        table[state]=(presses,winners,count)
        return
    best,n,total=table[state]
    ties=(n if best<=presses else 0)+(winners if presses<=best else 0)
    table[state]=(min(best,presses),ties,total+count)


def subsets(items,budget):
    for r in range(min(budget,len(items))+1):
        yield from map(frozenset,combinations(items,r))


def boxes(rows,k):
    original=set(sorted(rows,key=rows.get,reverse=True)[:k])
    stamps={w:{w[i:j] for i in range(len(w)) for j in range(i+2,len(w)+1)} for w in rows}
    repeats=Counter(t for types in stamps.values() for t in types)
    shared={t for t,m in repeats.items() if m>1}
    result={}
    by_common={}
    for common in subsets(shared,k):
        table={(len(common),0):(0,1,1)}
        for w,copies in rows.items():
            single={}
            for extras in subsets(stamps[w]-shared,k-len(common)):
                state=(len(extras),int(w in extras and w in original))
                merge(single,state,copies*cost(w,common|extras),1,1)
            nxt={}
            for (i,j),(p,b,n) in table.items():
                for (l,m),(q,c,t) in single.items():
                    if i+l<=k:merge(nxt,(i+l,j+m),p+q,b*c,n*t)
            table=nxt
        for (size,kept),v in table.items():
            if size==k:
                merge(result,k-kept,*v)
                merge(by_common,len(common),*v)
    for d,(presses,ways,count) in result.items():
        require(count==comb(k,d)*comb(len(repeats)-k,d),'missed dictionary')
    total=sum(t for p,b,t in result.values())
    require(total==comb(len(repeats),k),'partition')
    return dict(choices=len(repeats),boxes=total,original=cost_sum(rows,original),
                by_shared=[by_common[j][0] for j in sorted(by_common)],
                by_swaps=[dict(presses=p,winners=b,boxes=t) for d,(p,b,t) in sorted(result.items())])


def cost_sum(rows,chosen):
    return sum(n*cost(w,chosen) for w,n in rows.items())


def examples():
    cat={'CAT':4,'CAR':3,'CAN':2}
    nine={w:(9 if w.startswith('C') else 5) for w in 'CAT CAR CAN DOG DOT DOE PEN PET PEA'.split()}
    square={a+b:(5 if a+b=='ABIJ' else 6) for a in ['AB','CD','EF','GH'] for b in ['IJ','KL','MN','OP']}
    # Each spare receives fresh symbols. Their spelling cannot add a shared token.
    square.update({tuple(range(4*i,4*i+4)):4 for i in range(8)})
    for n in [4,5]:
        cat['CAT']=n
        require(cost_sum(cat,{'CAT'})==n+15 and cost_sum(cat,{'CA'})==2*(n+5),'cat')
    cat['CAT']=4
    gains=[]
    for b in range(4):
        gains.append(max(3*sum(nine.values())-cost_sum(nine,set(pairs+whole))
                         for pairs in combinations(('CA','DO','PE'),b)
                         for whole in combinations(nine,3-b)))
    require(gains==[54,51,52,57],'prefix scores')
    out=dict(cat=boxes(cat,1),nine=boxes(nine,3),square=boxes(square,16),prefix_scores=gains)
    for name,budget,base,best in [('cat',1,19,18),('nine',3,117,114),('square',16,223,222)]:
        item=out[name]
        require(item['original']==base and all(x['presses']>=base for x in item['by_swaps'][:budget])
                and item['by_swaps'][budget]['presses']==best and item['by_swaps'][budget]['winners']==1,'wrong optimum')
    # One explicit path, checked separately from the lower bound. A dot
    # introduces the next whole spare. Each step replaces exactly one stamp.
    out['path']=path=path_example(square)
    bound=out['square']['by_shared'][4]
    require(bound==max(step['presses'] for step in path)==245 and path[-1]['presses']==222,'peak')
    return out


def path_example(square,order='. . AB . . . CD . KL MN EF OP IJ . GH .'):
    chosen={w for w in square if isinstance(w,str)}
    spares=iter(w for w in square if isinstance(w,tuple))
    path=[]
    for word,token in zip(list(square)[:8]+['EFKL','EFMN','EFIJ','EFOP','GHIJ','GHKL','GHMN','GHOP'],
                          order.split(),strict=True):
        extra=next(spares) if token=='.' else token
        require(word in chosen and extra not in chosen,'invalid exchange')
        chosen.remove(word)
        chosen.add(extra)
        path.append(dict(give=word,take=token,presses=cost_sum(square,chosen)))
    return path


if __name__=='__main__':
    data=examples()
    if '--write' in sys.argv:save(OUT,data)
    require(data==json.loads(OUT.read_text()),'reader examples changed')
    for name in ('cat','nine','square'):
        row=data[name]
        print(name,row['choices'],'possible stamps,',row['boxes'],'boxes by distance',
              [r['presses'] for r in row['by_swaps']])
