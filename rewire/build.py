"""Dispatch a guest decision before emitting its successor RTL."""
import sys,time
from pathlib import Path
from tools.record import save,sha,require
from shared.stage import stage
from .fabric import BASE,route
from .device import system,wires,program
from .model import job,initial,image
from .verify import verify
from .proof import prove
FILES=BASE+['src/start.S','src/link.ld','tools/flat.py','rewire/guest.c','rewire/bench.cpp',
            'rewire/model.py','rewire/device.py','rewire/build.py','rewire/verify.py','rewire/proof.py']

def firmware(r):
    elf=r.d/'guest.elf'
    r.call('compiler','zig','cc','-target','riscv32-freestanding','-mcpu=generic_rv32','-mabi=ilp32',
           '-ffreestanding','-nostdlib','-fno-stack-protector','-O3','-mno-relax','-fomit-frame-pointer',
           '-g0','-Wl,-T,src/link.ld','src/start.S','rewire/guest.c','-o',elf)
    r.call('flat','python3','-B','tools/flat.py',elf,r.d/'guest.bin')
    return dict(firmware=sha(r.d/'guest.bin'))


def build(r,rows,seeds):
    started=time.perf_counter_ns()
    rtl=program() if rows is None else wires(rows)
    (r.d/'extension.v').write_text(rtl)
    gen=time.perf_counter_ns()-started
    prove(r,rows)
    result=route(r,rtl,seeds,system())
    require(result['fit'],'above cap')
    (r.d/'debug.v').write_text(system(True))
    r.call('simulator','verilator','--cc','--exe','--build','--savable','-j','1','-DRISCV_FORMAL',
           '-Wno-fatal','--top-module','system','--Mdir',r.d/'obj',r.d/'debug.v',r.d/'extension.v',
           'vendor/picorv32.v','rewire/bench.cpp',timeout=180)
    return dict(result,generate_ns=gen)


def play(r,task,exe,fw,limit):
    ram=r.d/'image.bin'
    ram.write_bytes(image(task,fw))
    save(r.d/'input.json',task)
    text=r.call('sim',exe,ram,r.d/'saved',task['order'][0],limit,timeout=30)
    started=time.perf_counter_ns()
    result=verify(task,fw,text,limit)
    return dict(result,audit_ns=time.perf_counter_ns()-started)


def location(root,key,result):return root/key/result['attempt']


def experiment(root,seed,n,steps,seeds,limit):
    inputs={f:sha(f) for f in FILES}
    f=stage(root,'fw',firmware,inputs)
    fw=(location(root,'fw',f)/'guest.bin').read_bytes()
    ctl=stage(root,'fixed',lambda r:build(r,None,seeds),dict(inputs,seeds=seeds))
    control=location(root,'fixed',ctl)/'obj/Vsystem'
    for i in range(n):
        rows=initial(seed,i)
        machines={0:control}
        graphs=[rows]
        accepted=[]
        for g in range(steps+1):
            results=[]
            plans=['f'] if g==0 else ['w','f']+[str(a) for a in range(1,g)]
            from .model import rand
            rand(seed+'order',i,g).shuffle(plans)
            for label in plans:
                fixed=label=='f'
                age=int(label) if label.isdigit() else 0
                exe=control if fixed else machines[g-age]
                key=f'l{i}g{g}'+label
                task=job(seed,i,g+1,rows,fixed)
                if age:task.update(older=accepted[-age:],physical=graphs[-1-age])
                rec=stage(root,key,lambda r:play(r,task,exe,fw,limit),
                          dict(inputs,seed=seed,task=task,exe=sha(exe),limit=limit))
                results.append(rec)
                print(key,rec['tried'],rec['total'],[rec['stats'][str(k)]['search'] for k in range(3)],flush=True)
            require(all(t['next']==results[0]['next'] and t['gate']==results[0]['gate'] for t in results),'different successor')
            if g<steps:
                winner=results[plans.index('w' if g else 'f')]
                rows=winner['next']
                accepted.append(winner['gate'])
                graphs.append(rows)
                key=f'chip{i}_{g+1}'
                board=stage(root,key,lambda r:build(r,rows,seeds),dict(inputs,rows=rows,seeds=seeds))
                machines[g+1]=location(root,key,board)/'obj/Vsystem'


if __name__=='__main__':experiment(Path(sys.argv[1]),'pilot',1,3,[7],400000)
