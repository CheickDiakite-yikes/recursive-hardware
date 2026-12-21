"""Transfer with explicit register aliasing, then a guest-designed replacement."""
from pathlib import Path
import json,sys,random,struct,zipfile
from itertools import product
from bootstrap.experiment import build,fit
from bootstrap.isa import read_guest,oracle,unit,rd,move,validate,target,BASES
from frontier.study import hw
from tools.record import Run,save,require,sha
from .stage import stage
from .export import ARCHIVE
from .transfer_archive import DATA
from .transfer import BIN,panel,map_code,check_output
from .feedback import check_hits,unroll,pair
from .chip import execute
from .loop import packed
from .solver import value


def canon(expr,bindings):
    if isinstance(expr,str):
        num=bindings['ab'.index(expr)]
        return 'x'+str(num) if num else 0
    if isinstance(expr,int):return expr
    op,x,y=expr
    a,b=canon(x,bindings),canon(y,bindings)
    if op=='add' and repr(a)>repr(b):a,b=b,a
    return op,a,b


def bind(code,units):
    hits=[]
    for site,_ in oracle(code,[1]*len(code),0):
        use=unit(code,site)
        i,n=divmod(site,256)
        want=canon(use['expr'],use['regs'])
        for idx,u in enumerate(units):
            options=sorted(set([0,*use['regs']]))
            for x,y in product(options,repeat=2):
                if canon(u['expr'],[x,y])==want:
                    hits.append((-n,i,idx,x,y))
                    break
    replace={}
    away=set()
    links=[]
    for neg,i,idx,x,y in sorted(hits):
        if not set(range(i,i-neg)).isdisjoint(away|set(replace)):continue
        replace[i]=(idx<<25)|(y<<20)|(x<<15)|(rd(code[i])<<7)|43
        away.update(range(i+1,i-neg))
        links.append([i,-neg,idx,x,y])
    remap={i:j for j,i in enumerate(i for i in range(len(code)) if i not in away)}
    result=[]
    for i in remap:
        w=replace.get(i,code[i])
        dst=target(i,w)
        result.append(w if dst is None else move(w,remap[dst]-remap[i]))
    validate(result,len(units))
    return result,[a+[remap[a[0]]] for a in links]


def new_panel():
    for q in (3,5,8,16):
        for i in range(5):
            rng=random.Random(1010000+100*q+i)
            words=rng.sample(list(product(range(1,q+1),repeat=3)),15)
            yield f'new{q}i{i}',{w:(rng.randint(1,12) if i%2 else 1) for w in words}


def run_test(r,exe,label,units,code,path,links,words):
    data=execute(r,exe,[code,path],*packed(words),limit=50000000)
    a,b=data['arms']
    for j,c in enumerate([code,path]):check_hits(r,j,c,units,data['arms'][j])
    require(a['events']==b['events'] and not a['custom'],'trace')
    score=check_output(label,a['events'],words)
    uses=[0]*len(units)
    ret=0
    for i,n,u,x,y,pos in links:
        f=b['profile'][pos]
        require(a['profile'][i:i+n]==[f]*n,'site count')
        uses[u]+=f
        ret+=(n-1)*f
    require(uses==b['hits'] and ret==a['retired']-b['retired'],'hits')
    return [a['cycles'],b['cycles'],uses,score,data['checkpoint']]


def fixed(shifts):
    # shNadd rs1,rs2 implemented at consecutive PCPI IDs with the fixed destination x5.
    return [unit([(s<<20)|(6<<15)|(1<<12)|(5<<7)|19,
                  (5<<20)|(7<<15)|(5<<7)|51],2) for s in shifts]


def planner(r):
    args=['zig','cc','-target','riscv32-freestanding','-mcpu=generic_rv32','-mabi=ilp32',
          '-ffreestanding','-nostdlib','-fno-stack-protector','-fno-unroll-loops','-O3',
          '-mno-relax','-fomit-frame-pointer','-g0','-fno-jump-tables']
    r.call('compile',*args,'-Wl,-T,src/link.ld','src/start.S','shared/top.c','-o',r.d/'guest.elf')
    r.call('extract','python3','-B','tools/flat.py',r.d/'guest.elf',r.d/'guest.bin')
    return read_guest((r.d/'guest.bin').read_bytes())


def select(r,exe,units,codes,archived):
    profile=[0]*len(codes['support'])
    with zipfile.ZipFile(DATA) as z:
        raw=z.read('transfer2/support/try0/strict/arm0.out').decode()
    for line in raw.splitlines():
        if line.startswith('P '):
            _,pc,n=line.split()
            i=(int(pc)-BASES[0])//4
            if 0<=i<len(profile):profile[i]=int(n)
    words,types=unroll(codes['support'],profile,0)
    require(len(words)==6 and all(len(w)==2 for w in words),'profile changed')
    code=codes['search']
    path,links=bind(code,units)
    result,S=pair(Run(r.d/'search'),exe,[code,path],units,words)
    a,b=result['arms']
    require(a['custom']==0 and all(b['hits']) and len(a['events'])==28,'trace')
    direct=planner(r)
    quick=execute(Run(r.d/'direct'),exe,[code,direct],*packed(words))
    c,d=quick['arms']
    require(c=={k:a[k] for k in c} and d['events']==[a['events'][0]]+a['events'][-7:] and not d['custom'],'static plan')
    plans=sorted(S,key=lambda t:-value(words,{t}))
    return dict(words=list(words.items()),winner=plans,search=result,direct=quick,
                replacement=[types[t][0] for t in plans[:2]])


def test_set(r,exe,units,codes,labels,fresh,old=None):
    results={}
    for label in labels:
        code=codes[label]
        path,links=bind(code,units)
        same=old is not None and path==map_code(code,units)[0]
        rows={}
        for task,ws in list(panel())+(list(new_panel()) if fresh and label=='support' else []):
            if same and task in old[label]['rows']:
                a,b,x,y,z,h=old[label]['rows'][task]
                row=[a,b,[x,y],z,h]
            else:
                row=run_test(Run(r.d/label/task),exe,label,units,code,path,links,ws)
            rows[task]=row
        results[label]=dict(rows=rows,reused=same,links=links)
        oldrows=[v for k,v in rows.items() if k.startswith('q')]
        print(label,'reuse' if same else 'new',sum(x[0]-x[1] for x in oldrows),flush=True)
    return results


def run(root):
    root=Path(root)
    for f in (ARCHIVE,DATA):require(sha(f)==f.with_suffix('.sha256').read_text().split()[0],'archive')
    with zipfile.ZipFile(ARCHIVE) as z:
        codes={k:read_guest(z.read(f'{p}/guest.bin')) for k,p in BIN.items()}
        old=json.loads(z.read('closed/child/complete.json'))
    with zipfile.ZipFile(DATA) as z:transfer=json.loads(z.read('transfer2/transfer.json'))
    src={str(f):sha(f) for f in [ARCHIVE,DATA,Path('bootstrap/sim.cpp'),Path('rtl/system.v'),
        Path('vendor/picorv32.v'),Path('shared/top.c'),*map(Path,['shared/'+p+'.py' for p in
                ('stage','transfer','feedback','solver','chip','loop','migration')])]}
    def inherited(r):
        exe=build(r,old['units'])
        with zipfile.ZipFile(ARCHIVE) as z:
            require((r.d/'extension.v').read_bytes()==z.read('closed/child/try0/extension.v'),'core')
        choice=select(Run(r.d/'select'),exe,old['units'],codes,old)
        matrix=test_set(r,exe,old['units'],codes,BIN,True,transfer)
        return dict(choice=choice,matrix=matrix,units=old['units'],routes=old['routes'],eligible=old['eligible'])
    a=stage(root,'inherited',inherited,src)
    s=a['choice']
    print('Search', [x['cycles'] for x in s['search']['arms']], s['direct']['arms'][1]['cycles'],flush=True)
    out={'inherited':a}
    src.update(parent=sha(root/'inherited/complete.json'))
    for name,units in [('replacement',s['replacement']),('three',fixed([1,2,3])),('four',fixed([1,2,3,4]))]:
        def test(r):
            exe,rec=hw(r,units)
            rec['matrix']=test_set(r,exe,units,codes,['support'],True)
            return rec
        out[name]=stage(root,name,test,src)
    for rec in out.values():
        for k in ['sources','files','attempt']:rec.pop(k,None)
    save(root/'migration.json',out)


if __name__=='__main__':run(sys.argv[1])
