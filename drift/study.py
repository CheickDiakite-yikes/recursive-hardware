"""Serial local execution. A receipt after every batch verifies stable restart."""
import json,time,shutil
from .execute import firmware, build, replay, config, digest
from .streams import batches,manifest,order
from .data import rng,pack,oracle,COUNT
from .units import Path,sys,require,sha,save,Run
from .bank import create
from .admit import qualify
from . import quick
from .selected import selected

def load(p):return json.loads(Path(p).read_text())

def inputs():
    names=['drift/'+name+'.py' for name in (
        'admit','bank','build','challenge','chisel','compact','data','execute','layout','metrics',
        'count','selected','quick','remap','streams','study','sweep','units','freeze','frontier')]
    names+=['tools/check_pilot.py','drift/guest.c','drift/proof.v','src/link.ld','src/start.S','tools/flat.py','tools/hardware.py','tools/record.py','ring/design/sim.cpp','vendor/picorv32.v','rtl/system.v']
    return {n:sha(n) for n in sorted(names)}

def designs(cfg,base):
    cores={}
    for k in cfg['cores']:
        tag=cfg.get('hardware',{}).get(k,{}).get('mapping','')
        doc=selected(base,tag) if k=='u' and tag.startswith('rewrite/') else qualify(base,k)
        require(doc['proof']=='PASS' and doc['fits'] and len(doc['routes'])==3,'unqualified '+k)
        cores[k]=doc
    if cfg.get('early'):cores['early']=quick.simulator(base)
    return cores

def modes(k):
    if k=='s2':return [3,1,0]
    if k[0]=='d':return [2,1] if len(k)>1 else [1]
    return [3]

def do_batch(r,name,obs,cfg,cores,fw,sw):
    # Host side oracle sees only this calibration batch. Independent quality calculated later.
    gold=oracle(obs)
    (r.d/'pairs.bin').write_bytes(pack(obs))
    sequence=list(cores)+['software']
    order_rng=rng('execution',name)
    order_rng.shuffle(sequence)
    runs={}
    for k in sequence:
        arms=modes(k) if k!='software' else [0]
        order_rng.shuffle(arms)
        q=Run(r.d/k)
        if k=='early':
            runs[k]=quick.early(q,cores[k],fw['early'],obs)
            continue
        core=cores[k] if k!='software' else cores['s2']
        out=replay(q,core,fw if k!='software' else sw,obs,arms)
        runs[k]=out
    # Reject any clock difference other than logged PCPI waits across folded variants.
    ref=runs['s2']['3']
    for k in cfg.get('all_banks',cfg['banks']):
        x=runs[k]['3']
        require(x['cycles']-x['waits']==ref['cycles']-ref['waits'] and x['retired']==ref['retired'],'non-additivity')
    for k in cfg['cores']:
        if k[0]=='d':require(runs[k]['1']['cycles']==runs['s2']['1']['cycles'],'fallback drift')
    trace=(r.d/'s2/m3.out').read_text().splitlines()
    choice=int(trace[-2].split()[2])>>24
    race=[int(row.split()[2])>>24 for row in trace[-4:-2]]
    require(choice==gold['choice'] and race==gold['race'],'offline and guest disagreement')
    save(r.d/'outcome.json',dict(key=name,sequence=sequence,choice=choice,race=race,runs=runs))

def run(base,root,configfile,lock=None):
    base,root=Path(base),Path(root)
    cfg=load(configfile)
    where=base/'optdigits.zip'
    root.mkdir(exist_ok=True,parents=True)
    start=time.monotonic()
    tasks=manifest(cfg,where)
    frozen=dict(cfg=cfg,inputs=inputs(),tasks=tasks)
    if cfg['purpose']=='confirmation':
        require(lock and load(lock)['study']==frozen,'missing freeze or drift')
        for key,h in load(lock)['additional'].items():require(sha(key)==h,'changed '+key)
    meta=root/'run.json'
    if meta.exists():require(load(meta)==frozen,'changed study')
    else:save(meta,frozen)
    cores=designs(cfg,base)
    fw,sw=firmware(base/'fw',8),firmware(base/'fw',4)
    ids={k:sha(c['exe']) for k,c in cores.items()}
    ids.update(guest=fw['hash'],software=sw['hash'])
    if cfg.get('early'):
        fw['early']=quick.firmware(base)
        ids.update(short=fw['early']['hash'])
    identity=root/'machines.json'
    if identity.exists():require(load(identity)==ids,'changed hardware')
    else:save(identity,ids)
    for n,(name,obs,_) in enumerate(batches(cfg,where),1):
        folder=root/name
        stamp=folder/'done.json'
        if stamp.exists():
            data=load(stamp)
            for f,h in data['files'].items():require(sha(folder/f)==h,'changed '+name+'/'+f)
            continue
        require(time.monotonic()-start<3600,'time limit, rerun to resume')
        require(shutil.disk_usage(base).free>6*1024**3,'disk reserve')
        r=Run(folder/('try%d'%len(list(folder.glob('try*')))))
        t=time.monotonic()
        do_batch(r,name,obs,cfg,cores,fw,sw)
        files={str(p.relative_to(folder)):sha(p) for p in sorted(r.d.rglob('*')) if p.is_file()}
        data=dict(files=files,wall=time.monotonic()-t,attempt=r.d.name,name=name,
                  disk=sum((folder/f).stat().st_size for f in files))
        save(stamp,data)
        with (root/'progress.jsonl').open('a') as log:
            print(json.dumps(dict(batch=name,receipt=sha(stamp),wall=data['wall'],disk=data['disk'])),file=log)
        if n%12==0 or n==1:print(n,len(tasks),'batches',round(time.monotonic()-start,2),'s',flush=True)
    print('Complete',len(tasks),flush=True)

if __name__=='__main__':run(*sys.argv[1:])
