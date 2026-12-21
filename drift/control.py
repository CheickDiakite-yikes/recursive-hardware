"""Out-of-family red team fixed comparators. Keep these outside the locked estimate."""
from .units import Path,sys,Run,save,sha,system,unit,require,fits
from .build import prove,monitor
from .execute import firmware,replay,oracle
from .sweep import route_one,read
from .metrics import extract,ideal_cost
from .data import synthetic

def prepare(root,k):
    base=root/'controls'/k
    stamp=base/'done.json'
    if stamp.exists():return read(stamp)
    r=Run(base/'trial')
    src=unit(k)
    if k=='s1':
        # A slow one-start bank is an area-only screen unless it could fit.
        require('count' in src,'missing counter')
    (r.d/'extension.v').write_text(src)
    (r.d/'system.v').write_text(system())
    net=r.d/'net.json'
    r.call('synth','yosys','-p',f'read_verilog vendor/picorv32.v {r.d}/extension.v {r.d}/system.v; synth_ecp5 -nowidelut -top system -json {net}',timeout=90)
    rows=[route_one(r,net,j) for j in [7,19,41]]
    ok=fits(rows)
    exe=None
    state='area only'
    if ok and k.startswith('d'):
        state=prove(r,k)
        (r.d/'sim.cpp').write_text(monitor(k))
        obj=r.d/'obj'
        r.call('build','verilator','--cc','--exe','--build','--savable','-j','1','-DRISCV_FORMAL',
               '-Wno-fatal','--top-module','system','--Mdir',obj,r.d/'system.v',r.d/'extension.v',
               'vendor/picorv32.v',r.d/'sim.cpp',timeout=120)
        exe=str(obj/'Vsystem')
    doc=dict(kind=k,routes=rows,proof=state,exe=exe,fits=ok,source=sha(r.d/'extension.v'))
    save(stamp,doc)
    print(k,rows[0]['TRELLIS_COMB'],state,flush=True)
    return doc

def challenge(root):
    root=Path(root)
    fw=firmware(root/'fw',8)
    dev=read('drift/evidence/dev.json')['records']
    for k in ['d17','d017','s1','d01']:
        core=prepare(root,k)
        if core['proof']!='PASS':continue
        for i,doc in enumerate(dev):
            s=71+i//12;j=i%12
            obs=synthetic(s,j//3,j%3,'fit')
            gold=ideal_cost(extract(doc),['d'+j for j in k[1:]])
            folder=root/'controls'/k/doc['key']
            if not (folder/'result.json').exists():
                q=Run(folder)
                result=replay(q,core,fw,obs,[2])
                save(q.d/'result.json',dict(expected=gold,measured=result['2']['cycles'],result=result))
            x=read(folder/'result.json')
            require(x['measured']==gold,'nonadditive')
    print('Controls complete',flush=True)
if __name__=='__main__':challenge(sys.argv[1])
