"""Bounded contract checks, whole-core deployment images and checkpointed simulators."""
from .units import Path, sys, json, time, unit, system, route, fits, Run, require, sha, save
from .compact import compact
import shutil

def generate(k):
    if k.startswith('c'):return compact(k[1:])
    return unit(k)

def config(k):
    spec=k.removeprefix('c')
    if spec[0]=='d':return 256+sum(1<<int(d) for d in spec[1:]),0
    return 511,8//int(spec[1])-1

def prove(r,k,broken=False):
    mask,delay=config(k)
    # Independent lane-wise definition and balanced arithmetic expression.
    sums=[f"{{5'b0,different[{i}]}}" for i in range(32)]
    while len(sums)>1:
        sums=[f'({a}+{b})' for a,b in zip(sums[::2],sums[1::2])]
    src=Path('drift/proof.v').read_text().replace('@MASK@',str(mask)).replace('@DELAY@',str(delay)).replace('@SUM@',sums[0])
    (r.d/'contract.v').write_text(src)
    job=r.d/'check.sby'
    job.write_text(f"""[options]
mode bmc
depth 16
{'expect fail' if broken else ''}
[engines]
smtbmc bitwuzla
[script]
read -formal extension.v contract.v
prep -top contract
[files]
{r.d}/extension.v
{r.d}/contract.v
""")
    log=r.call('bmc','sby','-d',r.d/'check',job,timeout=90)
    verdict='FAIL' if broken else 'PASS'
    require(f'DONE ({verdict}, rc=0)' in log,'unresolved proof')
    require(bool(list(r.d.glob('check/engine_0/*.vcd')))==broken,'witness state')
    return verdict

def monitor(k):
    _,delay=config(k)
    src=Path('ring/design/sim.cpp').read_text()
    pre=src[:src.index('    for(unsigned j=0;j<32;j++)')]
    post=src[src.index('int main('):]
    ref="""    need(id<=8,"bad index");
    unsigned errors=0;
    for(unsigned i=0;i<32;++i){
        unsigned taps=0;
        for(int w=-1;w<=1;w++){
            unsigned index=(i+w*(2*id+1))&31u;
            taps+=(x>>index)&1u;
        }
        unsigned prediction=id==8?(x>>i)&1u:taps>=2;
        errors+=prediction^((y>>i)&1u);
    }
    return errors;
}
"""
    post=post.replace('bool timed=false;', 'unsigned held=0,sx=0,sy=0,si=0; bool timed=false;')
    post=post.replace('if(s.pending)waits++;','''if(s.pending){
                if(!held){sx=s.pa;sy=s.pb;si=s.pi;}
                need(sx==s.pa && sy==s.pb && si==s.pi,"changed during wait");
                waits++;held++;
            }else if(held)need(s.accepted && sx==s.pa && sy==s.pb && si==s.pi,"lost request");''')
    post=post.replace('acc++;a=s.pa;',f'''unsigned id=s.pi>>25;
                need(held==(id==8?0:(id&{delay})),"latency");
                held=0;acc++;a=s.pa;''')
    post=post.replace('0x607f','0x707f').replace('n==256 &&','n==10 &&')
    post=post.replace('need(!waits,"unhandled stall");','need(!held,"stalled");')
    return pre+ref+post

def inputs():
    files=['drift/'+n for n in ('build.py','proof.v','units.py','compact.py')]+[
        'tools/record.py','tools/hardware.py','ring/design/sim.cpp','vendor/picorv32.v','rtl/system.v']
    return {f:sha(f) for f in files}

def build(root,k):
    base=Path(root)/k
    base.mkdir(exist_ok=True,parents=True)
    stamp=base/'done.json'
    if stamp.exists():
        data=json.loads(stamp.read_text())
        require(data['inputs']==inputs(),'build source drift')
        for name,h in data['files'].items():require(sha(base/name)==h,'modified build output')
        return data
    require(shutil.disk_usage(base).free>6*1024**3,'disk reserve')
    r=Run(base/f'try{len(list(base.glob("try*")))}')
    for name,body in [('extension.v',generate(k)),('system.v',system()),('sim.cpp',monitor(k))]:
        (r.d/name).write_text(body)
    print('Proof',k,flush=True)
    proof=prove(r,k)
    rows=route(r,[7,19,41])
    ok=fits(rows)
    print(k,rows[0],ok,flush=True)
    exe=None
    if ok:
        obj=r.d/'obj'
        r.call('build','verilator','--cc','--exe','--build','--savable','-j','1','-DRISCV_FORMAL',
               '-Wno-fatal','--top-module','system','--Mdir',obj,r.d/'system.v',r.d/'extension.v',
               'vendor/picorv32.v',r.d/'sim.cpp',timeout=120)
        exe=str(obj/'Vsystem')
    names=[p for p in r.d.iterdir() if p.is_file()]
    if exe:names.append(Path(exe))
    data=dict(kind=k,inputs=inputs(),proof=proof,routes=rows,fits=ok,exe=exe,
              attempt=r.d.name,files={str(p.relative_to(base)):sha(p) for p in names})
    save(stamp,data)
    return data

if __name__=='__main__':
    for k in sys.argv[2:]: build(sys.argv[1],k)
