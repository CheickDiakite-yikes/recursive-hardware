"""Exact worst future when reading can pause and every circuit change costs extra."""
from itertools import combinations
import json
import sys

from journal.return_check import elapsed
from journal.returns import FEE, service
from tools.record import require, save
from .decision import samples, optimum, HERE
from .pressure import switches

OUT=HERE/'joint.json'
X=50_000
LATE=850_000


def guarantee(p,x,first,q):
    """Positive means build. Assumes two possible returns, see JOINT.md for q range."""
    require(0<=first<=p.b[1] and x>=0 and q>=0,'joint arguments')
    u,v=p.r[1,'P'],p.r[1,'1']
    return x*u-p.b[1]-service(x,u,v,first)+p.a-2*q


def enumerate_bills(p,queues,windows,q):
    """Convex integer split solver. Price every route and every return subset."""
    totals={}
    for route,fixed in p.base.items():
        cost=fixed
        extra=[]
        for g,(n,a) in enumerate(zip(queues,windows,strict=True),1):
            old,new=route[g-1:g+1]
            b=p.b[g] if new==str(g) else 0
            v=p.r[g,new]
            normal=elapsed(n,p.r[g,old],v,b,a if b else 0)
            cost+=normal-b+q*int(old!=new)
            if b and old!='P':
                extra.append(elapsed(n,p.r[g,'P'],v,b,a)+FEE+q-normal)
        require(len(extra)<=2,'return count')
        totals[route]=min(cost+sum(s) for i in range(len(extra)+1)
                          for s in combinations(extra,i))
    return optimum(totals)


def verify_panel(p,qmax):
    pairs=0
    for route in p.base:
        if route[1]!='P':
            continue
        companion='P1'+route[2:]
        make=route[2]=='2'
        require(switches(companion)-switches(route)+int(make)==2,'unpaired switch')
        offset=p.base[route]-p.base[companion]+p.b[1]-int(make)*FEE
        require(offset>=p.a and (make or offset==p.a),'pairing bound')
        pairs+=1
    require(pairs==5,'missing wait plan')
    # Each candidate bill is affine in q. The two witness plans need no
    # temporary changes. Their first-gap terms are common within each action.
    for q in (0,qmax):
        windows=(p.b[1],0,p.b[3])
        best=enumerate_bills(p,(X,0,LATE),windows,q)
        require(best['paths']==[['PPP3'],['P1P3']] and
                best['margin']==guarantee(p,X,p.b[1],q),'attainment')
    # Direct falsification with the combined example, and unrelated first queue.
    for x,a,q in [(X,p.b[1]*95//100,200_000_000),(0,0,3),(172_003,42,qmax//3)]:
        best=enumerate_bills(p,(x,0,LATE),(a,0,p.b[3]),q)
        require(best['margin']==guarantee(p,x,a,q),'direct comparison')


def collect():
    out={}
    for fresh,label in ((False,'earlier'),(True,'new')):
        tables={k:p for k,p,_ in samples(fresh)}
        full=min(guarantee(p,X,p.b[1],0) for p in tables.values())
        # Include both the first tie and an extra nanosecond beyond it.
        qmax=full//2+1
        for p in tables.values():
            verify_panel(p,qmax)
        rows=[]
        for percent in [100,99,97,95,93]:
            margin,key=min((guarantee(p,X,p.b[1]*percent//100,0),k) for k,p in tables.items())
            rows.append(dict(percent=percent,table=key,margin_ns=margin,
                             with_200ms_ns=margin-400_000_000))
        require(rows[0]['with_200ms_ns']>0 and rows[3]['margin_ns']>0>
                rows[3]['with_200ms_ns'],'joint counterexample')
        out[label]=dict(tables=len(tables),q_max_ns=qmax,rows=rows)
    return out


if __name__=='__main__':
    results=collect()
    if sys.argv[1:]==['--write']:
        save(OUT,results)
    else:
        require(len(sys.argv)==1 and json.loads(OUT.read_bytes())==results,'joint drift')
    print(results)
