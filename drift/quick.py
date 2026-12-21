"""Remove the finalist race and measure a genuine early emission, including the choice."""
from .execute import Path,Run,require,sha,save,json,digest,ram_image,pack,oracle,struct,SCREEN,COUNT
from .admit import qualify

def short():
    body=Path('drift/guest.c').read_text()
    start=body.index('    U best=')
    end=body.index('    emit(7,',start)
    return body[:start]+'''    U winner=~0u;
    emit(2,0);
    for(U i=0;i<8;++i){
        U loss=run[i](p,SCREEN);
        emit(3,(i<<24)|loss);
        U key=(loss<<3)|i;
        if(key<winner)winner=key;
    }
'''+body[end:]

def firmware(root):
    base=Path(root)/'fast'
    stamp=base/'done.json'
    if stamp.exists():
        rec=json.loads(stamp.read_text())
        require(sha(rec['bin'])==rec['hash'] and Path(rec['source']).read_text()==short(),'fast drift')
        return rec
    r=Run(base/('try%d'%len(list(base.glob('try*')))))
    src=r.d/'guest.c'
    src.write_text(short())
    b=r.d/'guest.bin'
    r.call('compile','zig','cc','-target','riscv32-freestanding','-mcpu=generic_rv32','-mabi=ilp32',
           '-ffreestanding','-nostdlib','-fno-stack-protector','-fno-unroll-loops','-O3',
           '-mno-relax','-fomit-frame-pointer','-g0','-DUNROLL=8',f'-DCOUNT={COUNT}',f'-DSCREEN={SCREEN}',
           '-Wl,-T,src/link.ld','src/start.S',src,'-o',r.d/'guest.elf')
    r.call('extract','python3','-B','tools/flat.py',r.d/'guest.elf',b)
    rec=dict(bin=str(b),hash=sha(b),source=str(src))
    save(stamp,rec)
    return rec

def simulator(root):
    base=Path(root)/'early'
    core=qualify(root,'u')
    src=Path(core['exe']).parent.parent
    altered=(src/'sim.cpp').read_text().replace('n==10 &&','n==8 &&')
    require('n==8 &&' in altered,'monitor')
    stamp=base/'done.json'
    if stamp.exists():
        rec=json.loads(stamp.read_text())
        require(sha(rec['exe'])==rec['hash'] and Path(rec['monitor']).read_text()==altered,'fast sim drift')
        return rec
    r=Run(base/('try%d'%len(list(base.glob('try*')))))
    sim=r.d/'sim.cpp'
    sim.write_text(altered)
    obj=r.d/'obj'
    r.call('build','verilator','--cc','--exe','--build','--savable','-j','1','-DRISCV_FORMAL',
           '-Wno-fatal','--top-module','system','--Mdir',obj,src/'system.v',src/'extension.v',
           'vendor/picorv32.v',sim,timeout=120)
    exe=obj/'Vsystem'
    rec=dict(exe=str(exe),hash=sha(exe),monitor=str(sim))
    save(stamp,rec)
    return rec

def early(r,core,fw,rows):
    image=r.d/'image.bin'
    # Keep all input words in place and change only the firmware and event count.
    image.write_bytes(ram_image(Path(fw['bin']).read_bytes(),rows,255))
    snap=r.d/'checkpoint'
    exe=core['exe']
    require(r.call('boot',exe,snap,-1,0,image).startswith('S '),'quick boot')
    out=r.call('m3',exe,snap,3,5000000,r.d/'m3.ops',timeout=20)
    ops=(r.d/'m3.ops').read_bytes()
    lines=out.splitlines()
    require(len(lines)==11 and lines[-1].startswith('M ') and len(ops)==64*28,'quick size')
    expected=oracle(rows)
    i=expected['race'][0]
    trace=expected['trace'][:9]+[(7,(i<<24)+expected['short'][i])]
    require([tuple(map(int,l.split()[1:3])) for l in lines[:-1]]==trace,'quick semantics')
    times=[int(l.split()[3]) for l in lines[:-1]]
    require(times[-1]==int(lines[-1].split()[1]) and int(lines[-1].split()[6])==64,'quick time')
    return dict(cycles=times[-1],choice=i,ops=digest(ops),checkpoint=sha(snap),image=sha(image),
                firmware=fw['hash'],events=times)
