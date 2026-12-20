"""Extra software tuning after the locked study. No new confirmation."""
import json,sys,zipfile
from pathlib import Path
from ring.packed.backend import Run,sha,save,require,checkpoint,arm,generate
from ring.results.archive import Archive,load
from ring.results.export import put

OPTIONS=[op+'-'+pc for op in ['dynamic','constant','unrolled'] for pc in ['swar','byte']]

def firmware(r,prefix,setting):
    s=Path('ring/packed/search.c').read_text()
    strategy,pc=setting.split('-')
    if strategy!='dynamic':
        s=s.replace('U depth=task[0];','if(task[0]!=4)return; U depth=4;')
    if strategy=='unrolled':
        s=s.replace('  for(U t=0;;){','  _Pragma("clang loop unroll(full)")\n  for(U t=0;;){')
    (r.d/'design.c').write_text(s)
    (r.d/'bank.h').write_text(generate(prefix))
    dest=r.d/'guest'
    flags=['-DBYTE_LOOKUP'] if pc=='byte' else []
    r.call('compile','zig','cc','-target','riscv32-freestanding','-mcpu=generic_rv32','-mabi=ilp32',
          '-ffreestanding','-nostdlib','-fno-stack-protector','-fno-unroll-loops','-O3',
          '-mno-relax','-fomit-frame-pointer','-g0','-I'+str(r.d),'-DSCREEN',*flags,
          '-Wl,-T,src/link.ld','src/start.S',r.d/'design.c','-o',str(dest)+'.elf')
    r.call('extract','python3','-B','tools/flat.py',str(dest)+'.elf',str(dest)+'.bin')
    binary=r.d/'guest.bin'
    save(r.d/'firmware.json',dict(prefix=prefix,mode='swar-screen',setting=setting,sha=sha(binary),size=binary.stat().st_size))
    return binary

def one(r,row,a,core,setting):
    fw=firmware(r,row['prefix'],setting)
    seed=row['seed']
    d=f'p{seed}/g1/search/'
    t=a.raw(d+'truth.bin')
    o=a.get(d+'oracle.json')
    origin=checkpoint(r,core,fw,t,4,row['prefix'])
    values={}
    for key,mode in [('off',0),('on',1),('bank',3)]:
        v=arm(r,core,origin,key,mode,50000000,o)
        require(v['complete'] and v['semantic']==a.get(d+'fork/fixed_off.json')['semantic'],'different search')
        values[key]=v['cycles']
    if setting=='dynamic-swar':
        require(values==dict(off=row['cycles_off'],on=row['cycles_on'],bank=row['bank']),'baseline drift')
    return dict(seed=seed,phase=a.cfg['phase'],setting=setting,**values,bytes=fw.stat().st_size)

def campaign(dev,locked,remote,root):
    root=Path(root)
    root.mkdir(parents=True,exist_ok=True)
    c=load(Path(remote)/'hardware.json')
    stamp=root/'identity.json'
    identity={p:sha(p) for p in (dev,locked,'ring/sensitivity/run.py','ring/sensitivity/README.md',
        'ring/packed/search.c','ring/packed/backend.py','ring/compiler.py',str(Path(remote)/'hardware.json'))}
    if stamp.exists():require(load(stamp)==identity,'sensitivity drift')
    else:save(stamp,identity)
    def take(a,setting):
        rows=[]
        for row in a.rows:
            if row['stage']!=1:continue
            key=setting+'-'+str(row['seed'])
            path=root/key
            done=path/'done.json'
            if not done.exists():
                r=Run(path/('a%d'%len(list(path.glob('a*')))))
                result=one(r,row,a,c,setting)
                save(done,dict(row=result,attempt=r.d.name,files={p.name:sha(p) for p in r.d.iterdir()}))
            doc=load(done)
            require(all(sha(path/doc['attempt']/k)==h for k,h in doc['files'].items()),'modified evidence')
            rows.append(doc['row'])
        return rows
    a=Archive(dev)
    scores=[];allrows=[]
    for option in OPTIONS:
        rows=take(a,option)
        allrows+=rows
        key=sum(r['off'] for r in rows),sum(r['bytes'] for r in rows),option
        print(key,flush=True);scores.append(key)
    best=min(scores)[2]
    save(root/'dev.json',dict(rows=allrows,selected=best))
    data=take(Archive(locked),best)
    save(root/'reuse.json',data)
    print(best,{k:sum(r[k] for r in data) for k in ['on','off','bank']})

def package(root,dest):
    root=Path(root)
    with zipfile.ZipFile(dest,'x') as z:
        for n in ('dev.json','reuse.json','identity.json'):put(z,n,(root/n).read_bytes())
        for path in sorted(root.glob('*/done.json')):
            doc=load(path);folder=path.parent;prefix=folder.name+'/'
            put(z,prefix+'done.json',path.read_bytes())
            for n,h in doc['files'].items():
                f=folder/doc['attempt']/n
                require(sha(f)==h,'replay drift')
                if n.endswith(('.json','.jsonl','.bin','.out')) and n!='image.bin':
                    put(z,prefix+n,f.read_bytes())
if __name__=='__main__':
    if sys.argv[1]=='pack':package(*sys.argv[2:])
    else:campaign(*sys.argv[1:])
