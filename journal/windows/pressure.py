"""Tests suggested during review, separate from the prediction in PLAN.md."""
from copy import copy
from fractions import Fraction
import json
import sys

from . import box, decision as d, partial
from journal.returns import FEE, service, first_positive
from journal.return_check import elapsed
from tools.record import require, save

OUT=d.HERE/'pressure.json'


def switches(path):
    return sum(a!=b for a,b in zip(path,path[1:]))


def every_change(p, x=50_000):
    """First charge where a later delivery can produce a tie. Full overlap."""
    for path in p.base:
        if path[1]!='P':
            continue
        companion='P1'+path[2:]
        make=path[2]=='2'
        require(p.base[path]-p.base[companion]+p.b[1]==(p.c if make else p.a),
                'nonuniform offsets')
        require(switches(companion)-switches(path)+int(make)==2,'switch difference')
    require(p.c-FEE >= p.a,'wrong limiting class')
    lower=p.ends(x)[0]
    require(lower>0,'initial build must win')
    fee=Fraction(lower,2)
    # At this price, and one ns either side, directly price all plans.
    for h in ((lower-1)//2,fee,lower//2+1):
        totals={s:p.direct(s,(x,0,850_000),2,h)+switches(s)*h for s in p.base}
        r=d.optimum(totals)
        require(r['paths']==[['PPP3'],['P1P3']] and r['margin']==lower-2*h,
                'late witness')
    return int(fee) if fee.denominator==1 else fee


def inverted(p):
    """Exchange second and third construction prices and retain the transfer prices."""
    other=copy(p)
    other.b={1:p.b[1],2:p.b[3],3:p.b[2]}
    other.base={path:c+sum(other.b[g]-p.b[g] for g in [2,3] if path[g]==str(g))
                for path,c in p.base.items()}
    other.check_suffixes()
    windows=tuple(other.b[g] for g in (1,2,3))
    require(other.delta > partial.delta(other,3,windows[2]) > FEE,'inversion failed')
    out=[]
    for k in range(3):
        def lead(n):
            return partial.minimum(other,n,windows,k)
        x=first_positive(lead)
        for n in (x-1,x):
            measured=min(other.race((n,y,y),k)['margin_ns'] for y in (0,850_000))
            require(measured==lead(n),'explicit inversion witness')
        out.append(x)
    return out


def corner(p,scenario,seconds,parts):
    """Exact zero-return prices using two split methods at a specified point."""
    costs={}
    for path,total in p.base.items():
        for g,(n,b,t) in enumerate(zip(scenario.queues,seconds,parts,strict=True),1):
            u,v=p.r[g,path[g-1]],p.r[g,path[g]]
            if path[g]==str(g):
                charge=b*10**9
                window=t*charge//1000
                a=elapsed(n,u,v,charge,window)
                require(a==charge+service(n,u,v,window),'split solvers')
                total+=a-p.b[g]
            else:
                total+=n*min(u,v)
        costs[path]=total
    return d.optimum(costs)['margin']


def exact_common(p):
    """Certify the Semeion job where the coarse zero-return bound straddles zero."""
    lo,hi=4_975_000_000,32_000_000_000
    # Pair every other zero-return waiting path with a building path.
    rows=[r for r in box._rows(p,box.COMMON) if r.used==0]
    def line(path):
        pairs=[]
        value=p.base[path]
        for g,n in enumerate(d.JOB,1):
            u,v=p.r[g,path[g-1]],p.r[g,path[g]]
            if path[g]==str(g):
                require(n*u>hi,'not saturated')
                pairs.append((u,v))
                value+=n*v-p.b[g]
            else:
                value+=n*min(u,v)
        return value,pairs
    a,left=line('PP23')
    b,right=line('P1P3')
    require(len(left)==len(right)==2,'unequal build counts')
    unresolved=[]
    for r in rows:
        if not r.build_now and max(box._gap(r,t,box.COMMON) for t in rows if t.build_now)<=0:
            unresolved.append(r)
    require(len(unresolved)==1 and unresolved[0].fixed==a and
            unresolved[0].coefficients==((2,sum(Fraction(v,u) for u,v in left)),),
            'unexpected unresolved rival')
    # The two build prices cancel. Only their common usable duration remains.
    # Evaluate all slope changes, not a grid of sampled fractions.
    points={lo,hi}
    for u,v in left+right:
        for n in range(lo//u,hi//u+2):
            for x in (n*u,n*u-v):
                if lo<x<hi:
                    points.add(x)
    def residual(x,pairs):
        return sum((x//u)*v+max(0,x%u+v-u) for u,v in pairs)
    return min((a-b-residual(x,left)+residual(x,right),x) for x in points)


def lost_witnesses(panel,seconds):
    """Where does the later delivery cease to attain the pairing bound?"""
    failed=[]
    for key,p in panel.items():
        other=copy(p)
        b=seconds*10**9
        other.base={s:v+(b-p.b[3])*int(s[3]=='3') for s,v in p.base.items()}
        other.b={**p.b,3:b}
        other.check_suffixes()
        try:
            every_change(other)
        except ValueError as exc:
            if str(exc)!='late witness':
                raise
            failed.append(key)
    return failed


def serial(fee):
    return str(fee) if isinstance(fee,Fraction) else fee


def collect():
    out={}
    for new,label in [(False,'previous'),(True,'followup')]:
        panel=dict((k,p) for k,p,_ in d.samples(new))
        fees={k:every_change(p) for k,p in panel.items()}
        out[label]=dict(first_fee_ns=serial(min(fees.values())),
                        fees={k:serial(v) for k,v in fees.items()})
        swapped=[inverted(p) for p in panel.values()]
        out[label]['swapped_cutoffs']=[max(v) for v in zip(*swapped)]
        if not new:
            out[label]['lost_witnesses']={str(b):lost_witnesses(panel,b) for b in (5,1)}
            continue
        for name,scenario,seconds,parts in [
            ('common',box.COMMON,(5,5,5),(995,995,995)),
            ('independent',box.INDEPENDENT,(18,7,32),(950,1000,950))]:
            bounds={k:list(box.bounds(p,scenario)) for k,p in panel.items()}
            unresolved=[k for k,r in bounds.items() if min(r)<=0]
            failed={k:corner(panel[k],scenario,seconds,parts) for k in unresolved}
            exact={}
            for k,value in list(failed.items()):
                if value>0:
                    require(name=='common','more analysis needed')
                    exact[k]=list(exact_common(panel[k]))
                    require(exact[k][0]>0 and min(bounds[k][1:])>0,'unresolved')
                    del failed[k]
            require(all(v<0 for v in failed.values()), 'corner includes tie')
            out[label][name]=dict(coarse_positive=len(panel)-len(unresolved),
                                  exact_pair=exact,failed=failed,
                                  minimum_ns=[min(v) for v in zip(*bounds.values())])
    return out


if __name__=='__main__':
    data=collect()
    if sys.argv[1:]==['--write']:
        save(OUT,data)
    else:
        require(len(sys.argv)==1 and data==json.loads(OUT.read_bytes()),'control drift')
    print({k:{f:v for f,v in row.items() if f!='fees'} for k,row in data.items()})
