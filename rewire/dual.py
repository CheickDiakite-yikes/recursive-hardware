"""Second prospective screen. Check a small closure instead of counting control settings."""
import json,sys,secrets
from pathlib import Path
from tools.record import save,require,sha
from .screen import modified,verdict,label
from .build import FILES,build,stage,location,firmware
from .study import BASE,params,read
from .model import initial,job,image,digest
from .capacity import census

LOCK=BASE/'dual-lock.json'
DRAW=BASE/'dual-seed.json'


def compile_guest(r):
    c=r.d/'dual.c'
    c.write_text(modified().replace((BASE/'veto.c').read_text(),(BASE/'dual.c').read_text()))
    class Compile:
        d=r.d
        def call(self,k,*args):
            return r.call(k,*(c if x=='rewire/guest.c' else x for x in args))
    return firmware(Compile())


def assess(seed,i,get,files):
    graph=initial(seed,i)
    details=[]
    for g in (1,2,3):
        try:t=job(seed,i,g,graph,True)
        except ValueError as e:
            require(str(e)=='not enough distinct candidates','unexpected');break
        rec,_=verdict(t,files[0],get(g,0,t),False,400000)
        graph=rec['next']
        n,k=label(graph)
        row=dict(g=g,live=n,classes=k,first=n<10 and k<=4,simple=n<=4)
        if g==3:
            other,flag=verdict(t,files[1],get(g,1,t),True,400000)
            require((rec['next'],rec['gate'],rec['tried'])==(other['next'],other['gate'],other['tried']),'different winner')
            require(flag>>8&255==min(n,10),'live')
            full=census(graph,range(32))['distinct'] if n<10 else None
            require((flag>>16)==(min(full,24) if n<10 else 0),'capacity')
            require(bool(flag&1)==(n<10 and full<24),'flag')
            row.update(upper=full,issued=flag&1,base=rec['total'],dual=other['total'],delta=other['total']-rec['total'])
            try:job(seed,i,4,graph,True);row['ready']=True
            except ValueError as ex:
                require(str(ex)=='not enough distinct candidates','unexpected failure')
                row['ready']=False
            require(not (row['ready'] and row['issued']),'false stop')
        details.append(row)
    return dict(i=i,stages=details)


def setup(root):
    p,_=params()
    sources={f:sha(f) for f in FILES}
    ctl=stage(root,'fixed',lambda r:build(r,None,p['placements']),dict(sources,seeds=p['placements']))
    exe=location(root,'fixed',ctl)/'obj/Vsystem'
    files=[]
    for nm,fn in [('fw',firmware),('dual-fw',compile_guest)]:
        info=stage(root,nm,fn,dict(sources,dual=sha('rewire/dual.c')) if nm!='fw' else sources)
        files.append((location(root,nm,info)/'guest.bin').read_bytes())
    return exe,files


def run(root,seed,indices,prefix):
    exe,files=setup(root)
    for i in indices:
        def trial(r):
            def invoke(g,m,t):
                name=f'g{g}m{m}'
                f=r.d/(name+'.bin')
                f.write_bytes(image(t,files[m]))
                return r.call(name,exe,f,r.d/(name+'.pre'),t['order'][0],400000,timeout=20)
            return assess(seed,i,invoke,files)
        rec=stage(root,f'{prefix}{i:03d}',trial,dict(i=i,seed=seed,exe=sha(exe),guest=list(map(digest,files)),code=sha('rewire/dual.py')))
        if i%16==0:print(i,rec['stages'][-1],flush=True)


def verify_lock():
    p=read(LOCK)
    require(all(sha(k)==v for k,v in p['sources'].items()) and read(DRAW)['lock']==sha(LOCK),'locked')
    return p['n'],read(DRAW)['root']


if __name__=='__main__':
    if sys.argv[1]=='dev':
        run(Path(sys.argv[2]),read(BASE/'screen-seed.json')['root'],[5,30,77,94,192,216,231,0,1],'refine')
    elif sys.argv[1]=='freeze':
        require(not LOCK.exists(),'locked')
        save(LOCK,dict(n=256,sources={k:sha(k) for k in FILES+['rewire/dual.c','rewire/dual.py','rewire/DUAL.md','rewire/veto.c','rewire/screen.py','rewire/capacity.py']}))
    elif sys.argv[1]=='draw':
        require(not DRAW.exists(),'sealed')
        save(DRAW,dict(lock=sha(LOCK),root=secrets.token_hex(32)))
    elif sys.argv[1]=='run':
        n,seed=verify_lock()
        run(Path(sys.argv[2]),seed,range(n),'exact')
