"""Build, fork and independently check a learned instruction on PicoRV32."""
import gzip,json,random,struct,sys
from pathlib import Path
sys.path.insert(0,'tools')
from record import Run,sha,save,require
from hardware import route
from .rules.logic import rtl,canonical
from .rules.oracle import payload,evaluate,digest
from .feas import prove
from .compiler import compile_fw

ALL=tuple(range(256))
LIMITS=dict(TRELLIS_COMB=2400,TRELLIS_FF=650,DP16KD=16,MULT18X18D=0,ALU54B=0)
def build(r,ids,seeds):
    ids=canonical(ids)
    (r.d/'extension.v').write_text(rtl(ids))
    prove(r,ids)
    obj=r.d/'obj'
    r.call('verilate','verilator','--cc','--exe','--build','--savable','-j','1','-DRISCV_FORMAL',
           '-Wno-fatal','--top-module','system','--Mdir',obj,'rtl/system.v',r.d/'extension.v',
           'vendor/picorv32.v','ring/design/sim.cpp',timeout=120)
    exe=obj/'Vsystem'
    if seeds:
        rows=route(r,seeds)
        fits=all(row['mhz']>=25 and all(row[k]<=cap for k,cap in LIMITS.items()) for row in rows)
    else:
        rows=[];fits=None
    data=dict(ids=list(ids),routes=rows,fits=fits,exe=str(exe),exe_sha=sha(exe),rtl_sha=sha(r.d/'extension.v'))
    save(r.d/'hardware.json',data)
    return data

def checkpoint(r,core,fw,truth,depth,prefix):
    require(sha(core['exe'])==core['exe_sha'],'changed executable')
    image=bytearray(32768)
    code=Path(fw).read_bytes()
    require(0<len(code)<0x6800,'firmware')
    image[:len(code)]=code
    buf=payload(truth,depth)
    image[0x6800:0x6800+len(buf)]=buf
    im=r.d/'image.bin'
    im.write_bytes(image)
    state=r.d/'saved.tmp'
    log=r.call('boot',core['exe'],state,-1,0,im)
    require(log.startswith('S ') and state.stat().st_size>=32768,'missing state')
    state.replace(r.d/'checkpoint')
    meta=dict(hw=core['ids'],exe=core['exe_sha'],prefix=list(prefix),depth=depth,
              checkpoint=sha(r.d/'checkpoint'),firmware=sha(fw),image=sha(im),truth=digest(truth))
    save(r.d/'initial.json',meta)
    return meta

def parse(log):
    events=[];metrics=[]
    for line in log.splitlines():
        k,*fields=line.split()
        v=list(map(int,fields))
        if k=='E':
            require(len(v)==5,'event width')
            events.append(v)
        elif k=='M':metrics.append(v)
        else:raise ValueError('trace format')
    m,=metrics
    c,start,end,ret,accepted,custom,reads,writes,fetch,waits=m
    require(0<c==end-start and 0<ret<=c and fetch>0 and waits==0 and 0<=accepted-custom<=1,'clock or progress')
    require(events and events[0][:3]==[2,0,0] and events[-1][2]<=c,'bad markers')
    for x,y in zip(events,events[1:]):
        require(x[2]<y[2] and x[3]<y[3] and x[4]<=y[4],'time order')
    return events,m

def expected_events(oracle):
    return [[2,0]]+[[3,i<<24|im<<23|k<<16|score] for i,score,k,im in oracle['bounds']]+[[7,oracle['id']<<24|oracle['loss']]]

def validate(log,oracle,prefix,depth,mode,budget):
    events,m=parse(log)
    c,start,end,ret,acc,custom,reads,writes,fetch,waits=m
    gold=expected_events(oracle)
    require([e[:2] for e in events]==gold[:len(events)],'wrong proposal or decision')
    complete=len(events)==len(gold)
    require(c<=budget and ((c==events[-1][2] and acc==custom) if complete else c==budget),'deadline')
    enabled=len(prefix) if mode in (1,3) else max(0,len(prefix)-1) if mode==2 else 0
    expected=enabled*11
    for j,e in enumerate(events[1:257]):
        expected+=oracle['bounds'][j][2]*(enabled*(depth-1)+depth*(mode==3))
        require(expected==e[4],'prefix activation or suffix count')
    require(not (mode==0 and acc),'disabled path used hardware')
    if complete:require(expected==custom,'retirement total')
    return dict(mode=mode,budget=budget,cycles=c,start=start,ret=ret,custom=custom,
        reads=reads,writes=writes,fetch=fetch,waits=waits,complete=complete,
        winner=oracle['id'] if complete else None,loss=oracle['loss'] if complete else None,
        candidates=min(256,len(events)-1))

def arm(r,core,state,label,mode,budget,oracle):
    snap=r.d/'checkpoint'
    require(sha(snap)==state['checkpoint'] and state['exe']==core['exe_sha'],'fork mismatch')
    f=r.d/(label+'.ops')
    log=r.call(label,core['exe'],snap,mode,budget,f,timeout=90)
    info=validate(log,oracle,state['prefix'],state['depth'],mode,budget)
    require(f.stat().st_size==28*info['custom'],'incomplete transaction log')
    ids=set(core['ids'])
    raw=f.read_bytes()
    previous=-1
    for issue,retire,pc,op,x,y,z in struct.iter_unpack('<7I',raw):
        id=(op>>25)|((op>>5)&128)
        require(previous<issue<retire<=info['cycles'] and id in ids and op&0x607f==0x2b,'transaction')
        previous=retire
    info['ops_sha']=sha(f)
    info['checkpoint']=state['checkpoint']
    save(r.d/(label+'.json'),info)
    return info

def match(d,on,off):
    ea,_=parse((d/(on+'.out')).read_text())
    eb,_=parse((d/(off+'.out')).read_text())
    require(len(ea)==len(eb)==258 and [e[:2] for e in ea]==[e[:2] for e in eb],'semantic drift')
    return ea,eb

def paired(r,core,fw,t,depth,prefix,seed,budget,oracle,lower=0):
    meta=checkpoint(r,core,fw,t,depth,prefix)
    order=[('on',1),('off',lower)]
    random.Random(seed).shuffle(order)
    fixed={k:arm(r,core,meta,'fixed_'+k,m,50000000,oracle) for k,m in order}
    match(r.d,'fixed_on','fixed_off')
    timed={k:arm(r,core,meta,'timed_'+k,m,budget,oracle) for k,m in order}
    for k in timed:
        actual,_=parse((r.d/('timed_'+k+'.out')).read_text())
        whole,_=parse((r.d/('fixed_'+k+'.out')).read_text())
        require(actual==[e for e in whole if e[2]<=budget] and
                timed[k]['cycles']==min(fixed[k]['cycles'],budget),'time prefix drift')
    return dict(fixed=fixed,timed=timed)
