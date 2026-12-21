"""Test installed operations across every selector firmware without learning new hardware."""
import json,random,sys,struct,zipfile
from collections import defaultdict
from itertools import product
from pathlib import Path
from bootstrap.experiment import build
from bootstrap.isa import read_guest,oracle,unit,rd,target,move,validate,BASES
from tools.record import Run,save,sha,require
from .stage import stage
from .export import ARCHIVE
from .feedback import unroll,check_hits
from .loop import tasks,packed
from .chip import execute,triple
from .solver import coverage,vocabulary,value

BIN={**{name:f'h1/base/try0/{name}' for name in ['greedy','prefix','suffix','exact']},
     **{name:f'closed/base/try0/{i}' for i,name in enumerate(['search','lookup','certificate'])},
     'residual':'engine/compiler/try0',
     **{name:f'prune/compiler/try0/{i}' for i,name in enumerate(['bound','support','weighted','price'])}}


def panel():
    yield from list(tasks())[:2]
    for q in [3,5,8,16]:
        for i in [0,1]:
            rng=random.Random(990000+100*q+i)
            ws=rng.sample(list(product(range(1,q+1),repeat=3)),15)
            yield f'q{q}i{i}',{t:(rng.randint(1,12) if i else 1) for t in ws}


def map_code(code,units):
    hits=[]
    for site,_ in oracle(code,[1]*len(code),0):
        u=unit(code,site)
        for idx,d in enumerate(units):
            if u['expr']==d['expr']:
                i,n=divmod(site,256)
                hits.append((-n,i,idx,u))
    used=set()
    substitutions={}
    gone=set()
    links=[]
    for neg,i,idx,u in sorted(hits):
        span=set(range(i,i-neg))
        if span&used:continue
        used|=span
        gone.update(span-{i})
        x,y=u['regs']
        substitutions[i]=(idx<<25)|(y<<20)|(x<<15)|(rd(code[i])<<7)|43
        links.append((idx,i,-neg))
    remap={i:j for j,i in enumerate(i for i in range(len(code)) if i not in gone)}
    path=[]
    for i in remap:
        w=substitutions.get(i,code[i])
        dest=target(i,w)
        path.append(w if dest is None else move(w,remap[dest]-remap[i]))
    validate(path,len(units))
    return path,[(idx,i,n,remap[i]) for idx,i,n in links],len(hits)-len(links)


def check_output(label,e,ws):
    keys={triple(t)+(1<<30 if len(t)==3 else 0):t for t in vocabulary(ws,'flat')}
    score=0
    S=set()
    require([i for i,_ in e[:7]]==[2,3,4,3,4,3,4],'format')
    for j in [1,3,5]:
        S.add(keys[e[j][1]])
        score+=e[j+1][1]
        if label in ('prefix','suffix'):
            # Those two programs restrict both choice and placement to their own orientation.
            want=sum(n for w,n in ws.items() if (w[:2] if label=='prefix' else w[1:]) in S)
        else:want=value(ws,S)
        require(score==want,'marginal')
    require(len(S)==3 and e[-1]==[7,score],'result')
    if label not in ('prefix','suffix','greedy'):
        require(score==coverage(ws,3)['score'],'not optimal')
    return score


def summary(label,code,path,units,links,rec,ws):
    a,b=rec['arms']
    require(not a['custom'] and a['events']==b['events'],'semantic mismatch')
    score=check_output(label,a['events'],ws)
    hits=[0]*len(units)
    retired=0
    for idx,i,n,j in links:
        require(unit(code,(i<<8)+n)['expr']==units[idx]['expr'],'alias')
        f=b['profile'][j]
        require(a['profile'][i:i+n]==[f]*n,'missed location')
        hits[idx]+=f
        retired+=(n-1)*f
    require(hits==b['hits'] and retired==a['retired']-b['retired'],'retirement')
    if not links:require(code==path and a==b,'sham')
    return [a['cycles'],b['cycles'],*hits,score]


def test_program(r,exe,code,units,label):
    path,links,skipped=map_code(code,units)
    results={}
    for name,ws in panel():
        sub=Run(r.d/name)
        rec=execute(sub,exe,[code,path],*packed(ws),limit=50000000)
        for j,c in enumerate((code,path)):check_hits(sub,j,c,units,rec['arms'][j])
        if name=='strict':
            try:
                words,types=unroll(code,rec['arms'][0]['profile'],0)
                packed(words)
                require(len(types)>=3,'not enough types')
                representable=[len(words),len(types)]
            except (KeyError,ValueError) as err:
                representable=str(err)
        results[name]=summary(label,code,path,units,links,rec,ws)
        results[name].append(rec['checkpoint'])
    return dict(links=links,skipped=skipped,representable=representable,rows=results)


def aggregate(rows):
    trials=[x for k,x in rows.items() if k.startswith('q')]
    require(len(trials)==8 and len(rows)==10,'panel size')
    a,b,h0,h1=[sum(x[i] for x in trials) for i in range(4)]
    return dict(before=a,after=b,hits=[h0,h1],improvement=1-b/a,passes=100*b<=99*a,
                wins=sum(x[0]>x[1] for x in trials),losses=sum(x[0]<x[1] for x in trials))


def run(root):
    root=Path(root)
    require(sha(ARCHIVE)==ARCHIVE.with_suffix('.sha256').read_text().split()[0],'archive')
    with zipfile.ZipFile(ARCHIVE) as z:
        units=json.loads(z.read('closed/child/complete.json'))['units']
        codes={k:read_guest(z.read(f'{p}/guest.bin')) for k,p in BIN.items()}
    src={str(f):sha(f) for f in [ARCHIVE,Path('bootstrap/sim.cpp'),Path('rtl/system.v'),
                Path('vendor/picorv32.v'),*map(Path,['shared/'+p+'.py' for p in
                ('stage','transfer','feedback','solver','chip','loop')])]}
    def setup(r):
        build(r,units)
        with zipfile.ZipFile(ARCHIVE) as z:
            require((r.d/'extension.v').read_bytes()==z.read('closed/child/try0/extension.v'),'core changed')
        return dict(units=units)
    init=stage(root,'core',setup,src)
    exe=root/'core'/init['attempt']/'obj/Vsystem'
    out={}
    for label,code in codes.items():
        v=stage(root,label,lambda r:test_program(r,exe,code,units,label),src)
        out[label]={**aggregate(v['rows']),**{k:v[k] for k in ['links','skipped','representable','rows']}}
        print(label,v['representable'],out[label]['hits'],out[label]['improvement'],flush=True)
    save(root/'transfer.json',out)


if __name__=='__main__':run(sys.argv[1])
