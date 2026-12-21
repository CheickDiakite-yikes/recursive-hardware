"""Frozen weighted experiment and literal bounded audit."""
import csv,json,math,statistics,sys
from fractions import Fraction
from itertools import product,combinations
from collections import defaultdict,Counter
from pathlib import Path
from tools.record import Run,save,sha,require
from frontier.study import stage
from .scaling import interval


def theory(x,j):
    return sum(t*max(0,1-i*x)**j for i,t in enumerate([8,-12,6,-1],1))/math.factorial(j)


def extrema(j):
    coeff=[]
    knots=[Fraction(0),Fraction(1,4),Fraction(1,3),Fraction(1,2),Fraction(1)]
    for a,b in zip(knots,knots[1:]):
        coeff.append([sum(-i*t*(1-i*a)**(j-1-d)*(1-i*b)**d
                    for i,t in enumerate([8,-12,6,-1],1) if i*a<1) for d in range(j)])
    signs=[1 if v>0 else -1 for row in coeff for v in row if v]
    require(signs==sorted(signs,reverse=True) and min(signs)<0<max(signs),'root count')
    a,b=0,1
    for _ in range(60):
        x=(a+b)/2
        g=sum(-i*t*max(0,1-i*x)**(j-1) for i,t in enumerate([8,-12,6,-1],1))
        if g>0:a=x
        else:b=x
    return dict(alpha=x,value=theory(x,j),bernstein=[[str(t) for t in row] for row in coeff])


def small():
    stats=Counter()
    witness=None
    domain=list(product(range(2),repeat=3))
    for masses in product(range(4),repeat=8):
        if not any(masses):continue
        stats['corpora']+=1
        W={w:n for w,n in zip(domain,masses) if n}
        n=len(W)
        edges=defaultdict(set)
        for w in W:
            for h in {w[:2],w[1:]}: edges[h].add(w)
        survive=set()
        for h,ws in edges.items():
            a=sorted(W[w] for w in ws)
            if any(sum(a[:i])>x for i,x in enumerate(a)):survive.add(h)
        ranked=sorted(W.values(),reverse=True)
        base=[2*sum(ranked[:k]) for k in range(n+1)]
        opt=base.copy()
        trimmed=base.copy()
        for t in range(1,min(n,len(edges))+1):
            for hs in combinations(edges,t):
                covered=set().union(*(edges[h] for h in hs))
                score=sum(W[w] for w in covered)
                gains=sorted([x if w in covered else 2*x for w,x in W.items()],reverse=True)
                for k in range(t,n+1):
                    opt[k]=max(score,opt[k])
                    if survive.issuperset(hs):trimmed[k]=max(score,trimmed[k])
                    score+=gains[k-t]
        require(opt==trimmed and bool(survive)==(opt!=base),'converse')
        for k in range(1,n+1):
            p=2*ranked[k-1]
            upper=sum(max(0,sum(min(W[w],max(p-W[w],0)) for w in ws)-p) for ws in edges.values())
            gain=opt[k]-base[k]
            require(gain<=upper,'price')
            stats['prices']+=1
            stats['loose']+=gain<upper
            if gain==0<upper and not witness:witness=[list(W.items()),k,gain,upper]
    return dict(stats=stats,gap=witness,probability=extrema(3),mean=extrema(4))


def analyze(log,N,scale,xs,n):
    rows=[list(map(int,line)) for line in list(csv.reader(log.splitlines()))[1:]]
    require(len(rows)==N and all(r[0]==i and len(r)==5+2*len(xs) and (r[3]>0)==(r[4]>0)
                                  for i,r in enumerate(rows)),'rows')
    cells=[]
    for i,t in enumerate(xs):
        x=t/1000
        gains=[r[5+2*i]/scale for r in rows]
        upper=[r[6+2*i]/scale for r in rows]
        require(all(a<=b for a,b in zip(gains,upper)),'upper')
        hits=sum(g>0 for g in gains)
        cells.append(dict(x=x,k=(t*n+500)//1000,hits=hits,observed=hits/N,interval=interval(hits,N),
            limit=1-math.exp(-4*theory(x,3)/3),mean=statistics.mean(gains),
            se=statistics.stdev(gains)/math.sqrt(N),mean_limit=4*theory(x,4)/3,
            mean_gap=statistics.mean(upper)-statistics.mean(gains),loose=sum(a<b for a,b in zip(gains,upper))))
    return dict(n=n,trials=N,any=sum(r[3]>0 for r in rows)/N,any_limit=1-math.exp(-2/3),
                max_active=max(r[3] for r in rows),irregular=sum(r[1]==0 for r in rows),cells=cells)


def run(root,pilot):
    root=Path(root)
    cfg=json.load(open('shared/weighted.json'))
    N=32 if pilot else cfg['trials']
    xs=cfg['fractions_thousandths']
    hashes={k:sha('shared/'+k) for k in ('weighted.py','weighted.cpp','weighted.json','scaling.py')}
    def compile(r):
        r.call('cc','c++','-std=c++17','-O3','shared/weighted.cpp','-o',r.d/'study')
        return {}
    cc=stage(root,'compiler',compile,hashes)
    exe=root/'compiler'/cc['attempt']/'study'
    if not pilot:
        def census(r):return json.loads(r.call('small',sys.executable,'-B','-m','shared.weighted','small',timeout=180))
        result=stage(root,'census',census,hashes)
        print(result['stats'],result['gap'],flush=True)
    allrows={}
    for q in ([1000] if pilot else cfg['alphabets']):
        n=round(q**(4/3))
        seed=cfg['pilot_seed' if pilot else 'seed']*10000+q
        def cell(r):
            scale=cfg['weight_denominator']
            log=r.call('trial',exe,q,n,N,seed,scale,cfg['limit_survivors'],*((n*t+500)//1000 for t in xs),timeout=240)
            return dict(data=analyze(log,N,scale,xs,n))
        data=stage(root,f'q{q}',cell,dict(**hashes,seed=seed,trials=N))['data']
        print(q,data['any'],data['max_active'],[row['observed'] for row in data['cells']],flush=True)
        allrows[q]=data
    save(root/'grid.json',allrows)


if __name__=='__main__':
    if sys.argv[1]=='small':print(json.dumps(small()))
    else:run(sys.argv[1],'pilot' in sys.argv)
