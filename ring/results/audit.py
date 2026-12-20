"""Reconstruct the study table, including failures, from firmware, traces and routes."""
import json,sys,random,hashlib
from pathlib import Path
from ring.results.archive import (Archive,Reference,name,require,parse,generate_rtl,
    sha,sha_bytes,sources,load,inputs,schedules,payload,verify_ops,LIMITS,ALL)
from ring.packed.backend import check_log
from ring.infer import primary
from ring.results.export import keep

def verify_bundle(a):
    require(len(a.z.namelist())==len(set(a.z.namelist())),'duplicate archive entry')
    require(a.run['sources']==sources(),'source drift')
    if a.cfg['phase']=='confirmatory':
        lock=load('ring/protocol/freeze.json')
        require(a.run==lock['inputs'],'changed inputs')
        require(all(sha(k)==h for k,h in lock['protocol'].items()),'analysis drift')
        require(hashlib.sha256(json.dumps(a.tasks,sort_keys=True).encode()).hexdigest()==lock['manifest'],'task drift')
    require(len(a.keys)==len(set(a.keys)),'repeated stage')
    for item in a.steps:
        folder=item['step']+'/'
        doc=a.raw(folder+'done.json')
        require(sha_bytes(doc)==item['sha'],'receipt drift')
        files=json.loads(doc)['files']
        for k,h in files.items():
            require(not keep(item['step'],k) or folder+k in a.z.NameToInfo,'missing archive member '+folder+k)
            if folder+k not in a.z.NameToInfo:continue
            if k in ('route7.json','route19.json','route41.json','proof.out'):continue # local path redaction
            require(h==sha_bytes(a.raw(folder+k)),'changed archive member '+folder+k)
    events=list(a.cost())
    require(all(e['exit']==0 and 'timeout' not in e for _,e in events),'technical failure')
    for k,c in a.cores.items():
        d='cores/'+k+'/'
        require(c==a.get(d+'done.json')['result'],'core receipt')
        ids=c['ids']
        require(k==('all' if tuple(ids)==ALL else name(ids)),'core key')
        require(generate_rtl(ids).encode()==a.raw(d+'extension.v') and c['rtl_sha']==sha_bytes(a.raw(d+'extension.v')),'RTL source')
        require(b'SAT proof finished - no model found: SUCCESS!' in a.raw(d+'proof.out'),'unresolved proof')
        require([r['seed'] for r in c['routes']]==a.cfg['seeds'],'placements missing')
        fits=True
        for r in c['routes']:
            rpt=a.get(d+'route'+str(r['seed'])+'.json')
            clock,=rpt['fmax'].values()
            counts={key:v['used'] for key,v in rpt['utilization'].items()}
            require(r==dict(seed=r['seed'],mhz=clock['achieved'],**counts),'routing summary')
            fits&=r['mhz']>=25 and all(counts[k]<=cap for k,cap in LIMITS.items())
        require(fits==c['fits'],'cap assessment')
    return len(events)

def trace(a,folder,arm,core,prefix,t,depth,oracle,mode,B):
    p=folder+'/'+arm
    state=a.get(folder+'/initial.json')
    fw=a.raw('firmware/'+name(prefix,True)+'/guest.bin')
    image=(fw.ljust(0x6800,b'\0')+payload(t,depth)).ljust(32768,b'\0')
    require(state['prefix']==prefix and state['depth']==depth and state['hw']==core['ids'] and
        state['firmware']==sha_bytes(fw) and state['exe']==core['exe_sha'] and state['image']==sha_bytes(image)
        and state['truth']==sha_bytes(t) and state['mode']=='swar-screen','initial state')
    log=a.raw(p+'.out').decode()
    info=check_log(log,oracle,prefix,depth,mode,B)
    meta=a.get(p+'.json')
    require(all(meta[k]==v for k,v in info.items()) and meta['checkpoint']==state['checkpoint'],'trace receipts')
    return info,a.trace(p)[0]

def audit(a):
    events=verify_bundle(a)
    ref=Reference()
    cfg=a.cfg
    bank=a.cores['all']
    calls=0;retired=0;tasks=0
    rows=[];ceiling=50000000
    for seed,seq in schedules(cfg).items():
        stream=inputs(cfg,seed,seq)
        known=[];prior=True
        require({k:sha_bytes(v) for k,v in stream.items()}==a.tasks[str(seed)],'task identity')
        for j,d in enumerate(cfg['depths']):
            base=f'p{seed}/g{j}'
            b=base+'/search'
            f=b+'/fork';u=b+'/bank'
            t=stream[f'g{j}'];B=cfg['budgets'][j]
            o=ref.oracle(t,known,d)
            require(a.raw(b+'/truth.bin')==t and o==a.get(b+'/oracle.json'),'full oracle')
            tasks+=1
            par=a.cores[name(known)]
            new=o['id']
            order=[('on',1),('off',0 if j==1 else 2)] if j else [('on',0)]
            random.Random(cfg['order_seed']+seed*13+j).shuffle(order)
            require(a.get(b+'/done.json')['result']['order']==[k for k,_ in order],'pair order')
            fixed={}
            modes=[(side,f,par,m,'fixed_'+side,'timed_'+side) for side,m in order]
            modes.append(('bank',u,bank,3,'full','capped'))
            for side,folder,core,mode,whole,cut in modes:
                x,v=trace(a,folder,whole,core,known,t,d,o,mode,ceiling)
                y,w=trace(a,folder,cut,core,known,t,d,o,mode,B)
                require(x['complete'] and y['cycles']==min(x['cycles'],B) and w==[r for r in v if r[2]<=B],'deadline prefix')
                fixed[side]=x
            require(len(set(r['semantic'] for r in fixed.values()))==1,'semantic agreement')
            require(a.raw(f+'/fixed_on.out')==a.raw(u+'/same.out') and
                    a.get(f+'/fixed_on.json')['ops_sha']==a.get(u+'/same.json')['ops_sha'],'emulation')
            trace(a,u,'same',bank,known,t,d,o,1 if j else 0,ceiling)
            if j==1:
                meta=a.get(f+'/initial.json')
                require(sha_bytes(a.raw(f+'/checkpoint'))==meta['checkpoint'] and
                        sha_bytes(a.raw(f+'/image.bin'))==meta['image'],'primary checkpoint')
                require(a.raw(f+'/sham.out')==a.raw(f+'/fixed_on.out') and a.get(f+'/sham.json')==a.get(f+'/fixed_on.json'),'sham')
                ops=a.ops(seed)
                require(sha_bytes(ops)==a.get(f+'/fixed_on.json')['ops_sha'],'operation digest')
                n=verify_ops(ops,known[0])
                require(n==fixed['on']['custom'] and not fixed['off']['custom'],'custom operations')
                retired+=n
            if j==2:
                sw,_=trace(a,f,'sw',par,known,t,d,o,0,ceiling)
                require(sw['complete'],'software truncated')
            else:sw=fixed['off' if j else 'on']
            a0=fixed['on'];a1=fixed.get('off',{})
            row=dict(seed=seed,stage=j,prefix=known[:],proposal=new,loss=o['loss'],second=o['runner_up'],
                 prior_ok=prior,budget=B,groups=o['groups'],cycles_on=a0['cycles'],cycles_off=a1.get('cycles'),
                 software=sw['cycles'],bank=fixed['bank']['cycles'],issued=a0['custom'],latest_disabled_ops=a1.get('custom'))
            reasons=[]
            if new in known:reasons.append('duplicate')
            else:
                full=known+[new]
                child=a.cores[name(full)]
                def validate_task(key,label,depth,hold=False):
                    nonlocal tasks
                    task=stream[label]
                    gold=ref.oracle(task,full,depth)
                    tasks+=1
                    p=base+'/'+key
                    require(gold==a.get(p+'/oracle.json') and a.raw(p+'/truth.bin')==task,'validation oracle')
                    paths=[('child',child,1),('parent',par,2 if known else 0)]
                    if hold:paths.extend([('bank',bank,3),('software',child,0)])
                    cycles={}
                    for which,c,m in paths:
                        v,_=trace(a,p+'/'+which,'result',c,full,task,depth,gold,m,ceiling)
                        require(v['complete'],'incomplete evaluation')
                        cycles[which]=v['cycles']
                    return dict(cycles=cycles,id=gold['id'],loss=gold['loss'])
                val=[validate_task('v'+str(i),f'v{j}_{i}',dep) for i,dep in enumerate(cfg['validation_depths'])]
                row['validation']=val
                total=lambda key:sum(v['cycles'][key] for v in val)
                row['gain']=1-total('child')/total('parent')
                if not (child['fits'] and par['fits']):reasons.append('capacity')
                if o['scores'].count(o['loss'])!=1:reasons.append('nonunique')
                if o['loss']>cfg['max_errors']:reasons.append('accuracy')
                if row['gain']<cfg['utility']:reasons.append('gain')
            ok=prior and not reasons
            row.update(local_ok=not reasons,reasons=reasons,eligible=ok)
            for side,_ in order:
                c=fixed[side]['cycles']
                row['success_'+side]=ok and c<=B
                row['C_'+side]=min(B,c) if ok else B
            if j:row['effect']=(row['C_off']-row['C_on'])/B
            row['bank_success']=ok and bank['fits'] and row['bank']<=B
            require(row==a.get(base+'/admission.json'),'decision mismatch '+base)
            rows.append(row)
            if new in known:break
            row['held']=validate_task('hold',f'h{j}',cfg['transfer_depth'],True)
            known.append(new)
            prior=ok
    require(rows==a.rows,'result table drift')
    return dict(verified_lineages=len(cfg['lineages']),stages=len(rows),tasks=tasks,guest_subprocesses_including_builds=events,
        unique_cores=len(a.cores),verified_primary_transactions=retired,
        primary=primary(rows,cfg) if cfg['phase']=='confirmatory' else None)

if __name__=='__main__':
    print(json.dumps(audit(Archive(sys.argv[1])),indent=2,sort_keys=True))
