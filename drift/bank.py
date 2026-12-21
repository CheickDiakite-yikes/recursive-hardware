"""Retain the original build receipts while verifying reindexed time-sharing banks."""
from .build import inputs,monitor
from .units import *
from .remap import mapped,delayed
from .layout import variant,offsets

def source(k):
    return mapped(k) if k[0] in 'mn' else variant(k)

def delays(k):
    return delayed(k) if k[0] in 'mn' else offsets(k)

def contract(k):
    wait=''.join(f"id=={i} ? 4'd{d} : " for i,d in enumerate(delays(k)))+"4'd0"
    return Path('drift/proof.v').read_text().replace('@MASK@','511' if k[0] in 'mn' else '255').replace(
        'id==8?0:(id & @DELAY@)',wait).replace('@SUM@',tree(list(range(32))).replace('v[','different['))

def cpp(k):
    template=monitor('s2')
    body=','.join(map(str,delays(k)+[0]))
    require('id==8?0:(id&3)' in template,'monitor source drift')
    return template.replace('unsigned id=s.pi>>25;',f'unsigned id=s.pi>>25; constexpr unsigned lat[]={{{body}}}; need(id<9,"id");').replace('id==8?0:(id&3)','lat[id]')

def prove_mapped(r,k,broken=False):
    (r.d/'contract.v').write_text(contract(k))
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
    state='FAIL' if broken else 'PASS'
    require(f'DONE ({state}, rc=0)' in log,'unresolved')
    require(bool(list(r.d.glob('check/engine_0/*.vcd')))==broken,'witness state')
    return state

def create(root,k):
    base=Path(root)/k
    stamp=base/'done.json'
    version={**inputs(),**{f:sha(f) for f in ['drift/bank.py','drift/layout.py','drift/remap.py']}}
    if stamp.exists():
        doc=json.loads(stamp.read_text())
        require(doc['inputs']==version,'bank drift')
        for f,h in doc['files'].items():require(sha(base/f)==h,'changed bank')
        return doc
    import shutil
    require(shutil.disk_usage('.').free>6*1024**3,'disk reserve')
    r=Run(base/('try%d'%len(list(base.glob('try*')))))
    for name,body in [('extension.v',source(k)),('system.v',system()),('sim.cpp',cpp(k))]:
        (r.d/name).write_text(body)
    rows=route(r,[7])
    ok=fits(rows)
    print(k,rows[0]['TRELLIS_COMB'],ok,flush=True)
    exe=None
    proof='not admitted'
    if ok:
        proof=prove_mapped(r,k)
        for seed in (19,41):
            rpt=r.d/f'route{seed}.json'
            r.call('pnr'+str(seed),'nextpnr-ecp5','--25k','--package','CABGA381','--speed','6','--freq','25',
                   '--seed',seed,'--threads','1','--json',r.d/'net.json','--report',rpt,'--timing-allow-fail','--lpf-allow-unconstrained',timeout=90)
            obj=json.loads(rpt.read_text())
            f,=obj['fmax'].values()
            rows.append(dict(seed=seed,mhz=f['achieved'],**{m:obj['utilization'][m]['used'] for m in LIMITS}))
        ok=fits(rows)
    if ok:
        obj=r.d/'obj'
        r.call('build','verilator','--cc','--exe','--build','--savable','-j','1','-DRISCV_FORMAL',
               '-Wno-fatal','--top-module','system','--Mdir',obj,r.d/'system.v',r.d/'extension.v',
               'vendor/picorv32.v',r.d/'sim.cpp',timeout=120)
        exe=str(obj/'Vsystem')
    names=[p for p in r.d.iterdir() if p.is_file()]
    if exe:names.append(Path(exe))
    doc=dict(kind=k,inputs=version,proof=proof,routes=rows,fits=ok,exe=exe,
             attempt=r.d.name,files={str(p.relative_to(base)):sha(p) for p in names})
    save(stamp,doc)
    return doc

if __name__=='__main__':
    for k in sys.argv[2:]:create(sys.argv[1],k)
