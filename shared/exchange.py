"""Check the elimination and all-budget curve independently of greedy placement."""
import json,random,sys
from collections import Counter,defaultdict
from itertools import combinations,product
from pathlib import Path
from tools.record import Run,require,save,sha
from .solver import coverage,value


def residual(words,k):
    adj=defaultdict(list)
    for w,n in words.items():
        for p in sorted({w[:2],w[1:]}): adj[p].append(n)
    def keep(xs):
        mass=0
        for x in sorted(xs):
            if x<mass: return True
            mass+=x
        return False
    shared=[p for p in adj if keep(adj[p])]
    require(3*len(shared)<=2*len(words),'support')
    best=-1
    for i in range(min(k,len(shared))+1):
        for chosen in combinations(shared,i):
            score=0
            ranks=[]
            for w,n in words.items():
                hit=n if (w[:2] in chosen or w[1:] in chosen) else 0
                score+=hit
                ranks.append((2*n-hit,w))
            extra=sorted(ranks,reverse=True)[:k-i]
            score+=sum(n for n,w in extra)
            if score>best:
                best=score
                plan=chosen+tuple(w for n,w in extra)
    require(best==value(words,set(plan)),'residual parse')
    return best,len(shared)


def check():
    stats=Counter()
    out={}
    for q,cap in [(2,8),(3,4)]:
        domain=list(product(range(q),repeat=3))
        for n in range(1,cap+1):
            for ws in combinations(domain,n):
                words=dict.fromkeys(ws,1)
                stats['unit_corpora']+=1
                supports=defaultdict(set)
                for w in ws:
                    for t in [w[:2],w[1:]]: supports[t].add(w)
                big=[s for s in supports.values() if len(s)>=3]
                ok=all(len(s)==3 for s in big) and len(set().union(*big))==3*len(big)
                stats['eligible_corpora']+=ok
                for k in range(n+1):
                    exact=coverage(words,k)
                    v=exact['score']
                    stats['unit_checks']+=1
                    stats['unit_plans']+=exact['examined']
                    require((v>2*k)==(bool(big) and 1<=k<=n-2),'onset')
                    predicted=2*k+min(k,len(big),(n-k)//2)
                    if ok:
                        stats['curve_checks']+=1
                        require(predicted==v,'curve')
                    elif predicted!=v:
                        kind='overlap' if all(len(s)==3 for s in big) else 'four'
                        stats['extrapolation_errors']+=1
                        out.setdefault(kind,dict(words=ws,k=k,exact=exact,predicted=predicted))
    cfg=json.load(open('shared/onset.json'))
    rng=random.Random(cfg['weighted_seed'])
    domain=list(product(range(4),repeat=3))
    for _ in range(cfg['weighted_corpora']):
        words={t:rng.randint(1,12) for t in rng.sample(domain,cfg['weighted_words'])}
        for k in cfg['weighted_budgets']:
            v,r=residual(words,k)
            exact=coverage(words,k)
            stats['weighted_plans']+=exact['examined']
            stats['weighted_checks']+=1
            stats['weighted_shared_max']=max(stats['weighted_shared_max'],r)
            require(v==exact['score'],'weighted')
    return dict(stats=stats,outside=out)


if __name__=='__main__':
    if sys.argv[1]=='check': print(json.dumps(check()))
    else:
        runner=Run(sys.argv[1])
        result=json.loads(runner.call('enumerate',sys.executable,'-B','-m','shared.exchange','check',timeout=240))
        save(runner.d/'result.json',result)
        print(result)
