from pathlib import Path
import csv,json,math,sys,statistics
from tools.record import Run,save,sha,require
from frontier.study import stage


def interval(x,N):
    z=1.959963984540054
    p=x/N
    center=p+z*z/(2*N)
    error=z*math.sqrt((p*(1-p)+z*z/(4*N))/N)
    return [(center+s*error)/(1+z*z/N) for s in [-1,1]]


def exact_mean(q,n):
    # Number of pair types with degree >=3. A diagonal pair occurs in 2q-1 distinct
    # triples, all other pairs in 2q. Without replacement the degree is hypergeometric.
    def prob(m):
        N=q**3
        p=math.prod(1-m/(N-i) for i in range(n))
        p1=p*m*n/(N-m-n+1)
        p2=p1*(m-1)*(n-1)/(2*(N-m-n+2))
        return 1-math.fsum([p,p1,p2])
    return q*prob(2*q-1)+(q*q-q)*prob(2*q)


def summary(lines,q,n,c,N):
    rows=[list(map(int,l)) for l in list(csv.reader(lines.splitlines()))[1:]]
    require(len(rows)==N and all(i==t[0] and len(t)==9 for i,t in enumerate(rows)),'sample')
    def group(offset):
        series=[r[offset:offset+4] for r in rows]
        require(all((d>=3)==(x+y>0) and (d>3)==(y>0) and o in [0,1] and (not o or x>1)
                    for d,x,y,o in series),'degree')
        z=[x+y for d,x,y,o in series]
        hits=sum(v>0 for v in z)
        return dict(hits=hits,frequency=hits/N,wilson95=interval(hits,N),mean=statistics.mean(z),
                    mean_se=statistics.stdev(z)/N**0.5,degree4plus=sum(y>0 for d,x,y,o in series),
                    overlap=sum(o for d,x,y,o in series),invalid=sum(y+o>0 for d,x,y,o in series))
    return dict(q=q,n=n,c=c,N=N,poisson=1-math.exp(-4*c**3/3),
                finite_lambda=8*math.comb(n,3)/q**4,mean_exact=exact_mean(q,n),
                observed=group(1),control=group(5))


def run(root,pilot):
    root=Path(root)
    cfg=json.load(open('shared/onset.json'))
    N=64 if pilot else cfg['trials']
    seed=cfg['pilot_seed' if pilot else 'seed']
    hashes={f:sha('shared/'+f) for f in ['onset.cpp','scaling.py','onset.json']}
    def compile(r):
        r.call('cc','c++','-std=c++17','-O3','shared/onset.cpp','-o',r.d/'onset')
        return {}
    cc=stage(root,'compiler',compile,hashes)
    exe=root/'compiler'/cc['attempt']/'onset'
    allrows=[]
    for q in ([512] if pilot else cfg['alphabets']):
        for c in ([1.5] if pilot else cfg['scales']):
            n=int(c*round(q**(1/3))**4+.5)
            require(round(q**(1/3))**3==q,'cube')
            sid=seed*1000000+100*q+round(c*4)
            def cell(r):
                log=r.call('trial',exe,q,n,N,sid,timeout=90)
                return {'data':summary(log,q,n,c,N)}
            rec=stage(root,f'q{q}c{round(4*c)}',cell,dict(**hashes,sid=sid,trials=N))
            allrows.append(rec['data'])
        print(q,[x['observed']['frequency'] for x in allrows if x['q']==q],flush=True)
    save(root/'grid.json',allrows)


if __name__=='__main__':run(sys.argv[1],'pilot' in sys.argv)
