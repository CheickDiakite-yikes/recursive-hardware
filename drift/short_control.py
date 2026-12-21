"""Exploratory replay after seeing the full study. Same cap, different search."""
import sys,struct,zipfile,json,time,shutil
from .admit import qualify
from .quick import firmware
from .execute import ram_image,check,oracle,Run,Path,require,sha,save,digest
from .sweep import read,D
from .audit import frozen,Bundle,ROOT
from .export import add

def short_check(out,ops,obs,g,k):
    # Reuse the main transcript checker after changing the expected loop bounds.
    lines=out.splitlines()
    require(len(lines)==11 and all(l.startswith('E ') for l in lines[:-1]),'length')
    e=[list(map(int,l.split()[1:])) for l in lines[:-1]]
    i=g['race'][0]
    trace=g['trace'][:9]+[(7,(i<<24)+g['short'][i])]
    require([tuple(t[:2]) for t in e]==trace,'winner')
    c,a,b,ret,n,m,rd,wr,f,w=map(int,lines[-1].split()[1:])
    require(len(ops)==64*28 and n==m==64 and c==b-a==e[-1][2] and w==0,'clock')
    require([v[-1] for v in e]==[0,8,16,24,32,40,48,56,64,64],'custom counts')
    last=0
    from .data import filt
    for j,(issue,done,pc,op,u,v,z) in enumerate(struct.iter_unpack('<7I',ops)):
        x,y=obs[j%8]
        radius=j//8
        fast=k=='d'+str(radius)
        pred=filt(radius,x)
        require(last<issue<done<e[radius+1][2] and op>>25==(radius if fast else 8)
                and op&0x707f==43 and v==y and u==(x if fast else pred)
                and z==(pred^y).bit_count(),'short mapping')
        last=done
    return c

def sim(base,k):
    root=base/k
    stamp=root/'done.json'
    core=qualify(base.parent,k)
    src=Path(core['exe']).parent.parent
    altered=(src/'sim.cpp').read_text().replace('n==10 &&','n==8 &&')
    if stamp.exists():
        data=read(stamp)
        require(sha(data['exe'])==data['hash'] and data['monitor']==digest(altered.encode()),'sim drift')
        return data['exe']
    r=Run(root/'build')
    sim=r.d/'sim.cpp'
    sim.write_text(altered)
    obj=r.d/'obj'
    r.call('build','verilator','--cc','--exe','--build','--savable','-j','1','-DRISCV_FORMAL',
           '-Wno-fatal','--top-module','system','--Mdir',obj,src/'system.v',src/'extension.v',
           'vendor/picorv32.v',sim,timeout=120)
    exe=obj/'Vsystem'
    save(stamp,dict(exe=str(exe),hash=sha(exe),monitor=sha(sim)))
    return exe

def control(root):
    cfg=frozen()['cfg']
    base=root/'short'
    code=Path(firmware(root)['bin']).read_bytes()
    require(sha(root/'fast/try0/guest.bin')==digest(code),'firmware')
    start=time.monotonic()
    trials=Bundle(ROOT/'trials.zip')
    for k in ['d7','d','d0','d1','d2','d3','d4','d5','d6']:
        exe=sim(base,k)
        for key in frozen_keys:
            target=base/k/key
            if (target/'done.json').exists():
                doc=read(target/'done.json')
                for f,h in doc['files'].items():require(sha(target/f)==h,'control drift')
                continue
            require(shutil.disk_usage(root).free>6*1024**3 and time.monotonic()-start<1800,'budget')
            obs=list(struct.iter_unpack('<II',trials.raw(key+'/pairs.bin')))
            r=Run(target/('try%d'%len(list(target.glob('try*')))))
            ram=r.d/'image.bin'
            ram.write_bytes(ram_image(code,obs,0 if k=='d' else 1<<int(k[1])))
            snap=r.d/'boot'
            r.call('boot',exe,snap,-1,0,ram)
            ops=r.d/'ops'
            out=r.call('search',exe,snap,2,5000000,ops)
            g=oracle(obs)
            c=short_check(out,ops.read_bytes(),obs,g,k)
            save(target/'done.json',dict(cycles=c,choice=g['race'][0],files={str(p.relative_to(target)):sha(p) for p in r.d.iterdir()}))
        print('Checked',k,len(frozen_keys),flush=True)

if __name__=='__main__':
    frozen_keys=sorted(frozen()['tasks'])
    control(Path(sys.argv[1]))
