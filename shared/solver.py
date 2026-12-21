"""Tiny literal oracle. Tuples of integers are ordered RV32I operation names."""
from collections import Counter
from itertools import combinations
from math import comb
from tools.record import require


def sites(w, width=None):
    for i in range(len(w)-1):
        for j in range(min(len(w),i+(width or len(w))),i+1,-1):
            yield i,w[i:j]


def vocabulary(words,mode):
    require(mode in ('direct','tree','flat'),'unknown grammar')
    return list(dict.fromkeys(t for w in words for _,t in sites(w,3 if mode=='flat' else None)))


def parse(w,S):
    # Value and one attaining segmentation. Stable longest-first tie break.
    a=[(0,())]*(len(w)+1)
    for i in reversed(range(len(w))):
        a[i]=max(((j-i-1+a[j][0],(w[i:j],)+a[j][1])
                  for j in range(len(w),i,-1) if j==i+1 or w[i:j] in S),
                 key=lambda x:x[0])
    return a[0]


def feasible(t,S,mode):
    return len(t)<=3 or mode=='direct' or (mode=='tree' and len(t)-parse(t,S)[0]<=3)


def value(words,S):
    return sum(weight*parse(w,S)[0] for w,weight in words.items())


def greedy(words,k,mode='tree'):
    V=vocabulary(words,mode)
    S=set()
    old=0
    trace=[]
    for _ in range(k):
        scores=[(t,value(words,S|{t})-old) for t in V if t not in S and feasible(t,S,mode)]
        if not scores: break
        t,g=max(scores,key=lambda x:x[1])
        trace.append(dict(chosen=t,gain=g,ties=sum(a==g for _,a in scores),scores=scores))
        S.add(t)
        old+=g
    return old,trace


def irrevocable(words,k):
    state=[(tuple((s,) for s in w),n) for w,n in words.items()]
    choices=[]
    defined=set()
    for _ in range(k):
        pool=dict.fromkeys(t for w,n in state for _,t in sites(w,3) if sum(t,()) not in defined)
        if not pool: break
        def step(t):
            z=sum(t,())
            new=[]
            gain=0
            for w,n in state:
                i=0
                out=[]
                while i<len(w):
                    if w[i:i+len(t)]==t:
                        out.append(z)
                        i+=len(t)
                        gain+=(len(t)-1)*n
                    else:
                        out.append(w[i])
                        i+=1
                new.append((tuple(out),n))
            return gain,z,new
        gain,z,state=max(map(step,pool),key=lambda x:x[0])
        choices.append((z,gain))
        defined.add(z)
    return sum(g for _,g in choices),choices


def brute(words,k,mode='tree'):
    """Independent segmentation by all binary cut patterns. Prerequisites checked in length order."""
    V=vocabulary(words,mode)
    def cuts(w):
        for mask in range(1<<(len(w)-1)):
            i=0
            parts=[]
            for j in range(1,len(w)+1):
                if j==len(w) or mask&(1<<(j-1)):
                    parts.append(w[i:j])
                    i=j
            yield len(w)-len(parts),frozenset(t for t in parts if len(t)>1)
    options={w:sorted(cuts(w),key=lambda x:-x[0]) for w in words}
    prereq={t:[s for v,s in cuts(t) if 2<=len(t)-v<=3] for t in V if len(t)>3 and mode=='tree'}
    best=-1
    tested=0
    for plan in combinations(V,min(k,len(V))):
        S=set(plan)
        if any(t in S and not any(s<=S for s in sets) for t,sets in prereq.items()): continue
        tested+=1
        score=sum(words[w]*next(v for v,s in opts if s<=S) for w,opts in options.items())
        if score>best:
            best,chosen=score,plan
    require(best>=0 and best==value(words,set(chosen)),'independent parse disagreement')
    return dict(score=best,plan=chosen,legal=tested)


def coverage(words,k):
    """Exhaustive unions of coupon masks. Evaluate exact mass via grouped bit counts."""
    require(all(1<=len(w)<=3 for w in words),'coverage length')
    V=vocabulary(words,'flat')
    weight=Counter()
    tokens=Counter()
    for i,(w,n) in enumerate(words.items()):
        weight[n]|=3<<(2*i)
        for _,t in sites(w):
            tokens[t]|=((1<<(len(t)-1))-1)<<(2*i)
    def mass(m):
        return sum(n*(m&bits).bit_count() for n,bits in weight.items())
    k=min(len(V),k)
    scores=[tokens[t] for t in V]
    best=-1
    ties=0
    for ids in combinations(range(len(V)),k):
        m=0
        for i in ids: m|=scores[i]
        v=mass(m)
        if v>best:
            best,plan,ties=v,tuple(V[i] for i in ids),1
        elif v==best:
            ties+=1
    require(best==value(words,set(plan)),'coupon parse')
    return dict(score=best,plan=plan,ties=ties,examined=comb(len(V),k))


def rows(k,shared,spill):
    return {(i+1,0,k+1+j):n for i in range(k) for j,n in
            list(enumerate(shared))+list(enumerate(spill,len(shared)+len(spill)*i))}


def tight(k):
    if k==1: return {(1,0,2):1}
    return rows(k,[2*k*(k-1)**j*k**(k-1-j) for j in range(k)],[(k-1)**k]*(2*k))


def strict(config):
    d=config['primary']
    return rows(d['rows'],d['shared_columns'],d['private_per_row'])
