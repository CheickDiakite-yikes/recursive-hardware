"""Exact information experiment. All probabilities and decisions are rational."""
from fractions import Fraction as F
from math import comb
from pathlib import Path
import json,sys
from .model import COST,BOX,WORDS,JOBS,oracle,delay,simulate
from turning.boxes import cost_sum
from tools.record import require,save

K=range(17)


def optimal(start,end,trace):
    # Forward shortest paths, including a witness. All transitions pay for the destination.
    paths={start:(0,())}
    for a in trace:
        candidates={}
        for i,(v,path) in paths.items():
            for j in range(max(0,i-1),min(16,i+1)+1):
                option=(v+COST[a][j]+(i!=j),path+(j,))
                if j not in candidates or option<candidates[j]:candidates[j]=option
        paths=candidates
    return paths[end]


def contracts():
    # Cross-check every cost once with the earlier standalone prefix-distance routine.
    for a,(h,l) in enumerate(JOBS):
        rows={w:(h if j<16 else l) for j,w in enumerate(WORDS)}
        require(COST[a]==[cost_sum(rows,d) for d in BOX],'batch disagreement')
    pairs=[]
    for i in K:
        v,path=optimal(0,i,[1]*16)
        short,s=optimal(i,0,[0]*24)
        long,l=optimal(i,0,[1]*72+[0]*24)
        pairs.append(dict(position=i,prefix=path,short=s,long=l,first=v,cost=[v+short,v+long]))
    return pairs


def line(r,q):
    s,l=r['cost']
    return s+(l-s)*q


def decide(rows,q):
    return min((line(r,q),r['position']) for r in rows)[1]


def hull(rows):
    # Pairwise line intersections, retaining only active switches.
    cuts={F(0),F(1)}
    for i,r in enumerate(rows):
        a,b=r['cost']
        for t in rows[i+1:]:
            c,d=t['cost']
            if b-a!=d-c:
                x=F(c-a,b-a-d+c)
                if 0<x<1:cuts.add(x)
    cuts=sorted(cuts)
    pieces=[]
    for lo,hi in zip(cuts,cuts[1:]):
        j=decide(rows,(lo+hi)/2)
        if not pieces or pieces[-1]['position']!=j:
            pieces.append(dict(after=str(lo),position=j))
    return pieces


def binomial(n,q):
    w=[comb(n,x)*q**x*(1-q)**(n-x) for x in range(n+1)]
    require(sum(w)==1,'training mass')
    return w


def risks(rows,n):
    choices=[decide(rows,F(x+1,n+2)) for x in range(n+1)]
    def expectation(q,actual):
        return sum(w*line(rows[j],actual) for w,j in zip(binomial(n,q),choices,strict=True))
    qs=[F(1,10),F(9,10)]
    warm=32*COST[0][0]
    same=warm+sum(expectation(q,q) for q in qs)/2
    flip=warm+sum(expectation(q,1-q) for q in qs)/2
    null=warm+expectation(F(1,2),F(1,2))
    return dict(n=n,choices=choices,matched=str(same),reversal=str(flip),null=str(null))


def solve():
    rows=contracts()
    warm=32*COST[0][0]
    def best(q):return line(rows[decide(rows,q)],q)
    blind=warm+best(F(1,2))
    informed=warm+(best(F(1,10))+best(F(9,10)))/2
    future=warm+(best(F(0))+best(F(1)))/2
    fixed={}
    for a in (28,36):
        for b in (16,88):
            fixed[a,b]=oracle((a+24)*7+b*6,(a+24)*3+b*5)
    def fixed_mean(q):
        return ((1-q)*fixed[28,16]+q*fixed[28,88]+q*fixed[36,16]+(1-q)*fixed[36,88])/2
    follow=warm+F(sum(simulate(delay(0),[1]*b+[0]*24)['total'] for b in [16,88]),2)
    risk=[risks(rows,n) for n in [0,1,2,4,8,16,32,64]]
    require(future<=informed<=blind<=follow and F(risk[0]['matched'])==blind,'ordering')
    for r in risk:
        require(F(r['matched'])>=informed and F(r['null'])>=blind,'information bound')
    return dict(rows=rows,active=hull(rows),blind=str(blind),informed=str(informed),future=str(future),
                immediate=str(follow),fixed=[str(fixed_mean(q)) for q in [F(9,10),F(1,10)]],
                fixed_cells=[fixed[k] for k in sorted(fixed)],risk=risk)


if __name__=='__main__':
    result=json.loads(json.dumps(solve()))
    path=Path('crossing/odds.json')
    if '--write' in sys.argv:
        require(not path.exists(),'already evaluated')
        save(path,result)
    else:require(json.loads(path.read_text())==result,'odds changed')
    print({k:v for k,v in result.items() if k not in ('rows','risk')})
    for r in result['risk']:
        print(r['n'],*[round(float(F(r[k])),4) for k in ['matched','reversal','null']])
        if r['n']==16:print(r['choices'])
