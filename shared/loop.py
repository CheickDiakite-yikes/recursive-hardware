"""One exploratory lineage. Drive the same guest over its own measured repetitions."""
from collections import defaultdict,Counter
from itertools import combinations,product
from pathlib import Path
import json,random,sys,struct
from bootstrap.isa import BASES,oracle,chain,unit,move,rd,target,validate,decode
from bootstrap.units import evaluate
from .stage import stage
from frontier.study import hw
from tools.record import Run,save,sha,require
from .chip import WORDS,triple,keys,execute,read_guest
from .solver import value,coverage,vocabulary


def compile_loop(r,i):
    args=['zig','cc','-target','riscv32-freestanding','-mcpu=generic_rv32','-mabi=ilp32',
          '-ffreestanding','-nostdlib','-fno-stack-protector','-fno-unroll-loops','-O3',
          '-mno-relax','-fomit-frame-pointer','-g0','-fno-jump-tables','-DPOLICY='+str(i)]
    r.call('compile',*args,'-Wl,-T,src/link.ld','src/start.S','shared/loop.c','-o',r.d/'guest.elf')
    r.call('extract','python3','-B','tools/flat.py',r.d/'guest.elf',r.d/'guest.bin')
    return read_guest((r.d/'guest.bin').read_bytes())


def packed(words):
    require(0<len(words)<=15 and all(len(t) in (2,3) and max(t)<1024 and min(t)>=0
            and 0<n<2**24 for t,n in words.items()),'input domain')
    return [triple(w)+(1<<31 if len(w)==2 else 0) for w in words],list(words.values())


def tasks():
    yield 'strict',WORDS
    yield 'mirror',{w[::-1]:n for w,n in WORDS.items()}
    for seed in range(2301,2313):
        rng=random.Random(seed)
        yield str(seed),{w:rng.randint(1,12) for w in rng.sample(list(product(range(1,6),repeat=3)),15)}


def verify_choice(arm,words,cert=False):
    ev=arm['events']
    if cert:
        require(ev[-2] in ([4,0],[4,1]),'certificate flag')
        arm['certified']=bool(ev[-2][1])
        ev=ev[:-2]+ev[-1:]
    types=vocabulary(words,'flat')
    keys={triple(t)+(1<<30 if len(t)==3 else 0):t for t in types}
    expect=coverage(words,3)
    emitted=ev[-7:-1]
    require([i for i,x in emitted]==[3,4]*3 and [7,expect['score']]==ev[-1],'score')
    S=[]
    score=0
    for j in range(0,6,2):
        t=keys[emitted[j][1]]
        require(t not in S,'duplicates')
        S.append(t)
        score+=emitted[j+1][1]
        require(score==value(words,set(S)),'wrong marginal')
    require(score==expect['score'],'wrong final')
    if not arm.get('certified'):
        require(S==list(expect['plan']),'plan mismatch')
        if len(words)<15:
            require(ev[1:-7]==[[4,value(words,set(z))] for z in combinations(types,3)],'trace')
    else:
        p=max(value(words,{t}) for t in types if len(t)==2)
        q=max([0]+[n for w,n in words.items() if len(w)==3])
        require(max(2*p+2*q,6*q)<=sum(words.values())==score,'bad certificate')
    return S


def build_base(r):
    exe,rec=hw(r,[])
    codes=[compile_loop(Run(r.d/str(i)),i) for i in range(3)]
    pair=execute(Run(r.d/'prof'),exe,codes[:2],*packed(WORDS))
    for arm in pair['arms']: verify_choice(arm,WORDS)
    rec.update(profile=pair,codes=codes)
    return rec
