"""One original profile. Compare execution, trajectory and full-depth planning."""
import json
from pathlib import Path
import shutil
import sys
from bootstrap.experiment import (build, compile_guest, fit, fork, route, parse, read_guest,
                                  Run, save, require, sha, image, BASES, source_hashes)
from .plan import (schedule,check_schedule,unit,rewrite,forecast,oracle,collapse,optimal)


def dp_guest(r,k):
    require(k in (3,4),'action budget')
    args=['zig','cc','-target','riscv32-freestanding','-mcpu=generic_rv32','-mabi=ilp32',
          '-ffreestanding','-nostdlib','-fno-stack-protector','-fno-unroll-loops','-O3',
          '-mno-relax','-fomit-frame-pointer','-g0','-fno-jump-tables','-DK='+str(k)]
    r.call('compile',*args,'-Wl,-T,src/link.ld','src/start.S','frontier/solver.c','-o',r.d/'dp.elf')
    r.call('extract','python3','-B','tools/flat.py',r.d/'dp.elf',r.d/'dp.bin')
    return read_guest((r.d/'dp.bin').read_bytes())


def check_dp(log,code,counts,k):
    score,sites=optimal(code,counts,k)[k]
    es=[list(map(int,line.split()[1:])) for line in log.splitlines() if line.startswith('E ')]
    want=[(2,0)]
    for s in sites:
        i,n=divmod(s,256)
        want.extend([(3,s),(4,counts[i]*(n-1))])
    want.append((7,score))
    require([(e,v) for e,v,*_ in es]==want,'guest planning disagreement')
    m,=[list(map(int,line.split()[1:])) for line in log.splitlines() if line.startswith('M ')]
    require(m[0]==m[2]-m[1]==es[-1][2] and m[4:6]==[0,0],'DP measurement')
    return dict(score=score, sites=[v for e,v,*_ in es if e==3], cycles=m[0], retired=m[3])


def compare_dp(r,exe,code,counts,k):
    require(len(code)<=200 and max(counts)<2**27,'profile size')
    planner=dp_guest(r,k)
    im=r.d/'image.bin'
    im.write_bytes(image([code,planner],code,counts))
    state=r.d/'state'
    r.call('boot',exe,state,-1,0,im)
    digest=sha(state)
    for i in (0,1):
        ops=r.d/f'ops{i}.bin'
        log=r.call(f'arm{i}',exe,state,i,5000000,ops)
        require(digest==sha(state) and ops.stat().st_size==0,'static state')
        if i:
            dp=check_dp(log,code,counts,k)
        else:
            first=parse(log,b'',BASES[0],code,[],oracle(code,counts,0))
    return dict(**dp,first=first,checkpoint=digest)


def hw(r,units):
    exe=build(r,units)
    rows=route(r,[7,19,41])
    print('core',r.d,rows[0]['TRELLIS_COMB'],fit(rows),flush=True)
    return exe,dict(units=units[:],routes=rows,eligible=fit(rows))


def stage(root,name,fn,sources):
    folder=root/name
    folder.mkdir(exist_ok=True,parents=True)
    done=folder/'complete.json'
    if done.exists():
        result=json.loads(done.read_text())
        require(result['sources']==sources,'source changed')
        for f,digest in result['files'].items():
            require(sha(folder/f)==digest,'stage modified')
    else:
        require(shutil.disk_usage(root).free>5*1024**3,'disk reserve')
        r=Run(folder/f'try{len(list(folder.glob("try*")))}')
        result=fn(r)
        result['attempt']=r.d.name
        result['sources']=sources
        result['files']={str(p.relative_to(folder)):sha(p) for p in r.d.rglob('*')
                         if p.is_file() and ('obj' not in p.parts or p.name=='Vsystem')}
        save(done,result)
    return result


def setup(r):
    original=compile_guest(r,'-O3')
    code,swaps=schedule(original)
    check_schedule(original,code,swaps)
    exe,rec=hw(r,[])
    rec.update(swaps=swaps,original=original,code=code)
    for label,target in [('original',original),('scheduled',code)]:
        pair=fork(Run(r.d/label),exe,[],[original,code],target,[1]*len(target))
        a,b=pair['arms']['0'],pair['arms']['1']
        require(a==b,'scheduler changed dynamic profile')
        counts=a['profile']
        baseline=compare_dp(Run(r.d/(label+'3')),exe,target,counts,3)
        data=dict(profile=a,dp3=baseline)
        if label=='scheduled':
            data['dp4']=compare_dp(Run(r.d/(label+'4')),exe,target,counts,4)
        rec[label+'_task']=data
        print(label,[(k,v['cycles'],v.get('sites')) for k,v in data.items()],flush=True)
    return rec


def run(root):
    inputs=source_hashes()
    inputs.update({p:sha(p) for p in ['frontier/plan.py','frontier/study.py',
                                      'frontier/solver.c','frontier/plan.json']})
    base=stage(root,'base',setup,inputs)
    initial=base['code']
    data=base['scheduled_task']
    counts=data['profile']['profile']
    profile=counts.copy()
    code=initial
    spans=[(i,i+1) for i in range(len(code))]
    steps=[]
    programs=[]
    units=[]
    score=0
    for g in range(5):
        def active(r):
            if g:
                exe,rec=hw(r,units)
            else:
                exe=root/'base'/base['attempt']/'obj/Vsystem'
                rec=dict(units=[],routes=base['routes'],eligible=base['eligible'])
            rec.update(code=code,weights=counts)
            search=fork(Run(r.d/'search'),exe,units,[initial,code],code,counts)
            rec['search']=search
            a,b=search['arms']['0'],search['arms']['1']
            require(not any(a['hits']),'activation leak')
            if g:
                test=fork(Run(r.d/'fixed'),exe,units,[initial,code],initial,[1]*len(initial))
                sa,sb=test['arms']['0'],test['arms']['1']
                require(sa==dict(data['profile'],hits=[0]*g) and sa['retired']-sb['retired']==score,'fixed-work gain')
                require(sb['hits'][-1]>0,'dead latest unit')
                rec['fixed']=test
            else:
                require(a==b==data['dp3']['first']==data['dp4']['first'],'sham')
            if g>=2:
                marginal=fork(Run(r.d/'marginal'),exe,units,[programs[-1],code],code,counts)
                require(marginal['arms']['1']==b and not marginal['arms']['0']['hits'][-1],'marginal')
                rec['marginal']=marginal
            return rec
        row=stage(root,'g'+str(g),active,inputs)
        require(row['code']==code and row['units']==units,'stale lineage')
        programs.append(code)
        steps.append(row)
        if g==4:
            break
        search=row['search']
        site=search['arms']['1']['emitted']
        require(site and site==search['arms']['0']['emitted'],'missing or different winner')
        score+=dict(search['candidates'])[site]
        units.append(unit(code,site))
        code,counts,spans=collapse(code,counts,spans,site,g)
        print('install',g+1,site,units[-1]['expr'],'gain',score,flush=True)
        if g>=2:
            match=[256*i+j-i for i,j in spans if j>i+1]
            require(data[f'dp{g+1}']['score']==score,'score counterexample')
            print('identical expanded cover',match==data[f'dp{g+1}']['sites'],flush=True)
    def compact(r):
        sites=data['dp4']['sites']
        flat=[unit(initial,s) for s in sites]
        program=rewrite(initial,sites,0)
        exe,rec=hw(r,flat)
        rec.update(code=program)
        rec['fixed']=fork(Run(r.d/'fixed'),exe,flat,[initial,program],initial,[1]*len(initial))
        # Search on the original target as immutable data. No inherited IDs needed.
        rec['search']=fork(Run(r.d/'search'),exe,flat,[initial,program],initial,profile)
        require(rec['fixed']['arms']['0']['retired']-rec['fixed']['arms']['1']['retired']==score,
                'full depth objective')
        return rec
    flat=stage(root,'flat',compact,inputs)
    save(root/'results.json',dict(base=base,steps=steps,flat=flat))


if __name__=='__main__':
    run(Path(sys.argv[1]))
