"""Transposed layout and measurement for the second pilot and the locked study."""
import hashlib,json,struct,sys
from pathlib import Path
from ring.compiler import array,header
from ring.rules.logic import canonical,rtl
from ring.rules.oracle import GROUPS,validate,truth,evaluate
from ring.measure import Run,save,sha,require,route,ALL,LIMITS,parse,match

def pack(xs):
    require(0<len(xs)<=4 and all(0<=x<256 for x in xs),'lane values')
    return sum(((x>>i)&1)<<(4*i+lane) for lane,x in enumerate(xs) for i in range(8))

def payload(t,depth):
    validate(t)
    require(type(depth) is int and 1<=depth<=16,'depth')
    return struct.pack('<12I',depth,*[pack([t[x] for x in xs]) for _,xs in GROUPS])

def generate(prefix):
    # Keep the same canonical expression library as the byte-major pilot.
    text=header(prefix)
    fields={'start':array('U','start',[pack(xs) for _,xs in GROUPS]),
            'mask':array('U','mask',[pack([255]*len(xs)) for _,xs in GROUPS])}
    for name,new in fields.items():
        old,=[ln for ln in text.splitlines() if ln.startswith('static const U '+name+'[]')]
        text=text.replace(old,new)
    return text

def generate_rtl(ids):
    text=rtl(ids)
    lines=text.splitlines()
    mapped={'L':'{C[27:0],C[31:28]}','R':'{C[3:0],C[31:4]}'}
    for name,new in mapped.items():
        old,=[s for s in lines if s.startswith('wire [31:0] '+name+'=')]
        text=text.replace(old,'wire [31:0] '+name+'='+new+';')
    return text

def generate_monitor():
    text=Path('ring/design/sim.cpp').read_text()
    before,body=text.split('        unsigned lo=j&~7u;')
    _,after=body.split('        unsigned index=')
    return before+'        unsigned l=(j+28)&31,r=(j+4)&31;\n        unsigned index='+after

def compile_fw(r,prefix,mode='swar',assembly=False):
    require(mode in ('swar','byte','swar-screen','byte-screen','swar-full'),'firmware mode')
    opts=(['-DBYTE_LOOKUP'] if mode.startswith('byte') else [])+(['-DSCREEN'] if 'screen' in mode else [])+(['-DFULL'] if 'full' in mode else [])
    (r.d/'bank.h').write_text(generate(prefix))
    dest=r.d/'guest'
    args=['zig','cc','-target','riscv32-freestanding','-mcpu=generic_rv32','-mabi=ilp32',
          '-ffreestanding','-nostdlib','-fno-stack-protector','-fno-unroll-loops','-O3',
          '-mno-relax','-fomit-frame-pointer','-g0','-I'+str(r.d),*opts]
    r.call('compile',*args,'-Wl,-T,src/link.ld','src/start.S','ring/packed/search.c','-o',str(dest)+'.elf')
    if assembly:r.call('assembly',*args,'-S','ring/packed/search.c','-o',str(dest)+'.s')
    r.call('extract','python3','-B','tools/flat.py',str(dest)+'.elf',str(dest)+'.bin')
    save(r.d/'firmware.json',dict(prefix=prefix,mode=mode,sha=sha(str(dest)+'.bin'),size=(r.d/'guest.bin').stat().st_size))
    return r.d/'guest.bin'

def hardware(r,ids,seeds):
    import time
    ids=canonical(ids)
    start=time.monotonic()
    v=r.d/'extension.v';v.write_text(generate_rtl(ids))
    codegen=time.monotonic()-start
    bits=sum(1<<x for x in ids)
    cmd=f"read_verilog {v} ring/packed/spec.v; chparam -set legal 256'h{bits:064x} contract; prep -top contract -flatten; opt; techmap; opt; abc -g AND; sat -verify -prove mismatch 0 -show-inputs -dump_json {r.d}/counterexample.json"
    log=r.call('proof','yosys','-p',cmd,timeout=60)
    require('SAT proof finished - no model found: SUCCESS!' in log,'proof unresolved')
    sim=r.d/'sim.cpp';sim.write_text(generate_monitor())
    obj=r.d/'obj'
    r.call('verilate','verilator','--cc','--exe','--build','--savable','-j','1','-DRISCV_FORMAL',
           '-Wno-fatal','--top-module','system','--Mdir',obj,'rtl/system.v',v,'vendor/picorv32.v',sim,timeout=120)
    exe=obj/'Vsystem'
    rows=route(r,seeds) if seeds else []
    fits=bool(rows) and all(row['mhz']>=25 and all(row[k]<=cap for k,cap in LIMITS.items()) for row in rows)
    data=dict(ids=list(ids),routes=rows,fits=fits,exe=str(exe),exe_sha=sha(exe),rtl_sha=sha(v),codegen_s=codegen)
    save(r.d/'hardware.json',data)
    return data

def score(t,known,depth,mode):
    order=list(range(256))
    if 'screen' in mode:
        def coarse(id):
            p=truth([*known,id],depth)
            return sum((p[x]^t[x]).bit_count() for x in GROUPS[0][1])
        m=min(order,key=coarse)
        order[0],order[m]=order[m],order[0]
    result=evaluate(t,known,depth,'full' not in mode,order)
    result['mode']=mode
    return result

def checkpoint(r,core,fw,t,depth,prefix):
    validate(t)
    require(sha(core['exe'])==core['exe_sha'],'executable modified')
    cfg=json.loads((Path(fw).parent/'firmware.json').read_text())
    require(cfg['prefix']==list(prefix) and cfg['sha']==sha(fw),'prefix or firmware mismatch')
    code=Path(fw).read_bytes()
    require(0<len(code)<0x6800,'firmware outside region')
    image=code.ljust(0x6800,b'\0')+payload(t,depth)
    im=r.d/'image.bin'
    im.write_bytes(image.ljust(32768,b'\0'))
    tmp=r.d/'state.tmp'
    log=r.call('boot',core['exe'],tmp,-1,0,im)
    require(log.startswith('S ') and tmp.stat().st_size>=32768,'invalid snapshot')
    tmp.replace(r.d/'checkpoint')
    meta=dict(hw=core['ids'],exe=core['exe_sha'],prefix=list(prefix),depth=depth,
              checkpoint=sha(r.d/'checkpoint'),firmware=sha(fw),image=sha(im),truth=sha_bytes(t),mode=cfg['mode'])
    save(r.d/'initial.json',meta)
    return meta

def sha_bytes(b):return hashlib.sha256(b).hexdigest()

def check_log(log,oracle,prefix,depth,mode,budget):
    from ring.measure import expected_events
    events,m=parse(log)
    c,start,end,ret,acc,custom,reads,writes,fetch,waits=m
    gold=expected_events(oracle)
    require([e[:2] for e in events]==gold[:len(events)],'wrong proposal, score or decision')
    complete=len(events)==len(gold)
    require(c<=budget and ((c==events[-1][2] and acc==custom) if complete else c==budget),'deadline')
    active=len(prefix) if mode in (1,3) else max(0,len(prefix)-1) if mode==2 else 0
    screen=int('screen' in oracle['mode'])
    factor=active*(depth-1)+depth*(mode==3)
    seen=active*11+screen*256*factor
    for j,e in enumerate(events[1:257]):
        seen+=(oracle['bounds'][j][2]-screen)*factor
        require(seen==e[4],'incorrect execution count')
    require(mode!=0 or not acc,'software entered PCPI')
    if complete:require(seen==custom,'missing retirement')
    return dict(mode=mode,budget=budget,cycles=c,start=start,ret=ret,custom=custom,
        reads=reads,writes=writes,fetch=fetch,waits=waits,complete=complete,
        winner=oracle['id'] if complete else None,loss=oracle['loss'] if complete else None,
        candidates=min(256,len(events)-1),semantic=sha_bytes(json.dumps([e[:2] for e in events]).encode()))

def arm(r,core,state,label,mode,budget,oracle):
    snap=r.d/'checkpoint'
    require(sha(snap)==state['checkpoint'] and state['exe']==core['exe_sha'],'fork mismatch')
    require(state['mode']==oracle['mode'] and mode in range(4),'policy')
    enabled=set(state['prefix'] if mode==1 else state['prefix'][:-1] if mode==2 else ALL if mode==3 else [])
    require(enabled<=set(core['ids']),'opcode unavailable')
    f=r.d/(label+'.ops')
    log=r.call(label,core['exe'],snap,mode,budget,f,timeout=90)
    info=check_log(log,oracle,state['prefix'],state['depth'],mode,budget)
    require(f.stat().st_size==28*info['custom'],'transaction width')
    previous=-1;counts={}
    for issue,retire,pc,op,x,y,z in struct.iter_unpack('<7I',f.read_bytes()):
        id=(op>>25)|((op>>5)&128)
        require(previous<issue<retire<=info['cycles'] and id in enabled and op&0x607f==0x2b,'transaction')
        previous=retire
        counts[id]=counts.get(id,0)+1
    if info['complete']:
        per=11+oracle['groups']*(state['depth']-1)
        gold={x:per for x in (state['prefix'] if mode in (1,3) else state['prefix'][:-1] if mode==2 else [])}
        if mode==3:
            for i,loss,g,take in oracle['bounds']:gold[i]=gold.get(i,0)+g*state['depth']
        require(counts==gold,'per-rule counts')
    info['ops_sha']=sha(f);info['checkpoint']=state['checkpoint']
    save(r.d/(label+'.json'),info)
    return info
