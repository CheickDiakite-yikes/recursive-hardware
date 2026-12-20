import hashlib,json,random,struct
from record import sha,save,require,Run,Path
from oracle import validate,verify

def checkpoint(r,exe,fw,ts,known):
    validate(ts)
    image=bytearray(32768)
    code=Path(fw).read_bytes()
    require(0<len(code)<0x6800,'size')
    image[:len(code)]=code
    struct.pack_into('<'+'I'*(1+len(ts)),image,0x6800,len(ts),*ts)
    struct.pack_into('<I',image,0x6800+62*4,known)
    im=r.d/'image.bin'
    im.write_bytes(image)
    snap=r.d/'checkpoint'
    tmp=r.d/'state.tmp'
    result=r.call('save',exe,tmp,-1,0,im)
    require(result.startswith('1 0 ') and tmp.stat().st_size>32768,'no snapshot')
    tmp.replace(snap)
    meta=dict(tasks=ts,inherited=known,checkpoint=sha(snap),image=sha(im),exe=sha(exe),rng='none after task generation')
    save(r.d/'initial.json',meta)
    return meta

def check_metrics(m,mode,n,complete):
    c,start,end,ret,acc,custom,reads,writes,fetch,waits=m
    require(c==end-start and 0<c and 0<ret<=c and fetch>0,'clock/retirement')
    expected=n*(35*bool(mode&3)+175*bool(mode&5))
    require(waits==0 and (acc==custom==expected if complete else custom<=acc<=expected),'dead/stalled instruction')
def arm(r,exe,meta,label,mode,budget=2000000):
    snap=r.d/'checkpoint'
    require(sha(snap)==meta['checkpoint'] and sha(exe)==meta['exe'],'fork drift')
    log=r.call(label,exe,snap,mode,budget)
    trace=[(1,0)]
    times=[]
    ops=[]
    metrics=[]
    for line in log.splitlines():
        k,*vals=line.split()
        vals=list(map(int,vals))
        if k=='E':
            i,v,t=vals
            trace.append((i,v));times.append(t)
        elif k=='X':
            issued,retired,pc,op,a,b,z,rd=vals
            require(op in (1,2,4) and op&mode and z=={1:a,2:a^b,4:a&b}[op].bit_count() and issued<retired and rd!=0,'retirement')
            ops.append(op)
        elif k=='M':metrics.append(vals)
        else:raise ValueError('trace')
    m,=metrics
    complete=trace[-1][0]==7
    require(times and times[0]==0 and times==sorted(set(times)) and m[5]==len(ops),'events')
    require(m[0]<=budget and (times[-1]==m[0] if complete else m[0]==budget),'deadline')
    check_metrics(m,mode,len(meta['tasks']),complete)
    if complete: verify(trace,meta['tasks'],meta['inherited'])
    result=dict(mode=mode,budget=budget,cycles=m[0],retired=m[3],custom=m[5],
        reads=m[6],writes=m[7],fetch=m[8],stalls=m[9],trace=trace,times=times,
        winner=trace[-1][1] if complete else None,checkpoint=meta['checkpoint'],
        semantic_sha=hashlib.sha256(json.dumps(trace).encode()).hexdigest())
    save(r.d/(label+'.json'),result)
    return result

def pair(r,exe,fw,ts,known,enabled,disabled,seed,budget):
    meta=checkpoint(r,exe,fw,ts,known)
    order=[('on',enabled),('off',disabled)]
    random.Random(seed).shuffle(order)
    fixed={l:arm(r,exe,meta,'fixed_'+l,m) for l,m in order}
    require(fixed['on']['semantic_sha']==fixed['off']['semantic_sha'] and fixed['on']['winner'] is not None,'semantic drift')
    timed={}
    for l,m in order:
        a=timed[l]=arm(r,exe,meta,'timed_'+l,m,budget)
        ref=fixed[l]
        require(a['trace']==ref['trace'][:len(a['trace'])] and a['cycles']==min(budget,ref['cycles']),'prefix drift')
    return fixed,timed
