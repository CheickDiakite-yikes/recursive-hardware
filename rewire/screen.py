"""Fresh trial of a pre-build refusal on the same fixed design. No FPGA re-routing here."""
from pathlib import Path
import json,secrets,sys
from tools.record import require,sha,save
from .model import initial,job,image,digest
from .study import BASE,params
from .verify import verify
from .build import firmware,build,stage,location,FILES

LOCK=BASE/'screen-lock.json'
ROOT=BASE/'screen-seed.json'


def modified():
    g=(BASE/'guest.c').read_text()
    g=g.replace('static U tab', (BASE/'veto.c').read_text()+'\nstatic U tab')
    g=g.replace('    // Produce','    U output[32];\n    // Produce').replace('io[6]=y;','output[j]=y; io[6]=y;')
    return g.replace('io[3]=3;', 'io[3]=3; io[5]=screen(output);')


def compile_screen(r):
    c=r.d/'screen.c'
    c.write_text(modified())
    class Compile:
        d=r.d
        def call(self,k,*args):
            return r.call(k,*(c if x=='rewire/guest.c' else x for x in args))
    return firmware(Compile())


def label(rows):
    live=[(frozenset(i for i,w in enumerate(rows) if w>>j&1),v) for j,v in enumerate(rows) if v]
    nonzero=[x for x in live if x[0]]
    return len(nonzero),len(set(nonzero))


def check_host(rows):
    # Upper bound independent of C code. Enumerate every union for flagged outputs.
    rect=set()
    for j in range(32):
        one=sum(rows[j]<<(32*i) for i in range(32) if rows[i]>>j&1)
        if one:rect.add(one)
    require(len(rect)<=4,'invalid certificate')
    unions={0}
    for r in rect:unions|={x|r for x in unions}
    return len(unions)


def verdict(task,fw,log,changed,limit):
    code=[]
    without=[]
    # The extra output comes after emission, before exit, in every arm.
    marker=None
    for s in log.splitlines():
        tag,*nums=s.split()
        v=list(map(int,nums))
        if tag=='M':marker=None
        if tag=='E' and v[:2]==[3,3]:marker=v[2]
        if tag=='E' and marker!=None and v[0]==5:
            code.append(v[1])
            continue
        without.append(s)
    require((not changed and not code) or (changed and len(code)==3 and len(set(code))==1),'certificate')
    rec=verify(task,fw,'\n'.join(without),limit)
    return rec,code[0] if code else None


def assess(seed,i,logs,images):
    rows=initial(seed,i)
    details=[]
    for g in range(1,4):
        try:t=job(seed,i,g,rows,True)
        except ValueError as e:
            require(str(e)=='not enough distinct candidates','invalid generator')
            break
        a,_=verdict(t,images[0],logs(i,g,0,t),False,400000)
        b,flag=verdict(t,images[1],logs(i,g,1,t),True,400000)
        require((a['next'],a['gate'],a['tried'])==(b['next'],b['gate'],b['tried']),'changed solution')
        rows=b['next']
        n,k=label(rows)
        require((flag>>8)&255==min(n,10) and bool(flag&1)==(n<10 and k<=4),'screen')
        if 4<n<10:require(flag>>16==min(5,k),'distinct count')
        cap=check_host(rows) if flag&1 else None
        details.append(dict(generation=g,base=a['total'],screen=b['total'],delta=b['total']-a['total'],
                       issued=flag&1,live=n,classes=k,upper=cap))
    if len(details)==3:
        try:job(seed,i,4,rows,True);ok=True
        except ValueError as ex:
            require(str(ex)=='not enough distinct candidates','invalid fourth task');ok=False
        require(not(ok and details[-1]['issued']),'false stop')
    else:ok=None
    return dict(i=i,stages=details,next_job=ok)


def run(root):
    p,_=params()
    lock=json.loads(LOCK.read_text())
    draw=json.loads(ROOT.read_text())
    require(draw['lock']==sha(LOCK) and all(sha(f)==v for f,v in lock['sources'].items()),'lock')
    seed=draw['root']
    inputs={f:sha(f) for f in FILES}
    fixed=stage(root,'fixed',lambda r:build(r,None,p['placements']),dict(inputs,seeds=p['placements']))
    exe=location(root,'fixed',fixed)/'obj/Vsystem'
    files=[]
    for name,fn,src in [('fw',firmware,inputs),('screen-fw',compile_screen,lock['sources'])]:
        rec=stage(root,name,fn,src)
        files.append((location(root,name,rec)/'guest.bin').read_bytes())
    save(root/'screen-meta.json',dict(seed=seed,guest=list(map(digest,files)),exe=sha(exe)))
    for i in range(lock['n']):
        def trial(r):
            def invoke(i,g,m,t):
                prefix=f'g{g}m{m}'
                d=r.d/prefix
                d.mkdir()
                img=d/'image.bin'
                img.write_bytes(image(t,files[m]))
                return r.call(prefix,exe,img,d/'pre',t['order'][0],400000,timeout=20)
            return assess(seed,i,invoke,files)
        rec=stage(root,f'check{i:03d}',trial,dict(draw=seed,lock=sha(LOCK),i=i,exe=sha(exe)))
        if i%16==0:print(i,rec['next_job'],flush=True)


if __name__=='__main__':
    if sys.argv[1]=='freeze':
        require(not LOCK.exists(),'locked')
        save(LOCK,dict(n=256,sources={f:sha(f) for f in FILES+['rewire/screen.py','rewire/veto.c','rewire/STOP.md']}))
    elif sys.argv[1]=='draw':
        require(not ROOT.exists(),'drawn')
        save(ROOT,dict(root=secrets.token_hex(32),lock=sha(LOCK)))
    elif sys.argv[1]=='run':run(Path(sys.argv[2]))
