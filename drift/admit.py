"""Qualification of the remapped RTL. The netlist itself is never the simulator."""
import sys,json,time
from .sweep import Path,read,require,Run,save,sha,source,system,select,ALL,D
from .bank import create,cpp,prove_mapped
from .build import build,monitor,prove
from .units import tree

def extra(base,k):
    directory=Path(base)/'qualified'/k
    stamp=directory/'done.json'
    placement=read(Path(base)/'sweep'/k/'done.json')
    require(placement['fits'] and placement['inputs']['source']==source(k),'source mismatch')
    expected={f:sha(f) for f in ('drift/admit.py','drift/bank.py','drift/build.py','drift/proof.v','ring/design/sim.cpp','vendor/picorv32.v','rtl/system.v')}
    if stamp.exists():
        doc=read(stamp)
        require(doc['inputs']==expected,'qualified build changed')
        for f,h in doc['files'].items():require(sha(directory/f)==h,'qualified receipt')
        return doc
    r=Run(directory/('try%d'%len(list(directory.glob('try*')))))
    for name,body in [('extension.v',source(k)),('system.v',system()),
                      ('sim.cpp',monitor('d') if k=='u' else cpp(k))]:
        (r.d/name).write_text(body)
    # The all-parallel unit accepts exactly opcodes 0..7. Reuse the independent
    # distance spec with a zero service delay and no opcode 8.
    if k=='u':
        ref=Path('drift/proof.v').read_text().replace('@MASK@','255').replace('@DELAY@','0')
        (r.d/'contract.v').write_text(ref.replace('@SUM@',tree(list(range(32))).replace('v[','different[')))
        job=r.d/'check.sby'
        job.write_text(f"""[options]
mode bmc
depth 16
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
        require('DONE (PASS, rc=0)' in log,'unresolved')
    else:prove_mapped(r,k)
    obj=r.d/'obj'
    r.call('build','verilator','--cc','--exe','--build','--savable','-j','1','-DRISCV_FORMAL',
           '-Wno-fatal','--top-module','system','--Mdir',obj,r.d/'system.v',r.d/'extension.v',
           'vendor/picorv32.v',r.d/'sim.cpp',timeout=120)
    exe=obj/'Vsystem'
    files={str(p.relative_to(directory)):sha(p) for p in [*r.d.iterdir(),exe] if p.is_file()}
    doc=dict(kind=k,attempt=r.d.name,inputs=expected,proof='PASS',routes=placement['routes'],
             fits=True,files=files,exe=str(exe))
    save(stamp,doc)
    print('Admitted',k,flush=True)
    return doc

def qualify(root,k):
    old=Path(root)/'cores'/k/'done.json'
    if old.exists() and read(old)['fits']:
        check=create if k.startswith(('m','n')) else build
        doc=check(old.parent.parent,k)
        r=old.parent/doc['attempt']
        require((r/'extension.v').read_text()==source(k) and (r/'system.v').read_text()==system(),'RTL drift')
        return doc
    return extra(root,k)
if __name__=='__main__':
    root=Path(sys.argv[1])
    for k in select(root):qualify(root,k)
