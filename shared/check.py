"""Small exact enumerations and literal four-operation greedy, all integer arithmetic."""
import hashlib
import json
import random
import sys
from collections import Counter
from fractions import Fraction as F
from itertools import product,combinations
from pathlib import Path
from tools.record import Run,require,save,sha
from .solver import (brute,coverage,feasible,greedy,irrevocable,strict,tight,
                     value,vocabulary,parse,sites)


def short():
    config=json.loads(Path('shared/config.json').read_text())
    out={}
    for k in [1,2,3,4,3]:
        pilot=len(out)==4
        words=strict(config) if pilot else tight(k)
        best=coverage(words,k)
        if pilot or k<=3:
            check=brute(words,k)
            require(best['score']==check['score'],'cut sets disagree')
        score,trace=greedy(words,k)
        committed,steps=irrevocable(words,k)
        if pilot:
            require(score==committed==75 and best['score']==102 and best['ties']==1 and
                    all(t['ties']==1 for t in trace),'strict')
            rev=greedy(dict(reversed(list(words.items()))),k)
            require([x['chosen'] for x in trace]==[x['chosen'] for x in rev[1]],'tie')
        S=set()
        worst=[]
        for j in range(k):
            a=(0,k+1+j) if k>1 else next(iter(words))
            cand={t:value(words,S|{t}) for t in vocabulary(words,'flat') if t not in S}
            require(cand[a]==max(cand.values()),'nonmaximal column')
            worst.append((a,cand[a],list(cand.values()).count(cand[a])))
            S.add(a)
        ratio=F(value(words,S),best['score'])
        if not pilot: require(ratio==1-(1-F(1,k))**k,'sharpness')
        out['strict' if pilot else str(k)]=dict(opt=best,default=score,columns=worst,
            irrevocable=committed,ratio=str(ratio),steps=steps,trace=trace if pilot else None,
            words=list(words.items()))
    return out


def census():
    rng=random.Random(20261221)
    allwords=[w for n in (2,3,4) for w in product(range(2),repeat=n)]
    # All 1- and 2-word binary corpora with unit weights and 100 unequal samples.
    corpora=[dict.fromkeys(ws,1) for b in [1,2] for ws in combinations(allwords,b)]
    corpora.extend({w:rng.randint(1,19) for w in rng.sample(allwords,4)} for _ in range(100))
    c=Counter()
    worst={}
    witnesses={}
    for words in corpora:
        k=3
        x={mode:brute(words,k,mode) for mode in ('direct','tree','flat')}
        u=x['tree']['score']
        require(x['direct']['score']>=u>=x['flat']['score'],'grammar inclusion')
        c['nesting_wins']+=u>x['flat']['score']
        c['direct_wins']+=u<x['direct']['score']
        a,steps=irrevocable(words,k)
        for mode in ('direct','tree','flat'):
            d=x[mode]
            c['plans']+=d['legal']
            s,tr=greedy(words,k,mode)
            require(s<=d['score'],'brute failure')
            ratio=F(s,d['score'])
            if ratio<worst.get(mode,2):
                worst[mode]=ratio
                witnesses[mode]=[list(words.items()),d,tr]
            z=0
            for t in tr:
                require(d['score']<=2*z+k*t['gain'],'four-step inequality')
                z+=t['gain']
                c['inequalities']+=1
            if mode=='tree':
                c['partial_lost']+=s<a
                c['partial_won']+=s>a
                for name,flag in [('loss',s<a),('win',s>a),('nest',u>x['flat']['score'])]:
                    if flag: witnesses.setdefault(name,[list(words.items()),d,s,a,steps,tr])
    return dict(corpora=len(corpora),counts=c,worst={m:str(v) for m,v in worst.items()},cases=witnesses)


def weights(r,strict=False):
    p=3*r
    den=r**3 if strict else r
    num=den-(r*r+1 if strict else 1)
    a=[num**h * den**(2*r-h)*(den-num)*r for h in range(2*r)]
    a+=[num**(2*r)*den]*r
    z=sum(a)
    require(len(a)==p and a[-1]<=a[2*r-1] and z>=2*a[0],'weights')
    for h,w in enumerate(a[:2*r]):
        require((r*w>z if strict else r*w==z) and r*w>a[0] and r*r*w>3*a[0],'rival')
        z-=w
    return a


def large(r=10,strict=False):
    """Generate each word. Enumerate every possible placement by token, then update every
    touched word on each insertion. Score all six types afresh at the first step. The
    direct full-word option dominates any blocked hierarchical option, so check it too.
    """
    p=3*r
    a=weights(r,strict)
    gain=Counter()
    inv={}
    mass=0
    for i,j,x,y in product(range(p),range(p),range(r),range(r)):
        w=(x,r+i,r+p+j,r+2*p+y)
        m=a[(j-i)%p]
        mass+=m
        for _,t in sites(w):
            gain[t]+=(len(t)-1)*m
            inv.setdefault(t,[]).append((w,m))
    require(len(inv)==2*p*r+p*p+2*p*p*r+p*p*r*r,'vocabulary')
    outer=[t for t in inv if len(t)==2 and (t[0]<r or t[1]>=r+2*p)]
    require(len(outer)==2*p*r and sum(gain[t] for t in outer)==2*mass,'outer plan')
    trace=[]
    selected=set()
    total=0
    for h in range(2*r):
        for i in range(p):
            t=(r+i,r+p+(i+h)%p)
            best=gain[t]
            # No score shortcut. Check all competitors, including earlier covered triples.
            require(best==max(gain.values()),'failed greedy')
            rival=max(gain[z] for z in outer)
            if strict: require(best>rival,'outer tie')
            trace.append([t,best,rival])
            total+=best
            selected.add(t)
            for w,m in inv[t]:
                # Only this center has been selected on the word. Cross-check the invariant.
                require(parse(w,selected)[0]==1,'unexpected additional placement')
                for _,z in sites(w):
                    if z!=t:
                        new=parse(w,selected|{z})[0]-1
                        gain[z]+=(new-(len(z)-1))*m
            del gain[t]
    ratio=F(total,2*mass)
    require(ratio==F(sum(a[:2*r]),2*sum(a)),'conservation')
    return dict(words=(p*r)**2,types=len(inv),weight=mass,ratio=str(ratio),greedy=total,
                optimal=2*mass,steps=trace)


def curves():
    weighted=[]
    for r in (10,12,16,32,64,128,256,512):
        for perturb in [False,True]:
            a=weights(r,perturb)
            ratio=F(sum(a[:2*r]),2*sum(a))
            weighted.append([r,perturb,6*r*r,float(ratio)])
    p=3
    r=4
    words={(a,10+i,20+j,30+b):1 for i,j,a,b in product(range(p),range(p),range(r),range(r))}
    centers=list(dict.fromkeys(w[1:3] for w in words))
    left=list(dict.fromkeys(w[:2] for w in words))
    right=list(dict.fromkeys(w[2:] for w in words))
    triples=list(dict.fromkeys(w[:3] for w in words))
    table=[]
    for budget in range(2*p*r+1):
        extra=lambda lst:value(words,set(centers+lst))-len(words)
        a=extra(triples[:budget])
        b=extra(left[:budget//2]+right[:budget-budget//2])
        # Enumerate the upper certificate over all integer allocations, including full words.
        bound=max(l*m+r*t+2*(budget-l-m-t) for l in range(min(p*r,budget)+1)
                  for m in range(min(p*r,budget-l)+1) for t in range(budget-l-m+1))
        require(max(a,b)==bound==max(budget*r,budget**2//4),'batch bound')
        table.append([budget,a,b,bound])
    return dict(weighted=weighted,uniform=table)


def run(path):
    folder=Path(path)
    folder.mkdir(exist_ok=True,parents=True)
    for name in ['short','census','curves','large','strict_large']:
        d=folder/name
        key=[sha(Path('shared')/f) for f in ['solver.py','check.py','config.json']]
        if not (d/'ok.json').exists():
            runner=Run(d)
            result=json.loads(runner.call('compute',sys.executable,'-B','-m','shared.check',name,timeout=180))
            save(d/'ok.json',dict(hashes=key,result=result))
        info=json.loads((d/'ok.json').read_text())
        require(info['hashes']==key and info['result']==json.loads((d/'compute.out').read_text()),'cache')
        print(name,sha(d/'ok.json'),json.loads((d/'events.jsonl').read_text())['wall_s'],flush=True)


if __name__=='__main__':
    jobs=dict(short=short,census=census,large=large,strict_large=lambda:large(strict=True),curves=curves)
    if sys.argv[1] in jobs: print(json.dumps(jobs[sys.argv[1]](),sort_keys=True))
    else: run(sys.argv[1])
