"""Measured sensitivity to zero through 64 extra wait cycles per inherited update."""
import sys,json,struct,tempfile,zipfile,time
from pathlib import Path
from ring.results.archive import Archive
from ring.results.export import put
from ring.packed.backend import generate_monitor,generate_rtl,ALL,Run,save,sha,require
from ring.packed.study import load

DELAYS=(0,1,4,8,16,32,64)
def write_sources(d):
    system=Path('rtl/system.v').read_text()
    system=system.replace('module system(input clk,','module system(input [6:0] extra,input clk,')
    system=system.replace('extension unit0(resetn,request,op,','adapter delayed(clk,resetn,request,extra,op,')
    (d/'system.v').write_text(system)
    (d/'extension.v').write_text(generate_rtl(ALL))
    cc=generate_monitor().replace('argc==5','argc==6').replace('Vsystem s;','Vsystem s; s.extra=0;')
    cc=cc.replace('s.mode=mode;s.eval();','s.mode=mode;s.extra=atoi(argv[5]);s.eval();')
    cc=cc.replace('bool timed=false;', '''bool timed=false;
    unsigned held=0, savedA=0,savedB=0,savedI=0, prev=0,gaps=0;''')
    cc=cc.replace('if(s.pending)waits++;','''if(s.pending){
                waits++;
                if(!held){savedA=s.pa;savedB=s.pb;savedI=s.pi;}
                need(savedA==s.pa && savedB==s.pb && savedI==s.pi,"unstable stall");
                held++;
            }else if(held)need(s.accepted && s.pa==savedA && s.pb==savedB && s.pi==savedI,"request lost");''')
    cc=cc.replace('acc++;a=s.pa;', '''need(held==s.extra,"wrong service delay");
                held=0;acc++;a=s.pa;''')
    cc=cc.replace('ret++;','unsigned gap=c-prev;prev=c;ret++;')
    cc=cc.replace('custom++;','custom++;gaps+=gap;')
    cc=cc.replace('need(!waits,"unhandled stall");','''need(waits==custom*s.extra,"wait total");
                printf("G %u %u %u\\n",gaps,custom,waits);''')
    (d/'sim.cpp').write_text(cc)

def build(r):
    write_sources(r.d)
    obj=r.d/'obj'
    r.call('build','verilator','--cc','--exe','--build','--savable','-j','1','-DRISCV_FORMAL',
           '-Wno-fatal','--top-module','system','--Mdir',obj,r.d/'system.v',r.d/'extension.v',
           'ring/latency/adapter.v','vendor/picorv32.v',r.d/'sim.cpp',timeout=120)
    return obj/'Vsystem'

def compare(log,ref,expected_ops,measured_ops,delay):
    lines=log.splitlines()
    tag,gaps,N,waits=lines[-2].split()
    require(tag=='G' and int(waits)==int(N)*delay,'wait count')
    meta=lines[-1].split()
    require(meta[0]=='M' and int(meta[6])==int(N) and int(meta[-1])==int(waits),'metadata')
    events=[list(map(int,s.split()[1:])) for s in lines[:-2]]
    require(len(events)==len(ref)==258 and events[-1][2]==int(meta[1]),'emission')
    err=[]
    for v,w in zip(events,ref):
        require(v[:2]+v[3:]==w[:2]+w[3:],'output or instruction stream changed')
        err.append(v[2]-(w[2]+delay*w[4]))
    require(len(expected_ops)==len(measured_ops)==28*int(N),'op count')
    base=struct.iter_unpack('<7I',expected_ops)
    new=struct.iter_unpack('<7I',measured_ops)
    op_error=0
    for j,(x,y) in enumerate(zip(base,new),1):
        require(x[2:]==y[2:],'operand or instruction drift')
        op_error=max(op_error,abs(y[0]-x[0]-j*delay),abs(y[1]-x[1]-j*delay))
    return dict(extra=delay,cycles=events[-1][2],ops=int(N),waits=int(waits),retirement_gaps=int(gaps),
                terminal_error=err[-1],max_error=max(map(abs,err)),sum_abs_error=sum(map(abs,err)),op_max_error=op_error)

def run(bundle,root):
    a=Archive(bundle)
    root=Path(root)
    root.mkdir(exist_ok=True,parents=True)
    identity={p:sha(p) for p in [bundle,'ring/latency/run.py','ring/latency/adapter.v','ring/protocol/latency.md',
              'ring/packed/backend.py','rtl/system.v','ring/design/sim.cpp','vendor/picorv32.v']}
    spec=root/'inputs.json'
    if spec.exists():require(load(spec)==identity,'changed sources')
    else:save(spec,identity)
    stamp=root/'build.json'
    if not stamp.exists():
        r=Run(root/('build%d'%len(list(root.glob('build*')))))
        exe=build(r)
        save(stamp,dict(exe=str(exe),digest=sha(exe)))
    core=load(stamp)
    require(sha(core['exe'])==core['digest'],'changed executable')
    rows=[]
    for row in a.rows:
        if row['stage']!=1:continue
        seed=row['seed']
        folder=root/f'p{seed}'
        mark=folder/'done.json'
        if not mark.exists():
            q=Run(folder/('try%d'%len(list(folder.glob('try*')))))
            old=f'p{seed}/g1/search/fork/'
            ram=q.d/'image.bin';snap=q.d/'checkpoint'
            ram.write_bytes(a.raw(old+'image.bin'))
            q.call('boot',core['exe'],snap,-1,0,ram,0)
            records=[]
            for mode,L in [(1,d) for d in DELAYS]+[(0,64)]:
                key=('on' if mode else 'off')
                label=key+str(L)
                ops=q.d/(label+'.ops')
                text=q.call(label,core['exe'],snap,mode,50000000,ops,L)
                ref,_=a.trace(old+'fixed_'+key)
                data=compare(text,ref,a.ops(seed) if mode else b'',ops.read_bytes(),L)
                if not L or not mode:
                    replay='\n'.join(s for s in text.splitlines() if not s.startswith('G '))+'\n'
                    require(replay.encode()==a.raw(old+'fixed_'+key+'.out'),'anchor trace')
                records.append(dict(seed=seed,mode=mode,**data))
            save(mark,dict(attempt=q.d.name,sha={p.name:sha(p) for p in q.d.iterdir()},records=records))
        doc=load(mark)
        for k,h in doc['sha'].items():require(sha(folder/doc['attempt']/k)==h,'altered latency trace')
        rows+=doc['records']
    save(root/'records.json',rows)
    print('Runs',len(rows),'max event error',max(r['max_error'] for r in rows),'max op error',max(r['op_max_error'] for r in rows))

def package(root,destination):
    base=Path(root)
    with zipfile.ZipFile(destination,'x') as z:
        for key in ['records.json','inputs.json','build.json']:put(z,key,(base/key).read_bytes())
        put(z,'build-events.jsonl',(Path(load(base/'build.json')['exe']).parent.parent/'events.jsonl').read_bytes())
        for p in sorted(base.glob('p*/done.json')):
            d=load(p); prefix=p.parent.name+'/'
            put(z,prefix+'done.json',p.read_bytes())
            for name,h in d['sha'].items():
                f=p.parent/d['attempt']/name
                require(h==sha(f),'raw latency archive')
                if name.endswith(('.out','events.jsonl')):put(z,prefix+name,f.read_bytes())
if __name__=='__main__':
    if sys.argv[1]=='pack':package(*sys.argv[2:])
    else:run(*sys.argv[1:])
