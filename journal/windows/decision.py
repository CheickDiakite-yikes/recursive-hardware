"""Price the frozen job and contrast two different definitions of a switch budget."""
from collections import Counter
import json
from pathlib import Path
import sys

from journal import returns as s, return_check as other
from tools.record import require, save, sha

HERE=Path('journal/windows')
OUT=HERE/'decision.json'
JOB=(50_000,100_000,100_000)


def samples(new):
    measured=json.loads((HERE/'results.json').read_bytes())
    require(measured['freeze']==sha(HERE/'freeze.json') and
            json.loads((HERE/'freeze.json').read_bytes())['queues']==list(JOB),'protocol')
    shifts=s.model.changes()
    records=other.table('device')['cases']
    longer=other.table('longer')
    prices=other.table('prices')['passes']
    for family,name in zip('AB',['pen_optical','pen_semeion'],strict=True):
        device=records[name]
        rates,work=other.replay(device,longer['cases'][name],longer['extra'])
        series=measured['rates'][name] if new else [None,None]
        require(len(series)==(12 if new else 2),'input count')
        for i,fresh in enumerate(series):
            variant=0 if new else i
            for j,block in enumerate(prices,1):
                key=family+str(j)
                p=s.Panel(key,shifts if variant else dict.fromkeys(shifts,0))
                r=rates.copy()
                if new:
                    require(set(fresh)=={str(g)+h for g,h in p.r if h!='0'},'rate coverage')
                    for pair in p.r:
                        g,h=pair
                        if h!='0':
                            p.r[pair]=40*fresh[str(g)+h]
                    for label,ticks in fresh.items():
                        r[int(label[0]),label[1]]=other.TICK*ticks
                    p.check_suffixes()
                alt=other.Panel(device['history'],block,r,work[variant])
                yield key+'-'+str(i+1),p,alt


def optimum(cost):
    """Retain all winning paths, including ties within a first action."""
    values=[min(v for k,v in cost.items() if k[1]==a) for a in 'P1']
    paths=[sorted(k for k,v in cost.items() if k[1]==a and v==m)
           for a,m in zip('P1',values)]
    return dict(margin=values[0]-values[1],paths=paths,ns=values)


def budget(p,k,all_changes):
    choices={}
    for path in p.base:
        normal=sum(a!=b for a,b in zip(path,path[1:])) if all_changes else 0
        if normal<=k:
            choices[path]=min(2,k-normal)
    return choices


def prices(p,alt,q,k,all_changes=False):
    legal=budget(p,k,all_changes)
    first={route:p.direct(route,q,b) for route,b in legal.items()}
    second={route:alt.price(route,q,b) for route,b in legal.items()}
    require(len({first[k]-second[k] for k in first})==1,'different bills beyond common compilation')
    require(len(legal)==13 or all_changes,'number of plans')
    return optimum(first)


def per_row(p,alt):
    ordinary=[prices(p,alt,JOB,k) for k in range(3)]
    constrained=[prices(p,alt,JOB,k,True) for k in range(1,6)]
    for rows in ordinary,constrained:
        for a,b in zip(rows,rows[1:]):
            require(all(x>=y for x,y in zip(a['ns'],b['ns'])),'more options raised price')
    m0,m1,m2=[row['margin'] for row in ordinary]
    w,b=zip(*(row['ns'] for row in ordinary))
    require(w[1]==w[2] and m1==m0-(w[0]-w[1])+(b[0]-b[1]) and
            m2==m1+b[1]-b[2], 'marginal savings')
    # All initial service costs depend only on the first action.
    u,v=p.r[1,'P'],p.r[1,'1']
    def gap(n):
        return n*u-s.service(n,u,v,p.b[1])
    start=gap(JOB[0])
    def at(n,sign):
        return sign+gap(n)-start
    low=max(s.first_positive(lambda x:at(x,m)) for m in (m0,m2))
    # Upper bound is last strictly negative margin at budget one.
    high=s.first_positive(lambda x:at(x,m1)+1)-1
    for n in {low-1,low,high,high+1}:
        margins=[p.race((n,*JOB[1:]),k)['margin_ns'] for k in range(3)]
        require(margins==[at(n,m) for m in (m0,m1,m2)] and
                (low<=n<=high)==(margins[0]>0>margins[1] and margins[2]>0),'boundary')
    tie=None
    if m0>0>m1 and m2>0:
        tie=min(b[0]-w[1],w[1]-b[2])
        require(tie>0,'first price tie')
        for h in (tie-1,tie,tie+1):
            lead=[p.race(JOB,k,h)['margin_ns'] for k in (1,2)]
            require(lead==[min(w[0],w[1]+h)-min(b[0],b[1]+h),
                           min(w[0],w[1]+h)-min(b[0],b[1]+h,b[2]+2*h)],'fee envelope')
            require((lead[0]<0<lead[1])==(h<tie) and (h!=tie or 0 in lead),'tie')
    return dict(temporary=ordinary,all_changes=constrained,x_range=[low,high],first_tie_ns=tie)


def summarize(rows):
    def stats(name,n):
        margins=[[row[name][i]['margin'] for row in rows] for i in range(n)]
        return dict(range_ns=[[min(ms),max(ms)] for ms in margins],
                    signs=dict(Counter(''.join('B' if m>0 else 'W' if m<0 else '=' for m in case)
                                       for case in zip(*margins))))
    ties=[row['first_tie_ns'] for row in rows]
    return dict(cases=len(rows),temporary=stats('temporary',3),all_changes=stats('all_changes',5),
                strict_range=[max(r['x_range'][0] for r in rows),min(r['x_range'][1] for r in rows)],
                first_failure_ns=min(ties) if None not in ties else 0)


def collect():
    results={}
    for new,key in [(False,'earlier'),(True,'new')]:
        rows={label:per_row(p,alt) for label,p,alt in samples(new)}
        require(len(rows)==(120 if new else 20),'table coverage')
        results[key]=dict(summary=summarize(list(rows.values())),rows=rows)
    return results


if __name__=='__main__':
    data=collect()
    if sys.argv[1:]==['--write']:
        save(OUT,data)
    else:
        require(len(sys.argv)==1 and data==json.loads(OUT.read_bytes()),'decision drift')
    for k,v in data.items():
        print(k,v['summary'])
