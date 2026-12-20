import random,sys,json,struct,zipfile
from pathlib import Path
from ring.packed.backend import Run,sha,save,require,generate,checkpoint,arm,parse,sha_bytes,LIMITS
from ring.results.archive import Archive,verify_ops,load
from ring.results.export import put
from ring.compiler import array

def choose(a,s,own):
    def counts(r):
        v=a.cores[str(r)]['routes']
        return tuple(max(x[k] for x in v) for k in LIMITS)
    ids=sorted(v['ids'][0] for v in a.cores.values() if len(v['ids'])==1)
    cells,*u=counts(own)
    pool=[i for i in ids if i!=own and abs(counts(i)[0]-cells)<=20 and list(counts(i)[1:])==u]
    exact=[i for i in pool if counts(i)[0]==cells]
    peer=random.Random(711700+s).choice(exact or pool)
    return peer,cells,counts(peer)[0]

def build(r,prefix,other):
    extra=array('step_fn','peer',['h'+str(i) if i==other else 's'+str(i) for i in range(256)])
    (r.d/'bank.h').write_text(generate(prefix)+extra+'\n')
    text=Path('ring/packed/search.c').read_text().replace('(path==3?allhw:soft)','(path==3?allhw:path==2?peer:soft)')
    require(text.count('path==2?peer:')==2,'dispatch sites')
    (r.d/'design.c').write_text(text)
    r.call('compile','zig','cc','-target','riscv32-freestanding','-mcpu=generic_rv32','-mabi=ilp32',
          '-ffreestanding','-nostdlib','-fno-stack-protector','-fno-unroll-loops','-O3',
          '-mno-relax','-fomit-frame-pointer','-g0','-I'+str(r.d),'-DSCREEN',
          '-Wl,-T,src/link.ld','src/start.S',r.d/'design.c','-o',r.d/'guest.elf')
    fw=r.d/'guest.bin'
    r.call('extract','python3','-B','tools/flat.py',r.d/'guest.elf',fw)
    save(r.d/'firmware.json',dict(prefix=prefix,mode='swar-screen',sha=sha(fw),size=fw.stat().st_size))
    return fw

def one(a,row,r,cores):
    seed=row['seed'];prefix=row['prefix'];first=prefix[0]
    peer,cells,other=choose(a,seed,first)
    key=f'p{seed}/g1/search/'
    def core(i):
        c=load(cores/str(i)/'done.json')['result']
        require(c['rtl_sha']==a.cores[str(i)]['rtl_sha'] and c['fits'],'hardware identity')
        return c
    actual=core(first);placebo=core(peer)
    fw=build(r,prefix,peer)
    t=a.raw(key+'truth.bin')
    o=a.get(key+'oracle.json')
    left=Run(r.d/'parent')
    right=Run(r.d/'peer')
    x=checkpoint(left,actual,fw,t,4,prefix)
    y=checkpoint(right,placebo,fw,t,4,prefix)
    require(x['image']==y['image'],'program mismatch')
    B=50000000
    on=arm(left,actual,x,'on',1,B,o)
    off=arm(right,placebo,y,'off',0,B,o)
    log=right.call('mapped',placebo['exe'],right.d/'checkpoint',2,B,right.d/'mapped.ops')
    ev,m=parse(log)
    ref,_=a.trace(key+'fork/fixed_off')
    require(len(ev)==258 and [v[:2] for v in ev]==[w[:2] for w in ref],'different decisions')
    total=verify_ops((right.d/'mapped.ops').read_bytes(),peer)
    require(m[4]==m[5]==total and m[0]==ev[-1][2],'completion')
    n=4 # first block of this candidate unconditionally screened in hardware
    for rec,(i,loss,groups,take) in zip(ev[1:257],o['bounds']):
        if i==peer:n+=4*(groups-1)
        require(rec[4]==n,'missing or unintended activity')
    require(n==total,'retirements')
    require(on['cycles']==row['cycles_on'] and off['cycles']==row['cycles_off'],'original timing')
    return dict(seed=seed,parent=first,peer=peer,cells=cells,peer_cells=other,software=off['cycles'],inherited=on['cycles'],
                peer_cycles=m[0],peer_uses=total,parent_uses=on['custom'],delta=off['cycles']-m[0])

def campaign(archive,cores,root):
    a=Archive(archive)
    root=Path(root);root.mkdir(exist_ok=True,parents=True)
    ver={p:sha(p) for p in (archive,'ring/peer/run.py','ring/peer/README.md','ring/packed/search.c','ring/packed/backend.py')}
    lock=root/'inputs.json'
    if lock.exists():require(load(lock)==ver,'version')
    else:save(lock,ver)
    data=[]
    for row in a.rows:
        if row['stage']!=1:continue
        path=root/str(row['seed'])
        done=path/'done.json'
        if not done.exists():
            r=Run(path/('a%d'%len(list(path.glob('a*')))))
            res=one(a,row,r,Path(cores))
            save(done,dict(row=res,attempt=r.d.name,files={str(p.relative_to(r.d)):sha(p) for p in r.d.rglob('*') if p.is_file()}))
        doc=load(done)
        require(all(sha(path/doc['attempt']/k)==v for k,v in doc['files'].items()),'receipt')
        data.append(doc['row'])
    save(root/'summary.json',data)
    print('Runs',len(data),'total reduction',sum(v['delta'] for v in data)/sum(v['software'] for v in data))

def package(root,dest):
    root=Path(root)
    with zipfile.ZipFile(dest,'x') as z:
        for n in ('inputs.json','summary.json'):put(z,n,(root/n).read_bytes())
        for done in sorted(root.glob('*/done.json')):
            p=done.parent;doc=load(done);folder=p.name+'/'
            put(z,folder+'done.json',done.read_bytes())
            for name,h in doc['files'].items():
                file=p/doc['attempt']/name
                require(sha(file)==h,'modified')
                if name.endswith(('.out','.json','.jsonl','mapped.ops','guest.bin')):put(z,folder+name,file.read_bytes())
if __name__=='__main__':
    if sys.argv[1]=='pack':package(*sys.argv[2:])
    else:campaign(*sys.argv[1:])
