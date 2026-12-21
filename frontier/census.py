"""Enumerate equality types of chain inputs. Try every contraction recursively."""
import json
import sys
from functools import lru_cache
from pathlib import Path
from tools.record import require, save

# bit 0 is D. The symbols A, B, ... are distinct non-destination registers.
def types(n):
    def more(state, used):
        if len(state)==n:
            yield state
            return
        yield from more(state+(1,),used)
        for i in range(1,used+2):
            yield from more(state+(1 | 1<<i,),max(used,i))
    for h in (0,1,2,3,6):
        yield from more((h,), (h&~1).bit_count())


def moves(state):
    for i,a in enumerate(state):
        for j in range(i+1,min(i+3,len(state))):
            a |= state[j] & ~1
            if a.bit_count()<=2:
                yield j-i, i, state[:i]+(a,)+state[j+1:]


@lru_cache(maxsize=300000)
def exact(state):
    """At-most-k gains for optimum, first-tie greedy, and worst greedy tie."""
    n=len(state)
    choices=[(g,i,exact(t)) for g,i,t in moves(state)]
    if not choices:
        return ((0,)*n,)*3
    top=max(g for g,i,t in choices)
    ties=[t for g,i,t in choices if g==top]
    def at(x,k):
        return x[min(k,len(x)-1)]
    best=[0]
    early=[0]
    late=[0]
    for k in range(n-1):
        best.append(max(g+at(t[0],k) for g,i,t in choices))
        early.append(top+at(ties[0][1],k))
        late.append(top+min(at(t[2],k) for t in ties))
    return tuple(map(tuple,(best,early,late)))


def intervals(s):
    """Independent suffix DP. Recover live-ins by reading registers before first write."""
    n=len(s)
    d=[[0]*n for _ in range(n+1)]
    for i in reversed(range(n)):
        d[i]=d[i+1].copy()
        external=s[i]
        for j in range(i+1,n):
            external |= (s[j]//2)*2
            if external.bit_count()>2:
                break
            cost=(j-i+1)//2
            for k in range(cost,n):
                d[i][k]=max(d[i][k],j-i+d[j+1][k-cost])
    return tuple(d[0])


def sweep(n):
    states=bad=losses=0
    first=None
    worst=None
    for s in types(n):
        opt,early,late=exact(s)
        require(opt==intervals(s),'DP inconsistency')
        require(opt==early,f'claim refuted {s, opt, early}')
        states+=1
        bad+=late!=opt
        for k,(a,b) in enumerate(zip(opt,late)):
            if b<a:
                losses+=1
                row=dict(state=s,k=k,greedy=b,best=a)
                if first is None:
                    first=row
                if worst is None or b*worst['best'] < a*worst['greedy']:
                    worst=row
    return dict(n=n,states=states,positive_budgets=states*(n-1),sensitive=bad,
                losses=losses,first=first,worst=worst)


if __name__=='__main__':
    out=Path(sys.argv[1])
    out.mkdir(exist_ok=True,parents=True)
    for n in range(1,int(sys.argv[2])+1):
        p=out/f'{n}.json'
        if not p.exists():
            save(p,sweep(n))
        print(p.read_text().replace('\n',''),flush=True)
