"""Run a six-arm intervention, retain full traces and export compact replay data."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import sys
import time
from zipfile import ZipFile,ZIP_DEFLATED

from ring.results.archive import Archive,Reference
from ring.packed import backend as b
from tools.record import Run,require,sha,save
from .tasks import MODES,order,tasks

OLD=Path('ring/evidence/study.zip')
HERE=Path('compound')
OLD_SHA='3cf4f1df2c294d1966a2341f2e909878f56c3c1bd247a658689b771e7bba9107'
BUDGET=50_000_000


def digest(data):
    return hashlib.sha256(data).hexdigest()


def archive():
    require(sha(OLD)==OLD_SHA,'archive changed')
    return Archive(OLD)


def replace(text,old,new):
    require(text.count(old)==1,old)
    return text.replace(old,new)


def compile_core(r,old):
    v=r.d/'extension.v'
    v.write_text(b.generate_rtl(b.ALL))
    require(old.cores['all']['fits'] and old.cores['all']['rtl_sha']==sha(v),'wrong bank RTL')
    monitor=r.d/'sim.cpp'
    monitor.write_text(replace(b.generate_monitor(),'mode<=3','mode<=5'))
    obj=r.d/'obj'
    r.call('verilate','verilator','--cc','--exe','--build','--savable','-j','1','-DRISCV_FORMAL',
           '-Wno-fatal','--top-module','system','--Mdir',obj,'rtl/system.v',v,
           'vendor/picorv32.v',monitor,timeout=120)
    exe=obj/'Vsystem'
    save(r.d/'core.json',dict(exe=str(exe),ids=list(b.ALL),exe_sha=sha(exe),
                              monitor=sha(monitor),rtl=sha(v)))


def sources(prefix):
    header=b.generate(prefix)
    header=replace(header,'(path!=0)?FASTSTEP','(path!=0&&path!=4)?FASTSTEP')
    header=replace(header,'(path==1||path==3)?FASTSTEP','(path==1||path==3||path==4)?FASTSTEP')
    code=Path('ring/packed/search.c').read_text()
    code=replace(code,'NOINLINE void timed','NOINLINE void second(void){design(4);}\nNOINLINE void timed')
    code=replace(code,'case 3:timed(programmable);break;',"""case 3:timed(programmable);break;
    case 4:timed(second);break;
    case 5:timed(accelerated);break;""")
    return code,header


def firmware(r,prefix):
    source,header=sources(prefix)
    (r.d/'bank.h').write_text(header)
    (r.d/'joint.c').write_text(source)
    dest=r.d/'guest.elf'
    r.call('compile','zig','cc','-target','riscv32-freestanding','-mcpu=generic_rv32','-mabi=ilp32',
           '-ffreestanding','-nostdlib','-fno-stack-protector','-fno-unroll-loops','-O3',
           '-mno-relax','-fomit-frame-pointer','-g0','-I'+str(r.d),'-DSCREEN',
           '-Wl,-T,src/link.ld','src/start.S',r.d/'joint.c','-o',dest)
    fw=r.d/'guest.bin'
    r.call('extract','python3','-B','tools/flat.py',dest,fw)
    save(r.d/'firmware.json',dict(prefix=prefix,mode='swar-screen',size=fw.stat().st_size,sha=sha(fw)))
    return fw


def active(prefix,name):
    return {'neither':[], 'both':prefix, 'first':prefix[:1],
            'second':prefix[1:], 'bank':prefix, 'sham':prefix}[name]


def opcodes(prefix,name,gold,depth):
    enabled=active(prefix,name)
    seq=enabled*11
    def block(i):
        tail=[i] if name=='bank' else []
        return tail+(enabled+tail)*(depth-1)
    for i in range(256):
        seq+=block(i)
    for i,loss,groups,take in gold['bounds']:
        seq+=block(i)*(groups-1)
    return seq


def verify_ops(data,seq,cycles):
    require(len(data)==28*len(seq),'transaction length')
    last=0
    for rule,(issue,retire,pc,op,x,y,z) in zip(seq,struct.iter_unpack('<7I',data),strict=True):
        require(last<issue<retire<=cycles and op&0x607f==0x2b and
                (op>>25 | (op>>5)&128)==rule,'opcode or order')
        last=retire
        left=(x<<4)|(x>>28)
        right=(x>>4)|(x<<28)
        expected=y
        for k in range(8):
            if (rule>>k)&1:
                expected^=(left if k&4 else ~left)&(x if k&2 else ~x)&(right if k&1 else ~right)
        require(expected&0xffffffff==z,'transaction result')


def trace(log,prefix,name,gold,depth):
    # check_log uses the mode to predict the NUMBER of opcodes. Distinguish
    # first vs second by requiring the full opcode stream separately.
    mode={'neither':0,'first':2,'second':2,'both':1,'sham':1,'bank':3}[name]
    v=b.check_log(log,gold,prefix,depth,mode,BUDGET)
    require(v['complete'] and v['waits']==0,'unfinished arm')
    seq=opcodes(prefix,name,gold,depth)
    require(len(seq)==v['custom'],'missing retirement')
    return dict(cycles=v['cycles'],retired=v['ret'],count=len(seq),
                ids=digest(bytes(seq)),semantic=v['semantic'],log=digest(log.encode()))


def job(r,core,task,ref):
    row,panel,depth,t,suffix=task
    prefix=row['prefix']
    gold=ref.oracle(t,prefix,depth)
    state=b.checkpoint(r,core,firmware(r,prefix),t,depth,prefix)
    (r.d/'truth.bin').write_bytes(t)
    records={}
    for name in order(row['seed'],panel):
        snap=r.d/'checkpoint'
        require(sha(snap)==state['checkpoint'] and sha(core['exe'])==state['exe'],'changed fork')
        ops=r.d/(name+'.ops')
        out=r.call(name,core['exe'],snap,MODES.index(name),BUDGET,ops)
        v=trace(out,prefix,name,gold,depth)
        verify_ops(ops.read_bytes(),opcodes(prefix,name,gold,depth),v['cycles'])
        records[name]=dict(**v,ops=sha(ops))
    require(records['both']==records['sham'],'sham')
    require(len({v['semantic'] for v in records.values()})==1,'trace mismatch')
    save(r.d/'result.json',dict(seed=row['seed'],panel=panel,depth=depth,prefix=prefix,
             winner=gold['id'],loss=gold['loss'],runner_up=gold['runner_up'],teacher=suffix,
             held=panel=='fresh',prior_ok=row['prior_ok'],original_chain=row['eligible'],
             state=state,arms=records))


def job_name(task):
    return str(task[0]['seed'])+'-'+task[1]


def size(root):
    return sum(f.stat().st_size for f in root.rglob('*') if f.is_file())


def run(root,pilot):
    start=time.monotonic()
    old=archive()
    root.mkdir(exist_ok=True,parents=True)
    src=['compound/study.py','compound/PLAN.md','compound/tasks.py','ring/compiler.py',
         'ring/packed/search.c','ring/packed/backend.py','ring/design/sim.cpp','ring/measure.py',
         'ring/rules/logic.py','ring/rules/oracle.py','ring/packed/tasks.py','tools/record.py',
         'tools/flat.py','ring/results/archive.py','ring/results/reference.c','rtl/system.v',
         'vendor/picorv32.v','src/link.ld','src/start.S']
    stamp={f:sha(f) for f in src}
    if (root/'identity.json').exists():
        require(json.loads((root/'identity.json').read_bytes())==stamp,'source drift')
    else:
        save(root/'identity.json',stamp)
    require(shutil.disk_usage(root).free>=256*2**20,'reserve')
    if not (root/'core/core.json').exists():
        compile_core(Run(root/'core'),old)
    core=json.loads((root/'core/core.json').read_bytes())
    ref=Reference()
    for i,task in enumerate(tasks(old)):
        if pilot and i:break
        key=job_name(task)
        done=root/(key+'.json')
        path=root/(key+'.zip')
        if done.exists():
            require(json.loads(done.read_bytes())['sha']==sha(path),'damaged job')
            continue
        require(time.monotonic()-start<1800 and shutil.disk_usage(root).free>=256*2**20
                and size(root)<122*2**20,'pause and resume')
        tick=time.monotonic()
        attempt=len(list(root.glob(key+'-attempt*')))
        r=Run(root/f'{key}-attempt{attempt}')
        job(r,core,task,ref)
        tmp=root/(key+'.part')
        with ZipFile(tmp,'x',compression=ZIP_DEFLATED,compresslevel=3) as z:
            for f in sorted(r.d.iterdir()):
                z.write(f,f.name)
        with ZipFile(tmp) as z:
            require(all(f.read_bytes()==z.read(f.name) for f in r.d.iterdir()),'archive')
        os.replace(tmp,path)
        save(done,dict(sha=sha(path),bytes=path.stat().st_size,wall_s=time.monotonic()-tick))
        shutil.rmtree(r.d)
        if i%10==0 or i==191:print(key,size(root),round(time.monotonic()-start,3),flush=True)


if __name__=='__main__':
    require(len(sys.argv)==3 and sys.argv[1] in ('pilot','run'),'pilot|run DIRECTORY')
    run(Path(sys.argv[2]),sys.argv[1]=='pilot')
