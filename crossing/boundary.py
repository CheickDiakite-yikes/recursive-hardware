"""Try to falsify the word-support threshold with literal printing and exact box counts."""
from itertools import combinations
from pathlib import Path
import sys,json
from turning.boxes import boxes,cost_sum
from turning.distance import exact,supports
from tools.record import require,save


def spares(count,l):
    return {tuple(range(100+4*i,104+4*i)):l for i in range(count)}


def cycle(n):
    rows={(i,i,i,i):6 for i in range(n)}
    rows.update({(i,i,(i+1)%n,(i+1)%n):6 if i else 5 for i in range(n)})
    return rows|spares(n,4)


def regular(n,edges):
    labels=list(range(n+len(edges)))
    incidence=[(i,n+j) for j,edge in enumerate(edges) for i in edge]
    words={(i,i,j,j):80 for i,j in incidence}
    words.update({(j,j,j,j):80 for j in labels[n:]})
    k=len(words)
    words.update(spares(2*n,61))
    support=supports(words)
    require({t:d for t,d in support.items() if d>1}=={(j,j):3 for j in labels},'other shared stamp')
    require(2*k==9*n,'size')
    base=cost_sum(words,set(list(words)[:k]))
    curve=[]
    for s in range(len(labels)+1):
        best=-10**9
        for chosen in combinations(labels,s):
            x=sum(i<n for i in chosen)
            y=s-x
            cut=sum((i in chosen)!=(j in chosen) for i,j in incidence)
            orig=sum((i in chosen)!=(j in chosen) for i,j in edges)
            require(cut>=max(orig,abs(2*y-3*x)),'cut bound')
            selected={(i,i) for i in chosen}
            gains={w:cost_sum({w:v},selected)-v for w,v in words.items()}
            selected.update(sorted(gains,key=gains.get,reverse=True)[:k-s])
            gain=base-cost_sum(words,selected)
            require(2*gain<=-57*x+46*y-57*cut<=8*y-38*cut,'price bound')
            if 5*orig>=3*x:require(2*gain<=-3*s,'linear penalty')
            best=max(gain,best)
        curve.append(best)
    require(curve==exact(words,k) and max(curve)==curve[-1]==6*n,'all cuts comparison')
    return dict(vertices=n,k=k,subsets=1<<len(labels),surplus=curve)


def check():
    data=boxes({'ABCD':7,'ABCE':7,'FGHI':5,'FGHJ':5},2)
    require([r['presses'] for r in data['by_swaps']]==[54,55,48],'two-word witness')
    cases={}
    for n in range(3,7):
        rows=cycle(n)
        require({t:d for t,d in supports(rows).items() if d>1}=={(j,j):3 for j in range(n)},'support')
        counts=boxes(rows,2*n)
        curve=[v['presses'] for v in counts['by_swaps']]
        require(curve[0]==28*n-1 and min(curve[1:-1])>curve[0] and curve[-1]==curve[0]-1,'shortcut')
        require(counts['by_swaps'][-1]['winners']==1,'tie')
        cases[str(n)]=counts
    return dict(two=data,cycles=cases,cubic=[regular(4,list(combinations(range(4),2))),
                regular(6,[(i,j) for i in range(3) for j in range(3,6)])])


if __name__=='__main__':
    p=Path('crossing/boundary.json')
    result=check()
    if '--write' in sys.argv:
        require(not p.exists(),'exists')
        save(p,result)
    else:require(json.loads(p.read_text())==result,'boundary calculation changed')
    for n,r in result['cycles'].items():print('cycle',n,r['boxes'],[item['presses'] for item in r['by_swaps']])
    print(result['cubic'])
