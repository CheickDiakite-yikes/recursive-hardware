"""Three matched routes. Retain the minimum measured footprint for each logical schedule."""
from .units import Path,Run,sha,sys,json,system,unit,save,require,fits,LIMITS
from .remap import mapped
from .challenge import challenger
import time,shutil

M=['s2']+['m'+str(i) for i in range(3,16,2)]
N=['n'+str(i) for i in range(1,16,2)]
D=['d']+['d'+str(i) for i in range(8)]
ALL=['u']+M+N+D

def source(k):
    if k=='u':return challenger('ut')
    if k in M[1:]+N:return mapped(k)
    return unit(k)

def read(p):return json.loads(Path(p).read_text())

def route_one(r,net,seed):
    rpt=r.d/f'route{seed}.json'
    r.call('pnr'+str(seed),'nextpnr-ecp5','--25k','--package','CABGA381','--speed','6','--freq','25',
           '--seed',seed,'--threads','1','--json',net,'--report',rpt,'--timing-allow-fail','--lpf-allow-unconstrained',timeout=90)
    obj=read(rpt)
    f,=obj['fmax'].values()
    return dict(seed=seed,mhz=f['achieved'],**{m:obj['utilization'][m]['used'] for m in LIMITS})

def place(base,k):
    base=Path(base)/k
    stamp=base/'done.json'
    expected=dict(source=source(k),system=system(),cpu=sha('vendor/picorv32.v'),script=sha('drift/sweep.py'))
    if stamp.exists():
        doc=read(stamp)
        require(doc['inputs']==expected,'sweep drift')
        for f,h in doc['files'].items():require(sha(base/f)==h,'sweep receipt')
        return doc
    require(shutil.disk_usage('.').free>6*1024**3,'disk reserve')
    r=Run(base/('try%d'%len(list(base.glob('try*')))))
    (r.d/'extension.v').write_text(source(k))
    (r.d/'system.v').write_text(system())
    net=r.d/'net.json'
    r.call('synth','yosys','-p',f'read_verilog vendor/picorv32.v {r.d}/extension.v {r.d}/system.v; synth_ecp5 -nowidelut -top system -json {net}',timeout=90)
    rows=[]
    for seed in [7,19,41]:
        rows.append(route_one(r,net,seed))
        if not fits(rows):break
    files={str(f.relative_to(base)):sha(f) for f in r.d.iterdir() if f.is_file()}
    data=dict(inputs=expected,kind=k,routes=rows,fits=fits(rows),files=files,attempt=r.d.name)
    save(stamp,data)
    print(k,rows[0]['TRELLIS_COMB'],min(x['mhz'] for x in rows),data['fits'],flush=True)
    return data

def select(root):
    root=Path(root)
    choices={}
    for k in ALL:
        options=[('sweep',place(root/'sweep',k))]
        old=root/'cores'/k/'done.json'
        if old.exists():options.append(('cores',read(old)))
        options=[(prefix,r['routes']) for prefix,r in options if r['fits']]
        if options:
            name,r=min(options,key=lambda t:(max(a['TRELLIS_COMB'] for a in t[1]),-min(a['mhz'] for a in t[1])))
            require(fits(r) and [x['seed'] for x in r]==[7,19,41],'placements')
            choices[k]=dict(mapping=name,cells=max(a['TRELLIS_COMB'] for a in r),mhz=min(a['mhz'] for a in r))
    return choices

if __name__=='__main__':
    start=time.monotonic()
    for k in (sys.argv[2:] or ALL):
        require(time.monotonic()-start<2400,'resume')
        place(Path(sys.argv[1])/'sweep',k)
