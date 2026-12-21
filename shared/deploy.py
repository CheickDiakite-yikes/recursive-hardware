"""Run implementations on each physical configuration and verify every custom use."""
import json
import struct
from pathlib import Path
import sys
from tools.record import Run,save,require,sha
from bootstrap.isa import BASES,unit,move,validate,MASK
from .stage import stage
from frontier.study import hw
from .chip import CFG,WORDS,keys,base,execute,fit,LIMITS
from .solver import parse

SEEDS=(0xabcdef98,0x7fffffd2,0)


def imm(dst,src,fn,k):
    require(-2048<=k<2048,'imm')
    return ((k&4095)<<20)|(src<<15)|(fn<<12)|(dst<<7)|19


def primitive(s):
    return imm(5,5,4,37*s) if s else imm(5,5,0,125)


def alu(x,token):
    for s in token:
        x=(x^(37*s)) if s else (x+125)&MASK
    return x


def units_for(plan):
    return [unit([primitive(s) for s in t],len(t)) for t in plan]


def program(plan,unroll):
    path=[(3<<12)|(6<<7)|55, (16<<20)|(6<<15)|(2<<12)|(5<<7)|3] # lui x6,3 / lw x5,16(x6)
    visits=[(0,path[0]),(1,path[1])]
    def op(t):
        return primitive(t[0]) if len(t)==1 else (plan.index(t)<<25)|(5<<15)|(5<<7)|43
    def place(w):
        visits.append((len(path),w))
        path.append(w)
    stream=[]
    for w,n in WORDS.items():
        body=[op(t) for t in parse(w,set(plan))[1]]
        if unroll:
            for inst in body*n:
                if inst&0x707f==0x4013 and stream and stream[-1]&0x707f==0x4013:
                    rhs=(stream.pop()^inst)>>20
                    if rhs: stream.append(imm(5,5,4,rhs))
                else: stream.append(inst)
        else:
            place(imm(8,0,0,n))
            body+=[imm(8,8,0,-1)]
            body+=[move((8<<15)|(1<<12)|99,-len(body))]
            visits+=list(enumerate(body,len(path)))*n
            path+=body
    for inst in stream: place(inst)
    # The monitor observes the final store before retirement.
    path.append((5<<20)|(10<<15)|(2<<12)|(28<<7)|35)
    validate(path,len(plan))
    return path,visits


def verify(arm,log,idx,program,plan,x):
    path,visits=program
    pc=[0]*len(path)
    want=[]
    for pos,w in visits:
        pc[pos]+=1
        if w&127==43:
            nxt=alu(x,plan[w>>25])
            want.append((BASES[idx]+4*pos,w,x,0,nxt))
            x=nxt
        elif w&127==19 and (w>>7)&31==5:
            x=(x^(w>>20)) if w>>12&7 else (x+(w>>20))&MASK
    require(pc==arm['profile'],'workload retired-PC mismatch')
    require(arm['events']==[[2,0],[7,x]],'output')
    ops=list(struct.iter_unpack('<7I',log))
    require(all(0<=a<b<arm['cycles'] for a,b,*_ in ops) and [o[2:] for o in ops]==want,'operation log')
    return x


def deploy(r,plan):
    exe,rec=hw(r,units_for(plan))
    pairs=[]
    for unroll in (False,True):
        paths=[program(S,unroll) for S in ([],plan)]
        for seed in SEEDS:
            sub=Run(r.d/f'p{len(pairs)}')
            pair=execute(sub,exe,[x[0] for x in paths],[seed],[0])
            gold=seed
            for w,n in WORDS.items():
                for _ in range(n): gold=alu(gold,w)
            for i,arm in enumerate(pair['arms']):
                require(verify(arm,(sub.d/f'ops{i}.bin').read_bytes(),i,paths[i],plan,seed)==gold,'gold')
            pair.update(seed=seed,unroll=unroll)
            pairs.append(pair)
    rec.update(plan=plan,pairs=pairs)
    return rec


def run(root):
    require(CFG['limits']==LIMITS and CFG['freq_mhz']==25 and CFG['seeds']==[7,19,41],'contract')
    root=Path(root)
    sources=dict(**keys(),chip=sha('shared/chip.py'))
    data=stage(root,'base',base,sources)
    sources.update(deploy=sha('shared/deploy.py'),base=sha(root/'base/complete.json'))
    out={'selection':data['selection'],'routes':{'base':data['routes']}}
    for name in ['greedy','exact']:
        plan=list(map(tuple,data['selection'][name]['plan']))
        z=stage(root,name,lambda r:deploy(r,plan),sources)
        require(z['eligible']==fit(z['routes']) and z['plan'] and list(map(tuple,z['plan']))==plan,'plan')
        out['routes'][name]=z['routes']
        rows=[]
        for p in z['pairs']:
            a,b=p['arms']
            if not p['unroll']: require(a['retired']-b['retired']==b['custom']==data['selection'][name]['events'][-1][1],'forecast')
            rows.append([p['seed'],p['unroll'],a['cycles'],b['cycles'],a['retired'],b['retired'],b['custom'],
                         a['code_words'],b['code_words'],b['events'][-1][1]])
        out[name]=rows
        print(name,rows[0],rows[3],flush=True)
    save(root/'results.json',out)


if __name__=='__main__':run(sys.argv[1])
