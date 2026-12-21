"""Offline causal diagnostics on a deliberate state fault. No fault run enters speed comparisons."""
import sys,json
from pathlib import Path
from tools.record import sha,require
from shared.stage import stage
from .archive import Evidence
from .study import ROOT,lock
from .twins import worlds,N
from .tasks import ram,encode,candidate,IDENTITY,roll
from .inspect import parse,digest,check,transactions
from .audit import ledger

HOOK=r"""
                if(g==3 && !injected && (fault==2 ? e==4 : e==3)){
                    auto& slots=s.rootp->system__DOT__unit0__DOT__slots;
                    fprintf(stderr,"%u %u %u %u",fault,count,custom,v);
                    for(unsigned j=0;j<4;j++){
                        slots[12+j]=slots[(fault ? 8 : 12)+j];
                        fprintf(stderr," %u",slots[12+j]);
                    }
                    fprintf(stderr,"\n");
                    injected=true;
                }
"""
MODES=[(8,0),(8,1),(8,2),(10,1),(10,2)]


def instrument(r,e):
    source=Path('unseen/sim.cpp').read_text()
    src=source.replace('#include "Vsystem.h"','#include "Vsystem.h"\n#include "Vsystem___024root.h"')
    src=src.replace('need(argc==7','need(argc==8').replace('    Vsystem s;','    Vsystem s; bool injected=false; U fault=atoi(argv[7]);')
    src=src.replace('                tick();count++;',HOOK+'                tick();count++;')
    require(src.count(HOOK)==1,'patch location')
    (r.d/'trace.cpp').write_text(src)
    (r.d/'system.v').write_bytes(e.read('home/binary/try0/system.v'))
    r.call('instrument','verilator','--cc','--exe','--build','--savable','-j','1','-DRISCV_FORMAL',
           '-Wno-fatal','--top-module','system','--Mdir',r.d/'obj',r.d/'system.v','unseen/extension.v',
           'vendor/picorv32.v',r.d/'trace.cpp',timeout=180)
    return dict(source=sha(r.d/'trace.cpp'))


def perform(r,exe,fw,task):
    image=r.d/'image.bin'
    image.write_bytes(ram(fw,task))
    for v,m in MODES:
        name=f'v{v}f{m}'
        d=r.d/name
        d.mkdir()
        r.call(name,exe,image,d,v,400000,task['seed']&0xffffffff,0,m,timeout=45)
    return dict(count=len(MODES))


def run(root):
    cfg=lock()
    e=Evidence()
    fw=e.read('home/binary/try0/guest.bin')
    require(digest(fw)==cfg['firmware'],'fw')
    inputs=dict(fault=sha('unseen/fault.py'),twins=sha('unseen/twins.py'),fw=digest(fw))
    build=stage(root,'instrument',lambda r:instrument(r,e),inputs)
    exe=root/'instrument'/build['attempt']/'obj/Vsystem'
    for i in range(N):
        for label,task in worlds(i):
            name=f'{label}-{i:02d}'
            stage(root,name,lambda r:perform(r,exe,fw,task),dict(inputs,name=name,exe=sha(exe)))
        print(i,flush=True)


def audit(read):
    cfg=lock()
    ref=Evidence(ROOT/'twins.zip')
    fw=Evidence().read('home/binary/try0/guest.bin')
    require(digest(fw)==cfg['firmware'],'fw')
    results={}
    for i in range(N):
        for label,task in worlds(i):
            name=f'{label}-{i:02d}'
            base='twins/'+name+'/try0/'
            record=json.loads(read(name+'/complete.json'))
            path=name+'/'+record['attempt']+'/'
            require(read(path+'image.bin')==ram(fw,task),'input image')
            j=task['jobs'][3]
            maps=[IDENTITY]+[job['reference'] for job in task['jobs'][:3]]
            broken=maps[:3]+[maps[2]]
            if label=='last':
                # The (2,3) and (3,2) proposals now use 2 twice, a normally
                # illegal combination. Explicitly check these too.
                require(all(candidate(broken,j['prim'],k)!=j['reference'] for k in j['order']),'surviving target')
            for v,m in MODES:
                tag=f'v{v}f{m}'
                clean=ref.read(base+f'run{v}.out')
                out=read(path+tag+'.out')
                def raw(f):return read(path+tag+'/'+f)
                marker,when,num,val,*words=map(int,read(path+tag+'.err').split())
                original=parse(clean.decode())[1][3,7]['events']
                point=original[int(m==2)]
                require([marker,when,num,val]==[m,point[2],point[4],point[1]],'hook timing')
                if v==8:require(tuple(words)==encode(task['jobs'][1 if m else 2]['reference']),'wrong physical rows')
                b,log,end=parse(out.decode())
                for g in range(3):
                    f=f'g{g}m{(1<<g)-1}.bin'
                    require(raw(f)==ref.read(base+str(v)+'/'+f) and log[g,2**g-1]==parse(clean.decode())[1][g,2**g-1],'prefix')
                tx=raw('g3m7.bin')
                same=out==clean and tx==ref.read(base+str(v)+'/g3m7.bin')
                if v==10 or m==0 or (label=='skip' and m==2):
                    require(same,'sham, independent or data control changed')
                    check(task,fw,v,out.decode(),raw,cfg['cycles'],False)
                    status='unchanged'
                else:
                    require(not same,'fault did not change trace')
                    rec=log[3,7]
                    require(tx[:28*num]==ref.read(base+'8/g3m7.bin')[:28*num],'fault prefix')
                    init=[None]*4+sum([list(encode(job['reference'])) for job in task['jobs'][:3]],[])
                    slots=transactions(tx[:28*num],fw,init,7,v,0,num,num)[0]
                    slots[12:16]=words
                    transactions(tx[28*num:],fw,slots,7,v,0,len(tx)//28-num,rec['meta'][3]-num)
                    events=rec['events']
                    observed=[]
                    for pos,k in enumerate(j['order']):
                        fn=candidate(maps if m==2 and pos==0 else broken,j['prim'],k)
                        for index,w in enumerate(j['examples']):
                            x=roll(fn,w,6)
                            if x!=w>>15:
                                observed.append((k<<16)+(x<<8)+index)
                                break
                        else:
                            observed.append((k<<16)+12)
                            break
                    emitted=next((t[2] for t in events if t[0]==3 and t[1]>>28==11),float('inf'))
                    require(observed==[t[1] for t in events if t[0]==4 and t[2]<emitted and t[1]<1<<31],'fault trials')
                    if label=='last':
                        if end[0]==2:
                            differences=sum(x!=y for a,b in zip(fn,j['reference']) for x,y in zip(a,b))
                            require((i,k,len(observed),differences)==(29,70,8,28),'failed verification witness')
                        require(end[0] in (1,2) and events[-1][:2]==[7,end[0]],'unexpected success')
                        status='no_match' if end[0]==1 else 'failed_check'
                    else:
                        require(m==1 and end[0]==0,'guest result')
                        emit=next(k for k,t in enumerate(events) if t[:2]==[3,0xb0000000+44])
                        expected=[0x80000000|w for w in encode(task['jobs'][3]['reference'])]
                        require([t[1] for t in events[emit-4:emit]]==expected,'wrong emitted function')
                        require([t[1] for t in events[emit:] if t[0]==4]==[t[1] for t in original if t[0]==4 and t[2]>original[7][2]],'service')
                        try:check(task,fw,v,out.decode(),raw,cfg['cycles'],False)
                        except ValueError as err:require(str(err)=='phase or winner','wrong rejection')
                        else:raise ValueError('silent wrong attribution')
                        status='wrong_id_correct_outputs'
                key=f'{label}/{tag}/{status}'
                results[key]=results.get(key,0)+1
    return results


if __name__=='__main__':
    if sys.argv[1:2]==['run']:
        run(Path(sys.argv[2]))
    elif sys.argv[1:2]==['live']:
        require(audit(lambda p:(Path(sys.argv[2])/p).read_bytes())==json.loads((ROOT/'fault.json').read_text())['results'],'live results')
    else:
        e=Evidence(ROOT/'fault.zip')
        data=dict(results=audit(lambda p:e.read('fault/'+p)),host=ledger(e)['groups']['fault'])
        dest=ROOT/'fault.json'
        if '--write' in sys.argv:dest.write_text(json.dumps(data,sort_keys=True,indent=2)+'\n')
        else:require(json.loads(dest.read_text())==data,'archived diagnostics')
        print(data)
