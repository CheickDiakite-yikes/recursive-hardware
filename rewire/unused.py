"""One bit in a losing alternative changes whether a fourth-stage function needs parent three."""
from copy import deepcopy
from itertools import product
from pathlib import Path
import struct,json,lzma,random,subprocess,sys,tempfile
from tools.record import require,sha
from shared.stage import stage
from unseen.compile import INPUTS,compile_all
from unseen.inspect import check,digest
from unseen.study import lock
from unseen.tasks import candidate,ram,roll,IDENTITY
from .break_clock import Bundle

FILE=Path('rewire/unused.xz')


def ranks(table):
    return sorted(len(set(column)) for column in table)


def split(y,rng):
    # Factor a function with two lost states into two functions losing one each.
    left=[];right=[];done=False
    for col in y:
        a=rng.sample(range(8),8)
        if not done and len(set(col))<8:
            x,z=next((i,j) for i in range(8) for j in range(i) if col[i]==col[j])
            a[x]=a[z]
            done=True
        b=[None]*8
        for j,v in enumerate(col):b[a[j]]=v
        if None in b:b[b.index(None)]=next(j for j in range(8) if j not in b)
        left.append(a);right.append(b)
    return left,right


def matches(t):
    j=t['jobs'][3]
    past=[IDENTITY]+[x['reference'] for x in t['jobs'][:3]]
    target=j['reference']
    prim=j['prim']
    require(all(ranks(a)==[7,8,8,8] for a in prim),'unfamiliar operands')
    require(candidate(past,prim,0)!=target,'identity must fail')
    return sorted(k for k in j['order'] if candidate(past,prim,k)==target)


def construct(task,i):
    t=deepcopy(task)
    past=[IDENTITY]
    for j in t['jobs']:
        j['reference']=tuple(map(tuple,j['reference']))
        j['prim']=[tuple(map(tuple,a)) for a in j['prim']]
        past.append(j['reference'])
    past.pop()
    rng=random.Random(44701+i)
    p=past[-1]
    s=next(k for k,col in enumerate(p) if len(set(col))<8)
    missing=next(x for x in range(8) if x not in p[s])
    for _ in range(100):
        a=[rng.sample(range(8),8) for _ in range(4)]
        a[s][missing]=a[s][p[s][0]]
        absent=next(x for x in range(8) if x not in a[s])
        b=[rng.sample(range(8),8) for _ in range(4)]
        b[s][absent]=b[s][a[s][0]]
        y=candidate(past,[a,None,b,None],96)
        c,d=split(y,rng)
        j['target']=96;j['reference']=y
        j['order']=[96]+[x for x in j['order'] if x!=96]
        j['examples']=[(w&32767)+(roll(y,w,6)<<15) for w in j['examples']]
        j['prim']=[a,c,b,d]
        if matches(t)!=[3,96]:continue
        for k,x,h in product(range(4),range(8),range(3)):
            other=deepcopy(t)
            u=other['jobs'][3]['prim'][1]
            u[k][x]^=1<<h
            if ranks(u)==[7,8,8,8] and matches(other)==[96]:
                return t,other,0x7400+16+4*k
    raise ValueError('no witness')


def cases():
    b=Bundle('evidence')
    for i in range(64):
        b.load(f'eval/main-{i:02d}')
        task=json.loads(b.read('task.json'))
        if sum(ranks(task['jobs'][2]['reference']))==30:yield i,construct(task,i)


def executable(root):
    cfg=lock()
    def build(r):
        s=Path('unseen/sim.cpp').read_text()
        marker='U addr=s.addr_trace;'
        require(s.count(marker)==1,'monitor anchor')
        # The guest precomputes all four centers. Record when and where it
        # accesses memory, but keep data values out of this observation.
        s=s.replace('U variant=atoi', 'FILE* bus=fopen((root+"addresses").c_str(),"wb");need(bus,"bus file"); U variant=atoi')
        guard='U obs[]={g,m,count,addr,(U)s.fetch,(U)s.store};need(fwrite(obs,4,6,bus)==6,"bus");'
        (r.d/'guard.cpp').write_text(s.replace(marker,marker+guard))
        class Compile:
            d=r.d
            def call(self,k,*args,**kw):
                return r.call(k,*(r.d/'guard.cpp' if a=='unseen/sim.cpp' else a for a in args),**kw)
        return compile_all(Compile(),cfg['tests'])
    row=stage(root,'guard',build,{f:sha(f) for f in INPUTS+[__file__]})
    base=root/'guard'/row['attempt']
    require(sha(base/'guest.bin')==cfg['firmware'],'guest')
    return base/'obj/Vsystem',(base/'guest.bin').read_bytes()


def run(root):
    exe,fw=executable(root)
    pairs=[]
    for i,(a,b,addr) in cases():
        images=[ram(fw,t) for t in (a,b)]
        diff=[(j,u^v) for j,(u,v) in enumerate(zip(*images)) if u!=v]
        require(len(diff)==1 and diff[0][1].bit_count()==1 and diff[0][0]&~3==addr,'one bit')
        row=dict(index=i,offset=diff[0][0],xor=diff[0][1],images=list(map(digest,images)),traces=[])
        for v in range(12):
            results=[]
            for task,img in zip((a,b),images):
                with tempfile.TemporaryDirectory() as d:
                    path=Path(d)
                    (path/'image').write_bytes(img)
                    out=subprocess.run([exe,path/'image',path,str(v),'400000',str(i),str(int(v in (0,6)))],
                                       capture_output=True,text=True,timeout=20,check=True).stdout
                    rec=check(task,fw,v,out,lambda name:(path/name).read_bytes(),400000,v in (0,6))
                    require(rec['verdict']==0 and rec['rows'][3]['winner']==96,'failed')
                    bus=(path/'addresses').read_bytes()
                    require(any(a==addr for _,_,_,a,_,_ in struct.iter_unpack('<6I',bus)),'eager access')
                    results.append((out,bus,{f.name:f.read_bytes() for f in path.glob('g*m*.bin')}))
            out,bus,tr=results[0]
            out2,bus2,tr2=results[1]
            require(out==out2 and bus==bus2 and tr.keys()==tr2.keys(),'timing or address')
            changes=0
            for k,x in tr.items():
                y=tr2[k]
                require(len(x)==len(y),'length')
                for first,second in zip(struct.iter_unpack('<7I',x),struct.iter_unpack('<7I',y)):
                    require(first[:4]==second[:4],'issue, retirement, pc or instruction changed')
                    changes+=int(first!=second)
            require(changes>0,'expected distinguishable data')
            row['traces'].append(dict(v=v,log=out,addresses=digest(bus),changed_values=changes,
                transactions={k:[digest(tr[k]),digest(tr2[k])] for k in sorted(tr)}))
        print(i,diff,flush=True)
        pairs.append(row)
    return pairs


def audit():
    rows=json.loads(lzma.decompress(FILE.read_bytes()))
    samples=list(cases())
    require(len(rows)==len(samples)==9,'cases')
    lock()
    for row,(i,(a,b,addr)) in zip(rows,samples):
        require(i==row['index'] and matches(a)==[3,96] and matches(b)==[96],'identification')
        images=[ram(b'',t) for t in (a,b)]
        require([(j,x^y) for j,(x,y) in enumerate(zip(*images)) if x!=y]==[(row['offset'],row['xor'])] and
                row['xor'].bit_count()==1 and row['offset']&~3==addr,'bit proof')
        require([t['v'] for t in row['traces']]==list(range(12)),'programs')
        for t in row['traces']:
            require(len(t['transactions'])==(15 if t['v'] in (0,6) else 4),'mask count')
    print(len(rows),'pairs,',sum(len(t['transactions']) for row in rows for t in row['traces']),'stage comparisons')


if __name__=='__main__':
    if len(sys.argv)>1:
        raw=json.dumps(run(Path(sys.argv[1])),sort_keys=True).encode()
        if '--write' in sys.argv:FILE.write_bytes(lzma.compress(raw,preset=3))
        else:require(raw==lzma.decompress(FILE.read_bytes()),'replay')
    audit()
