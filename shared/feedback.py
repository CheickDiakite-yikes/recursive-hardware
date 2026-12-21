"""Full search on the original and activated selector, with register-aware remapping."""
from collections import Counter,defaultdict
from pathlib import Path
import json,sys,struct
from bootstrap.isa import BASES,oracle,chain,unit,move,rd,target,validate,decode
from bootstrap.units import evaluate
from .stage import stage
from frontier.study import hw
from tools.record import Run,save,sha,require
from .chip import WORDS,keys,execute
from .solver import value,vocabulary
from .loop import build_base,packed,tasks,verify_choice


def unroll(code,profile,nunits):
    # A straight-line interval is eligible only if all operations are ordinary ALU.
    # Use exact bit-level canonical functions as an independent alias check.
    eligible={}
    for site,_ in oracle(code,profile,nunits):
        i,n=divmod(site,256)
        if all(w&127!=43 for w in code[i:i+n]):
            require(len(set(profile[i:i+n]))==1,'variable execution')
            eligible[i,n]=unit(code,site)
    covered=set()
    words=Counter()
    by_token=defaultdict(list)
    names={}
    for (i,n),u in sorted(eligible.items(),key=lambda z:(z[0][0],-z[0][1])):
        if (i,n) in covered: continue
        require(all(set(range(i,i+n)).isdisjoint(range(j,j+m)) for j,m in covered),'overlap')
        symbols=[]
        for j,w in enumerate(code[i:i+n]):
            # Chain shape is checked again for every candidate below. Distinguish
            # acc+external, external+acc and immediate updates without register IDs.
            name,x,y=decode(w)
            if y is None:
                k=(name,'imm',w>>20)
            else:
                require(j and (x==rd(w))!=(y==rd(w)),'unsupported operand pattern')
                k=(name,'lhs' if x==rd(w) else 'rhs')
            symbols.append(names.setdefault(k,len(names)+1))
        words[tuple(symbols)]+=profile[i]
        for j,b in [(0,n)]+([(0,2),(1,2)] if n==3 else []):
            t=tuple(symbols[j:j+b])
            by_token[t].append(eligible[i+j,b])
            covered.add((i+j,b))
    require(set(eligible)==covered and set(by_token)==set(vocabulary(words,'flat')),'candidate sites')
    exprs=set()
    for t,group in by_token.items():
        exprs.add(json.dumps(group[0]['expr']))
        require(all(g['expr']==group[0]['expr'] for g in group),'alias collision')
        require(sum((len(t)-1)*profile[g['site']>>8] for g in group)==value(words,{t}),'lost uses')
    require(len(exprs)==len(by_token),'split aliases')
    return words,by_token


def patch(code,group,index):
    replacements={}
    drop=set()
    for u in group:
        i,n=divmod(u['site'],256)
        require(u['words']==code[i:i+n] and u['expr']==group[0]['expr'],'binding')
        x,y=u['regs']
        replacements[i]=(index<<25)|(y<<20)|(x<<15)|(rd(code[i])<<7)|43
        drop.update(range(i+1,i+n))
    require(not (drop&set(replacements)),'overlap')
    new={i:j for j,i in enumerate(i for i in range(len(code)) if i not in drop)}
    result=[]
    for i in new:
        w=replacements.get(i,code[i])
        to=target(i,w)
        result.append(w if to is None else move(w,new[to]-new[i]))
    validate(result,index+1)
    return result


def check_hits(r,i,path,units,arm):
    ops=list(struct.iter_unpack('<7I',(r.d/f'ops{i}.bin').read_bytes()))
    hit=Counter()
    for start,stop,pc,w,x,y,z in ops:
        j=(pc-BASES[i])//4
        require(pc%4==0 and 0<=j<len(path) and path[j]==w and start<stop<arm['cycles'],'pc')
        require(evaluate(units[w>>25]['expr'],x,y,units)==z,'bad result')
        hit[w>>25]+=1
    arm['hits']=[hit[idx] for idx in range(len(units))]
    require(sum(arm['hits'])==arm['custom'],'custom count')


def pair(r,exe,paths,units,words):
    record=execute(r,exe,paths,*packed(words),limit=40000000)
    a,b=record['arms']
    require(a['events']==b['events'],'changed trace')
    plan=verify_choice(b,words)
    for i,arm in enumerate((a,b)):
        check_hits(r,i,paths[i],units,arm)
        raw=[list(map(int,l.split()[1:])) for l in (r.d/f'arm{i}.out').read_text().splitlines()
             if l.startswith('E ')]
        arm['first_proposal']=next(x[2:] for x in raw if x[0]==3)
        arm['first_score']=raw[1][2:]
        arm['scoring_ops']=raw[-8][-1] if len(words)<15 else None
    return record,plan


def select(r,exe,paths,units,profile):
    words,types=unroll(paths[1],profile,len(units))
    require(len(words)<15 and len(types)>=3,'self profile')
    rec,plan=pair(r,exe,paths,units,words)
    a,b=rec['arms']
    if units:
        require(not a['custom'] and all(b['hits']) and b['scoring_ops']>0,'no activation during scoring')
    else: require(a==b,'sham')
    ranked=sorted(plan,key=lambda t:-value(words,{t}))
    group=types[ranked[0]]
    return dict(words=list(words.items()),types=list(types.items()),plan=plan,ranked=ranked,
                chosen=group,after=patch(paths[1],group,len(units)),search=rec,
                candidates=len(types),score=value(words,{ranked[0]}))


def driver(r,exe,code,profile):
    return select(r,exe,[code,code],[],profile)


def install(r,original,parent,prior,group):
    units=prior+[group[0]]
    code=patch(parent,group,len(prior))
    exe,rec=hw(r,units)
    tests={}
    for label,words in list(tasks())[:2]:
        tests[label],_=pair(Run(r.d/label),exe,[parent,code],units,words)
        a,b=tests[label]['arms']
        require(all(b['hits']) and a['hits'][-1]==0 and a['retired']-b['retired']==b['hits'][-1]*
                (len(group[0]['words'])-1),'deployment attribution')
    rec.update(tests=tests,code=code)
    if len(units)==1:
        rec['next']=select(Run(r.d/'search'),exe,[original,code],units,tests['strict']['arms'][1]['profile'])
    return rec


def setup(root):
    root=Path(root)
    skey=dict(**keys(),guest=sha('shared/loop.c'),loop=sha('shared/loop.py'))
    s=stage(root,'base',build_base,skey)
    skey.update(feedback=sha('shared/feedback.py'),base=sha(root/'base/complete.json'))
    original=s['codes'][0]
    exe=root/'base'/s['attempt']/'obj/Vsystem'
    first=stage(root,'first',lambda r:driver(r,exe,original,s['profile']['arms'][0]['profile']),skey)
    print('first',first['candidates'],first['score'],first['chosen'][0]['expr'],flush=True)
    skey.update(first=sha(root/'first/complete.json'))
    one=stage(root,'parent',lambda r:install(r,original,original,[],first['chosen']),skey)
    sec=one['next']
    print('second',sec['candidates'],sec['score'],sec['chosen'][0]['expr'],
          [(a['cycles'],a['custom']) for a in sec['search']['arms']],flush=True)
    skey.update(parent=sha(root/'parent/complete.json'))
    two=stage(root,'child',lambda r:install(r,original,one['code'],one['units'],sec['chosen']),skey)
    same=all(next(group for t,group in first['types'] if t==tok)[0]['expr']==two['units'][i]['expr']
             for i,tok in enumerate(first['ranked'][:2]))
    result=dict(same_plan=same,eligible=all(x['eligible'] for x in (s,one,two)),
                qualified=all(b['cycles']*100<=a['cycles']*99 for a,b in
                              [p['arms'] for p in two['tests'].values()]))
    print(result,flush=True)
    save(root/'loop.json',result)
    return s,one,two


if __name__=='__main__':setup(sys.argv[1])
