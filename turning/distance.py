"""Fixed-budget exchange witnesses. All-cuts oracle small, exact group reduction large."""
from collections import Counter, defaultdict
from itertools import combinations, product
from pathlib import Path
import json, sys
from tools.record import require, save

OUT=Path('turning/distance.json')


def parts(word):
    for bits in range(1 << (len(word)-1)):
        last=0
        tokens=[]
        for i in range(1,len(word)+1):
            if i==len(word) or bits & (1<<(i-1)):
                if i-last>1:tokens.append(word[last:i])
                last=i
        yield frozenset(tokens),sum(len(t)-1 for t in tokens)


def supports(rows):
    freq=Counter()
    for w in rows:
        freq.update({w[i:j] for i in range(len(w)) for j in range(i+2,len(w))} | {w[i:] for i in range(1,len(w)-1)})
    return freq


def exact(rows,k):
    # A proper substring specific to one row can always be upgraded to that
    # entire row. All possible parses are still checked, including double use.
    pool=[t for t,d in supports(rows).items() if d>1]
    cuts={w:list(parts(w)) for w in rows}
    baseline=sum(sorted(((len(w)-1)*v for w,v in rows.items()),reverse=True)[:k])
    out=[]
    for n in range(min(k,len(pool))+1):
        best=0
        for subset in combinations(pool,n):
            plan=set(subset)
            saved=0
            priv=[]
            for w,v in rows.items():
                gain=v*max(score for needed,score in cuts[w] if needed<=plan)
                saved+=gain
                priv.append((len(w)-1)*v-gain)
            best=max(best,saved+sum(sorted(priv,reverse=True)[:k-n]))
        out.append(best-baseline)
    return out


def triples(d):
    return {(i,100+i,200+j): (6*d-9 if i==0 else 2*d-1)
            for i in range(d) for j in range(d if not i else 3)}


def graph(n):
    require(n>=8 and n%2==0,'vertices')
    return [(i,n//2+(i+j)%(n//2)) for i in range(n//2) for j in range(4)]


def corpus(n,constant):
    h={(2*i,2*i+1,2*j,2*j+1):4 if constant else (5 if not k else 6)
       for k,(i,j) in enumerate(graph(n))}
    h.update({tuple(range(2*n+4*i,2*n+4*i+4)):3 if constant else 4 for i in range(n)})
    return h


def boundary(n):
    # Fresh implementation using endpoint sets only. Each subset is tried.
    adj=[0]*(n//2)
    for i,j in graph(n):adj[i]|=1<<(j-n//2)
    internal=[-1]*(n+1)
    perturb=[-100*n]*(n+1)
    for left in range(1<<(n//2)):
        neighbors=[v for i,v in enumerate(adj) if left>>i&1]
        for right in range(1<<(n//2)):
            s=len(neighbors)+right.bit_count()
            e=sum((v&right).bit_count() for v in neighbors)
            internal[s]=max(internal[s],e)
            bonus=(0,2,1)[(left&1)+(right&1)]
            perturb[s]=max(perturb[s],6*e-12*s+bonus)
    # Only n spare words. Keep full words on excess singly touched edges.
    uniform=[3*e-5*s-max(0,3*s-e-n) for s,e in enumerate(internal)]
    require(perturb[0]==0 and max(perturb[1:n])<0 and perturb[n]==1,'unexpected short improvement')
    require(uniform[n]==n and max(uniform)==n,'uniform maximum')
    if n<=12:
        for const,values in enumerate([perturb,uniform]):
            rows=corpus(n,const)
            require(max(supports(rows).values())==4,'support')
            require(exact(rows,2*n)==values,'all-cuts disagreement')
    return dict(special=perturb,uniform=uniform)


def census():
    # Independent mask computation for the complete binary weighted family.
    # Track distance from a fixed private optimum, including new private words.
    W=list(product(range(2),repeat=3))
    pairs=list(product(range(2),repeat=2))
    hit=[(1<<pairs.index(w[:2]))|(1<<pairs.index(w[1:])) for w in W]
    checked=0
    wins=Counter()
    for w in product(range(4),repeat=8):
        if not any(w):continue
        order=sorted([i for i in range(8) if w[i]],key=lambda i:-w[i])
        d=max(sum(bool(hit[i]&(1<<j)) for i in order) for j in range(4))
        private=[0]
        for i in order:private.append(private[-1]+2*w[i])
        n=len(order)
        best=[n+1]*(n+1)
        for mask in range(1,16):
            count=mask.bit_count()
            if count>n:continue
            base=sum(w[i] for i in order if hit[i]&mask)
            rest=sorted(order,key=lambda i:-(1 if hit[i]&mask else 2)*w[i])
            chosen=0
            for k in range(count,n+1):
                if k>count:
                    i=rest[k-count-1]
                    base+=w[i] if hit[i]&mask else 2*w[i]
                    chosen|=1<<i
                if base>private[k]:
                    # Optimal private completion for a given mask need not
                    # minimize distance among all strict improvements.
                    dist=k-sum((chosen>>i)&1 for i in order[:k])
                    best[k]=min(best[k],dist)
        for k in range(1,n+1):
            checked+=1
            if best[k]<=n:
                # See if an improvement is reachable even closer, allowing
                # private completions that are suboptimal for the chosen mask.
                for r in range(1,best[k]):
                    before=order[:k]
                    after=order[k:]
                    found=False
                    for drop in combinations(before,r):
                        for m in range(1,16):
                            t=m.bit_count()
                            if not 0<=r-t<=len(after):continue
                            delta=sum(w[i]*((1 if hit[i]&m else 0)-2) for i in drop)
                            delta+=sum(w[i] for i in after if hit[i]&m)
                            delta+=sum(sorted([w[i] if hit[i]&m else 2*w[i] for i in after],reverse=True)[:r-t])
                            if delta>0:
                                found=True
                                break
                        if found:break
                    if found:
                        best[k]=r
                        break
                require(best[k]<=d,'exchange bound failed')
                wins[str(best[k])]+=1
    return dict(checks=checked,improving=dict(wins))


def results():
    three={}
    for d in range(3,13):
        rows=triples(d)
        curve=exact(rows,d)
        require(max(curve[:-1])==0 and curve[-1]==3,'sharp triples')
        three[str(d)]=curve
    four={str(n):boundary(n) for n in range(8,19,2)}
    return dict(triples=three,four=four,binary=census())


if __name__=='__main__':
    data=results()
    if '--write' in sys.argv:save(OUT,data)
    require(data==json.loads(OUT.read_text()),'census changed')
    print('Literal and graph checks passed',data['binary'])
