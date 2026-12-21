"""Paired execution and independent log checks for the binary denoising search."""
import struct,hashlib
from .build import build,config as original_config
from .bank import delays
from .units import Run,sys,json,Path,require,sha,save
from .data import pack,filt,oracle,SCREEN,COUNT,synthetic

def config(k):
    if k=="u":return 255,[0]*9
    if k.startswith(('m','n','p','q')):
        return (511 if k[0] in 'mn' else 255),delays(k)+[0]
    mask,cycles=original_config(k)
    return mask,[(j&cycles) if j<8 else 0 for j in range(9)]

def firmware(root,w):
    require(w in (1,2,4,8),'unroll')
    base=Path(root)/('u'+str(w))
    stamp=base/'done.json'
    files=['drift/guest.c','src/link.ld','src/start.S','tools/flat.py']
    src={f:sha(f) for f in files}
    if stamp.exists():
        rec=json.loads(stamp.read_text())
        require(src==rec['inputs'] and sha(rec['bin'])==rec['hash'] and
                rec['size']==[COUNT,SCREEN],'firmware drift')
        return rec
    r=Run(base/('try%d'%len(list(base.glob('try*')))))
    args=['zig','cc','-target','riscv32-freestanding','-mcpu=generic_rv32','-mabi=ilp32',
          '-ffreestanding','-nostdlib','-fno-stack-protector','-fno-unroll-loops','-O3',
          '-mno-relax','-fomit-frame-pointer','-g0',f'-DUNROLL={w}',f'-DCOUNT={COUNT}',f'-DSCREEN={SCREEN}']
    r.call('compile',*args,'-Wl,-T,src/link.ld','src/start.S','drift/guest.c','-o',r.d/'guest.elf')
    r.call('assembly',*args,'-S','drift/guest.c','-o',r.d/'guest.s')
    b=r.d/'guest.bin'
    r.call('extract','python3','-B','tools/flat.py',r.d/'guest.elf',b)
    require(0<b.stat().st_size<=0x6800,'guest too large')
    rec=dict(bin=str(b),hash=sha(b),inputs=src,size=[COUNT,SCREEN],unroll=w,bytes=b.stat().st_size)
    save(stamp,rec)
    return rec

def digest(buf):return hashlib.sha256(buf).hexdigest()

def ram_image(binary,rows,mask):
    require(len(binary)<=0x6800 and len(rows)==COUNT and 0<=mask<=255,'memory layout')
    return (binary.ljust(0x6800,b'\0')+struct.pack('<I',mask)+pack(rows)).ljust(32768,b'\0')

def check(text,raw,rows,gold,k,mode,mask):
    allowed,delay=config(k)
    require(mode in range(4) and mask & ~allowed==0,'illegal mode')
    lines=text.splitlines()
    require(len(lines)==13 and lines[-1].startswith('M '),'truncated trace')
    events=[]
    for line in lines[:-1]:
        tag,*nums=line.split()
        require(tag=='E' and len(nums)==5,'event')
        events.append(list(map(int,nums)))
    require([tuple(e[:2]) for e in events]==gold['trace'],'proposal, loss, decision or order')
    clock,start,end,ret,acc,custom,reads,writes,fetch,waits=map(int,lines[-1].split()[1:])
    require(clock==events[-1][2]==end-start and acc==custom and events[0][2]==0 and
            all(a[2]<b[2] and a[3]<b[3] for a,b in zip(events,events[1:])),'counter')
    require(len(raw)==28*custom,'op file length')
    pos=0;waited=0;last=0;active=0
    for idx,e in enumerate(events[1:-1]):
        i=e[1]>>24
        subset=rows[:SCREEN] if idx<8 else rows[SCREEN:]
        resident=mode==3 or (mode==2 and mask>>i&1)
        inst=i if resident else 8
        if mode:
            require(allowed>>inst&1,'no such instruction')
            for x,y in subset:
                issue,done,pc,op,u,v,z=struct.unpack_from('<7I',raw,pos*28)
                require(last<issue<done<=e[2] and op&0x707f==43 and op>>25==inst and
                        (op>>7)&31 and pc<0x6800,'retirement')
                want=filt(i,x)
                require(u==(x if resident else want) and v==y and z==(want^y).bit_count(),'operand or loss')
                waited+=delay[inst]
                active+=int(resident)
                pos+=1;last=done
        require(pos==e[4],'missing operation')
    require(pos==custom and waits==waited and custom==(8*SCREEN+2*(COUNT-SCREEN) if mode else 0),'accounting')
    return dict(cycles=clock,retired=ret,reads=reads,writes=writes,fetch=fetch,waits=waits,
                custom=custom,hits=active,ops=digest(raw),events=[x[2] for x in events])

def replay(r,core,fw,rows,modes,install=None):
    k=core['kind']
    require(core['fits'] and core['proof']=='PASS','unadmitted hardware')
    mask=config(k)[0]&255 if install is None else install
    gold=oracle(rows)
    img=ram_image(Path(fw['bin']).read_bytes(),rows,mask)
    image=r.d/'image.bin'
    image.write_bytes(img)
    snap=r.d/'checkpoint'
    exe=core['exe']
    require(r.call('boot',exe,snap,-1,0,image).startswith('S '),'boot')
    h=sha(snap)
    result={}
    for m in modes:
        require(sha(snap)==h,'snapshot changed')
        op=r.d/f'm{m}.ops'
        text=r.call('m'+str(m),exe,snap,m,5000000,op,timeout=20)
        result[str(m)]=check(text,op.read_bytes(),rows,gold,k,m,mask)
    result.update(checkpoint=h,image=digest(img),kind=k,mask=mask,firmware=fw['hash'])
    return result

if __name__=='__main__':
    base=Path(sys.argv[1])
    for w in (1,2,4,8):
        fw=firmware('runs/drift/fw',w)
        print(w,fw['bytes'],flush=True)
        for k in ('s2','d0'):
            core=build('runs/drift/cores',k)
            for i in range(3):
                q=Run(base/f'u{w}-{k}-{i}')
                res=replay(q,core,fw,synthetic(33,i,0,'fit'),[0,1,2,3] if k=='s2' else [0,1,2])
                save(q.d/'result.json',res)
                print(k,i,[v['cycles'] for v in res.values() if type(v)==dict],flush=True)
