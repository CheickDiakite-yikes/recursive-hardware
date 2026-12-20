"""Serial, restartable lineage pipeline. Only emitted instruction IDs enter compilation."""
import hashlib,json,random,sys,time,shutil,os
from pathlib import Path
from .measure import ALL,Run,build,sha,save,require,compile_fw,checkpoint,arm,paired,match,parse
from .rules.oracle import evaluate,digest,target,teacher
from .rules.logic import canonical

def read(p):
    return json.loads(Path(p).read_text())

def source_table():
    files=['vendor/picorv32.v','tools/flat.py','tools/record.py','tools/hardware.py',
           'src/start.S','src/link.ld','rtl/system.v','ring/lineage.py','ring/measure.py',
           'ring/feas.py','ring/compiler.py','ring/rules/logic.py','ring/rules/oracle.py',
           'ring/design/search.c','ring/design/sim.cpp','ring/design/spec.v']
    return {p:sha(p) for p in files}

def make_inputs(seed,cfg):
    # Draw the entire lineage and all validation tables before starting G0.
    hidden=teacher(seed,4+3*cfg['validate_count'])
    data={}
    for j in range(3):
        seq=hidden[:j+1]
        data[f'g{j}']=target(seq,cfg['depth'],seed+100*(j+1),cfg['noise_pct'])
        for i in range(cfg['validate_count']):
            other=hidden[4+j*cfg['validate_count']+i]
            data[f'v{j}_{i}']=target(seq+[other],cfg['validation_depth'],
                1000000+seed*64+8*j+i,cfg['noise_pct'])
    return data

class Study:
    def __init__(self,root,cfgfile):
        self.root=Path(root)
        self.root.mkdir(exist_ok=True,parents=True)
        self.cfg=read(cfgfile)
        self.memo={}
        state=dict(sources=source_table(),config=self.cfg)
        lock=self.root/'inputs.json'
        if lock.is_file():require(read(lock)==state,'source drift')
        else:save(lock,state)
        self.streams={s:make_inputs(s,self.cfg) for s in self.cfg['lineages']}
        manifest={str(s):{k:digest(t) for k,t in data.items()} for s,data in self.streams.items()}
        hs=[v for row in manifest.values() for v in row.values()]
        require(len(set(hs))==len(hs),'duplicate task')
        prior=self.root/'tasks.json'
        if prior.exists():require(read(prior)==manifest,'task generator drift')
        else:save(prior,manifest)

    def step(self,name,job):
        if name in self.memo:return self.memo[name]
        folder=self.root/name
        folder.mkdir(exist_ok=True,parents=True)
        mark=folder/'done.json'
        if mark.exists():
            doc=read(mark)
            for f,h in doc['files'].items():require(sha(folder/f)==h,'tampered '+str(folder/f))
            value=doc['result']
        else:
            require(shutil.disk_usage(self.root).free>5*1024**3,'disk reserve')
            r=Run(folder/('a%02d'%len(list(folder.glob('a*')))))
            start=time.monotonic()
            value=job(r)
            files={str(p.relative_to(folder)):sha(p) for p in sorted(r.d.rglob('*')) if p.is_file()}
            info=dict(result=value,files=files,wall_s=time.monotonic()-start,attempt=r.d.name)
            save(mark,info)
            with (self.root/'progress.jsonl').open('a') as f:
                print(json.dumps(dict(time=time.strftime('%FT%TZ',time.gmtime()),step=name,
                     sha=sha(mark),wall_s=info['wall_s'],disk=sum((folder/k).stat().st_size for k in files))),file=f)
        self.memo[name]=value
        return value

    def hardware(self,ids):
        ids=canonical(ids)
        key='all' if ids==ALL else '-'.join(str(k) for k in ids) or 'empty'
        return self.step('hardware/'+key,lambda r:build(r,ids,self.cfg['seeds']))

    def firmware(self,prefix):
        key='-'.join(str(i) for i in prefix) or 'empty'
        mode=self.cfg['mode']
        require(mode in ('swar','byte'),'popcount option')
        return self.step('firmware/'+key,lambda r:str(compile_fw(r,prefix,flags=['-DBYTE_LOOKUP'] if mode=='byte' else [])))

    def compare(self,r,fw,t,depth,known,oracle,exe,other,lower):
        # Identical source, same machine instructions in the mode-1 replay.
        current=Run(r.d/'new')
        old=Run(r.d/'prior')
        state=checkpoint(current,exe,fw,t,depth,known)
        prior=checkpoint(old,other,fw,t,depth,known)
        x=arm(current,exe,state,'full',1,50000000,oracle)
        y=arm(old,other,prior,'partial',lower,50000000,oracle)
        require(state['image']==prior['image'] and x['complete'] and y['complete'],'validation')
        return dict(on=x['cycles'],off=y['cycles'],winner=x['winner'],errors=x['loss'])

    def lineage(self,seed):
        cfg=self.cfg
        tasks=self.streams[seed]
        known=[];out=[]
        generic=self.hardware(ALL)
        for j,B in enumerate(cfg['deadlines']):
            name=f'p{seed}/g{j}'
            t=tasks[f'g{j}'];depth=cfg['depth']
            parent=self.hardware(known)
            fw=self.firmware(known)
            lower=2 if j>=2 else 0
            def search(r):
                oracle=evaluate(t,known,depth)
                save(r.d/'oracle.json',oracle)
                (r.d/'truth.bin').write_bytes(t)
                if j:
                    result=paired(Run(r.d/'fork'),parent,fw,t,depth,known,
                                  cfg['sample_seed']+seed*13+j,B,oracle,lower)
                    emitted=read(r.d/'fork/fixed_on.json')
                    ref=r.d/'fork/fixed_on.out'
                else:
                    a=Run(r.d/'initial')
                    state=checkpoint(a,parent,fw,t,depth,known)
                    emitted=arm(a,parent,state,'base',0,50000000,oracle)
                    ref=a.d/'base.out'
                    result=dict(software=emitted)
                require(emitted['complete'],'missing emission')
                # Rule comes from the guest's terminal MMIO write.
                events,_=parse(ref.read_text())
                rule=events[-1][1]>>24
                require(rule==emitted['winner']==oracle['id'],'rule mismatch')
                fixed=Run(r.d/'bank')
                snap=checkpoint(fixed,generic,fw,t,depth,known)
                replay=arm(fixed,generic,snap,'same',1 if j else 0,50000000,oracle)
                require((fixed.d/'same.out').read_bytes()==ref.read_bytes() and
                        emitted['ops_sha']==replay['ops_sha'],'fixed emulation drift')
                strong=arm(fixed,generic,snap,'all',3,50000000,oracle)
                match(fixed.d,'same','all')
                if j==1:
                    # Identical path sham restoration.
                    sham=arm(fixed,generic,snap,'sham',1,50000000,oracle)
                    require(sham==replay and (fixed.d/'sham.out').read_bytes()==ref.read_bytes(),'sham')
                result.update(rule=rule,loss=oracle['loss'],runner_up=oracle['runner_up'],groups=oracle['groups'],
                    fixed_replay=replay['cycles'],fixed_all=strong['cycles'],prefix=known[:])
                return result
            a=self.step(name+'/search',search)
            rule=a['rule'];full=known+[rule]
            result=dict(seed=seed,stage=j,rule=rule,prefix=known[:],loss=a['loss'],second=a['runner_up'],
                        groups=a['groups'],deadline=B,enabled=a['fixed_replay'],bank=a['fixed_all'],
                        disabled=a['fixed']['off']['cycles'] if j else None)
            if rule in known:
                result.update(qualifies=False,reason='duplicate',gain=0)
            else:
                child=self.hardware(full)
                binary=self.firmware(full)
                checks=[]
                for i in range(cfg['validate_count']):
                    vt=tasks[f'v{j}_{i}']
                    def test(r):
                        oracle=evaluate(vt,full,cfg['validation_depth'])
                        save(r.d/'oracle.json',oracle)
                        (r.d/'truth.bin').write_bytes(vt)
                        return self.compare(r,binary,vt,cfg['validation_depth'],full,oracle,child,parent,2 if j else 0)
                    checks.append(self.step(name+'/validation'+str(i),test))
                gain=1-sum(c['on'] for c in checks)/sum(c['off'] for c in checks)
                failures=[k for k,v in [('cap',parent['fits'] and child['fits']),('ambiguous',a['runner_up']>a['loss']),
                    ('error',a['loss']<=cfg['max_errors']),('utility',gain>=cfg['utility'])] if not v]
                result.update(qualifies=not failures,reason=','.join(failures) or 'admitted',gain=gain,validation=checks)
            if j:
                for side in ['on','off']:
                    event=a['timed'][side]
                    ok=result['qualifies'] and event['complete'] and event['winner']==rule
                    result['success_'+side]=bool(ok)
                    result['C_'+side]=event['cycles'] if ok else B
                result['effect']=(result['C_off']-result['C_on'])/B
            out.append(result)
            if rule in known:break
            known=full
        return out

    def run(self):
        rows=[]
        for seed in self.cfg['lineages']:
            line=self.step(f'line{seed}',lambda r:self.lineage(seed))
            rows.extend(line)
            print(seed,[(r['rule'],r['reason'],r['enabled'],r['disabled'],r['bank'],round(r['gain'],4)) for r in line],flush=True)
        save(self.root/'report.json',rows)

if __name__=='__main__':
    Study(*sys.argv[1:]).run()
