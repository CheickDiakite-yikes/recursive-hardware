import json,sys
from pathlib import Path
from ring.packed.backend import Run,require,save,sha,LIMITS
from ring.latency.run import write_sources
from ring.packed.study import load

WIDTHS=(16,8,4,2,1)
def make(r,w):
    require(w in WIDTHS,'width')
    v=r.d/'extension.v'
    s=r.d/'system.v'
    sim=r.d/'sim.cpp'
    write_sources(r.d)
    v.write_text(Path('ring/folded/unit.v').read_text().replace('@WIDTH@',str(w)))
    s.write_text(Path('rtl/system.v').read_text().replace('extension unit0(resetn,','extension unit0(clk,resetn,'))
    sim.write_text(sim.read_text().replace('s.extra=0;','').replace('s.extra=atoi(argv[5]);','').replace('s.extra',str(32//w-1)+'u'))
    proof=r.d/'proof.v'
    proof.write_text(Path('ring/folded/proof.v').read_text().replace('@PERIOD@',str(32//w)))
    spec=r.d/'check.sby'
    spec.write_text(f"""[options]
mode bmc
depth {32//w+3}
[engines]
smtbmc bitwuzla
[script]
read -formal extension.v proof.v
prep -top proof
[files]
{v}
{proof}
""")
    log=r.call('bmc','sby','-d',r.d/'bmc',spec,timeout=70)
    require('DONE (PASS, rc=0)' in log,'proof unresolved')
    obj=r.d/'obj'
    r.call('build','verilator','--cc','--exe','--build','--savable','-j','1','-DRISCV_FORMAL',
           '-Wno-fatal','--top-module','system','--Mdir',obj,s,v,'vendor/picorv32.v',sim,timeout=120)
    net=r.d/'net.json'
    r.call('synth','yosys','-p',f'read_verilog vendor/picorv32.v {v} {s}; synth_ecp5 -top system -json {net}',timeout=120)
    routes=[]
    for seed in (7,19,41):
        rpt=r.d/f'route{seed}.json'
        r.call('pnr'+str(seed),'nextpnr-ecp5','--25k','--package','CABGA381','--speed','6','--freq','25','--seed',seed,
             '--threads','1','--json',net,'--report',rpt,'--timing-allow-fail','--lpf-allow-unconstrained',timeout=180)
        rep=load(rpt)
        f,=rep['fmax'].values()
        util={k:v['used'] for k,v in rep['utilization'].items()}
        routes.append(dict(seed=seed,mhz=f['achieved'],**util))
    fits=all(x['mhz']>=25 and all(x[k]<=cap for k,cap in LIMITS.items()) for x in routes)
    exe=obj/'Vsystem'
    print('Width',w,'cells',routes[0]['TRELLIS_COMB'],'FF',routes[0]['TRELLIS_FF'],'fit',fits,flush=True)
    return dict(exe=str(exe),exe_sha=sha(exe),rtl=sha(v),system=sha(s),fits=fits,routes=routes)

def build(root):
    root=Path(root)
    root.mkdir(parents=True,exist_ok=True)
    p=root/'sources.json'
    sources={x:sha(x) for x in ['ring/folded/'+s for s in ('unit.v','proof.v','build.py')]+['rtl/system.v',
           'vendor/picorv32.v','ring/latency/run.py','ring/design/sim.cpp','ring/packed/backend.py']}
    if p.exists():require(load(p)==sources,'build drift')
    else:save(p,sources)
    for w in WIDTHS:
        h=root/f'w{w}'
        stamp=h/'build.json'
        if stamp.exists():
            data=load(stamp)
            require(data['exe_sha']==sha(data['exe']),'simulator changed')
            continue
        r=Run(h/('attempt%d'%len(list(h.glob('attempt*')))))
        save(stamp,make(r,w))
if __name__=='__main__':build(sys.argv[1])
