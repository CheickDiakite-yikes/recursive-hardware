"""One host job at a time. Resume only independently hashed, finished stages."""
import os,random,shutil,sys,time,json
from pathlib import Path
from ring.packed.backend import (Run,sha,save,require,canonical,compile_fw,hardware,ALL,
                                 parse,match,checkpoint,arm,score)
from ring.packed.tasks import schedules,inputs,manifest,commitment
from ring.lineage import source_table

def load(p):
    return json.loads(Path(p).read_text())

def sources():
    paths=['backend.py','search.c','spec.v','study.py','tasks.py']
    return {**source_table(),**{f'ring/packed/{p}':sha('ring/packed/'+p) for p in paths}}

def workbytes(path):
    return sum(p.stat().st_size for p in path.rglob('*') if p.is_file())

class Experiment:
    def __init__(self,root,cfgpath):
        self.cfg=load(cfgpath)
        self.root=Path(root)
        self.root.mkdir(parents=True,exist_ok=True)
        self.started=time.monotonic()
        self.cache={}
        self.disk=workbytes(self.root)
        spec=dict(sources=sources(),protocol_sha=sha(cfgpath),cfg=self.cfg)
        if self.cfg['phase']=='confirmatory':
            lock=load(Path(cfgpath).with_name('freeze.json'))
            require(lock['inputs']==spec,'input or analysis version changed')
            for p,h in lock['protocol'].items():require(sha(p)==h,'frozen protocol drift')
            require(lock['manifest']==commitment(self.cfg),'task commitment')
        tasks=manifest(self.cfg)
        for k,d in [('run',spec),('tasks',tasks)]:
            p=self.root/(k+'.json')
            if p.is_file():require(load(p)==d,'source drift')
            else:save(p,d)

    def step(self,key,func):
        if key in self.cache:return self.cache[key]
        path=self.root/key
        end=path/'done.json'
        if end.is_file():
            evidence=load(end)
            seed=path/evidence['attempt']
            for name,digest in evidence['files'].items():
                require(sha(seed/name)==digest,'changed file '+str(seed/name))
            data=evidence['result']
        else:
            require(self.disk<self.cfg['max_disk_GiB']*2**30,'run exceeds allocated storage')
            require(shutil.disk_usage(self.root).free>6*2**30,'preserve disk reserve')
            require(time.monotonic()-self.started<self.cfg['stop_hours']*3600,'time limit for this invocation')
            start=time.monotonic()
            r=Run(path/('a%02d'%len(list(path.glob('a*')))))
            data=func(r)
            files={str(p.relative_to(r.d)):sha(p) for p in sorted(r.d.rglob('*')) if p.is_file()}
            size=workbytes(r.d)
            self.disk+=size
            stamp=time.strftime('%FT%TZ',time.gmtime())
            wall=time.monotonic()-start
            save(end,dict(utc=stamp,result=data,attempt=r.d.name,files=files,wall_s=wall,bytes=size))
            with (self.root/'progress.jsonl').open('a') as f:
                print(json.dumps(dict(utc=stamp,step=key,sha=sha(end),wall_s=wall,bytes=size)),file=f)
        self.cache[key]=data
        return data

    def core(self,ids):
        ids=canonical(ids)
        name='all' if ids==ALL else '-'.join(map(str,ids)) or 'empty'
        return self.step('cores/'+name,lambda r:hardware(r,ids,self.cfg['seeds']))

    def firmware(self,known):
        name='-'.join(map(str,known)) or 'empty'
        return self.step('firmware/'+name,lambda r:str(compile_fw(r,known,self.cfg['mode'])))

    def search(self,r,seed,j,known,t,depth,budget,parent,bank,fw):
        # No training answer or validation target enters the image.
        (r.d/'truth.bin').write_bytes(t)
        o=score(t,known,depth,self.cfg['mode'])
        save(r.d/'oracle.json',o)
        left=Run(r.d/'fork')
        start=checkpoint(left,parent,fw,t,depth,known)
        order=[('on',1),('off',0 if j==1 else 2)] if j else [('on',0)]
        random.Random(self.cfg['order_seed']+seed*13+j).shuffle(order)
        fixed={k:arm(left,parent,start,'fixed_'+k,mode,50000000,o) for k,mode in order}
        require(all(a['complete'] for a in fixed.values()),'fixed work did not finish')
        if j:match(left.d,'fixed_on','fixed_off')
        timed={k:arm(left,parent,start,'timed_'+k,mode,budget,o) for k,mode in order}
        for k,_ in order:
            seq,_=parse((left.d/('fixed_'+k+'.out')).read_text())
            subset,_=parse((left.d/('timed_'+k+'.out')).read_text())
            require(subset==[e for e in seq if e[2]<=budget] and
                    timed[k]['cycles']==min(fixed[k]['cycles'],budget),'deadline divergence')
        # A matched programmable replay reproduces the specialized instruction stream.
        right=Run(r.d/'bank')
        rs=checkpoint(right,bank,fw,t,depth,known)
        require(rs['image']==start['image'],'bank memory mismatch')
        same=arm(right,bank,rs,'same',1 if j else 0,50000000,o)
        ref=left.d/'fixed_on.out'
        require(sha(right.d/'same.out')==sha(ref) and same['ops_sha']==fixed['on']['ops_sha'],'emulation divergence')
        comp=arm(right,bank,rs,'full',3,50000000,o)
        match(right.d,'same','full')
        capped=arm(right,bank,rs,'capped',3,budget,o)
        v,_=parse((right.d/'full.out').read_text())
        cut,_=parse((right.d/'capped.out').read_text())
        require(cut==[e for e in v if e[2]<=budget] and capped['cycles']==min(comp['cycles'],budget),'comparator drift')
        if j==1:
            sham=arm(left,parent,start,'sham',1,50000000,o)
            require(sham==fixed['on'] and sha(left.d/'sham.out')==sha(ref),'sham drift')
        if j==2:
            # A persistent G1 uses only the first learned rule. Pure SW also
            # measures the cumulative local effect of all inherited rules.
            sw=arm(left,parent,start,'sw',0,50000000,o)
            match(left.d,'fixed_on','sw')
        else:sw=fixed['off'] if j else fixed['on']
        ev,_=parse(ref.read_text())
        emitted=ev[-1][1]>>24
        require(ev[-1][0]==7 and emitted==o['id'] and emitted==same['winner'],'terminal emission')
        return dict(emitted=emitted,loss=o['loss'],second=o['runner_up'],groups=o['groups'],sw=sw['cycles'],
                    fixed=fixed,timed=timed,bank=comp,bank_capped=capped,order=[k for k,_ in order])

    def validation(self,r,t,depth,full,fw,child,parent,bank,held=False):
        o=score(t,full,depth,self.cfg['mode'])
        (r.d/'truth.bin').write_bytes(t)
        save(r.d/'oracle.json',o)
        outputs={}
        variants=[('child',child,1),('parent',parent,2 if len(full)>1 else 0)]
        if held:variants+=[('bank',bank,3),('software',child,0)]
        hashes=set()
        for label,core,mode in variants:
            a=Run(r.d/label)
            start=checkpoint(a,core,fw,t,depth,full)
            hashes.add(start['image'])
            outputs[label]=arm(a,core,start,'result',mode,50000000,o)
        require(len(hashes)==len(set(v['semantic'] for v in outputs.values()))==1 and
                all(v['complete'] for v in outputs.values()),'validation mismatch')
        return dict(cycles={k:v['cycles'] for k,v in outputs.items()},id=o['id'],loss=o['loss'])

    def lineage(self,seed,stream):
        cfg=self.cfg;out=[];prefix=[];prior_ok=True
        bank=self.core(ALL)
        for j,depth in enumerate(cfg['depths']):
            key=f'p{seed}/g{j}'
            B=cfg['budgets'][j]
            parent=self.core(prefix)
            fw=self.firmware(prefix)
            a=self.step(key+'/search',lambda r:self.search(r,seed,j,prefix,stream[f'g{j}'],depth,B,parent,bank,fw))
            new=a['emitted']
            row=dict(seed=seed,stage=j,prefix=prefix[:],proposal=new,loss=a['loss'],second=a['second'],
                 prior_ok=prior_ok,budget=B,groups=a['groups'],cycles_on=a['fixed']['on']['cycles'],
                 cycles_off=a['fixed']['off']['cycles'] if j else None,software=a['sw'],bank=a['bank']['cycles'],
                 issued=a['fixed']['on']['custom'],latest_disabled_ops=a['fixed']['off']['custom'] if j else None)
            issues=[]
            if new in prefix:
                issues.append('duplicate')
            else:
                full=prefix+[new]
                child=self.core(full)
                child_fw=self.firmware(full)
                val=[]
                for i,vd in enumerate(cfg['validation_depths']):
                    val.append(self.step(key+f'/v{i}',lambda r:self.validation(r,stream[f'v{j}_{i}'],vd,full,child_fw,child,parent,bank)))
                gain=1-sum(x['cycles']['child'] for x in val)/sum(x['cycles']['parent'] for x in val)
                row['validation']=val
                row['gain']=gain
                if not(parent['fits'] and child['fits']):issues.append('capacity')
                if a['loss']==a['second']:issues.append('nonunique')
                if a['loss']>cfg['max_errors']:issues.append('accuracy')
                if gain<cfg['utility']:issues.append('gain')
            row.update(local_ok=not issues,reasons=issues)
            ok=prior_ok and not issues
            row['eligible']=ok
            for side in a['timed']:
                ev=a['timed'][side]
                hit=bool(ok and ev['complete'] and ev['winner']==new)
                row['success_'+side]=hit
                row['C_'+side]=ev['cycles'] if hit else B
            if j:row['effect']=(row['C_off']-row['C_on'])/B
            row['bank_success']=bool(ok and bank['fits'] and a['bank_capped']['complete'])
            # Lock the qualification record before the held-out timing pass.
            decision=self.root/key/'admission.json'
            if decision.exists():require(load(decision)==row,'changed admission')
            else:save(decision,row)
            out.append(row)
            if new in prefix:break
            row['held']=self.step(key+'/hold',lambda r:self.validation(r,stream[f'h{j}'],cfg['transfer_depth'],
                                    full,child_fw,child,parent,bank,True))
            prefix=full
            prior_ok=ok
        return out

    def run(self):
        all_rows=[]
        for seed,seq in schedules(self.cfg).items():
            started=time.monotonic()
            rows=self.lineage(seed,inputs(self.cfg,seed,seq))
            path=self.root/f'p{seed}'/'result.json'
            if path.exists():require(load(path)==rows,'changed lineage')
            else:save(path,rows)
            all_rows+=rows
            print(f"{time.strftime('%H:%M:%S',time.gmtime())} finished {seed} in {time.monotonic()-started:.1f}s",flush=True)
        save(self.root/'report.json',all_rows)
        print('Completed',len(self.cfg['lineages']),'lineages in',round(time.monotonic()-self.started,2),'s')
if __name__=='__main__':
    Experiment(*sys.argv[1:]).run()
