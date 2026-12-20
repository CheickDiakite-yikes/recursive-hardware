"""Portable trace access and independent reconstruction of every pruning decision."""
import json,subprocess,ctypes,tempfile,struct
from pathlib import Path
from zipfile import ZipFile
from ring.measure import require,parse,sha
from ring.packed.backend import sha_bytes,generate_rtl,ALL,LIMITS,payload
from ring.packed.tasks import inputs,schedules
from ring.packed.study import sources,load

def name(ids,ordered=False):
    return '-'.join(map(str,ids if ordered else sorted(ids))) or 'empty'

class Archive:
    def __init__(self,path):
        self.z=ZipFile(path)
        self.rows=self.get('report.json')
        self.run=self.get('run.json')
        self.cfg=self.run['cfg']
        self.steps=[json.loads(a) for a in self.raw('progress.jsonl').splitlines()]
        self.keys=[s['step'] for s in self.steps]
        self.cores={k.split('/')[1]:self.get(k+'/hardware.json') for k in self.keys if k.startswith('cores/')}
        self.tasks=self.get('tasks.json')
    def get(self,k):return json.loads(self.z.read(k))
    def raw(self,k):return self.z.read(k)
    def trace(self,path):return parse(self.raw(path+'.out').decode())
    def ops(self,seed):return self.raw(f'p{seed}/g1/search/fork/fixed_on.ops')
    def cost(self):
        for n in self.z.namelist():
            if n.endswith('events.jsonl'):
                for e in self.raw(n).splitlines():
                    yield n.rsplit('/',1)[0],json.loads(e)

class Reference:
    def __init__(self):
        with tempfile.TemporaryDirectory() as tmp:
            lib=Path(tmp)/'ref.so'
            subprocess.run(['cc','-O3','-std=c11','-fPIC','-shared','ring/results/reference.c','-o',lib],check=True,timeout=30)
            self.c=ctypes.CDLL(str(lib))
            self.c.initialize.restype=None
            self.c.forecast.argtypes=[ctypes.c_char_p,ctypes.c_int,ctypes.c_int,ctypes.c_void_p]
            self.c.forecast.restype=None
            self.c.initialize()
        # Build rotation classes and four-way groups independently.
        rotations={}
        for s in range(256):
            orbit={((s|(s<<8))>>k)&255 for k in range(8)}
            rotations.setdefault(min(orbit),set()).add(s)
        self.groups=[]
        for size in [8,4,2,1]:
            reps=[s for s in sorted(rotations) if len(rotations[s])==size]
            self.groups.extend([set.union(*(rotations[x] for x in reps[k:k+4])) for k in range(0,len(reps),4)])
        require(sum(map(len,self.groups))==256 and len(self.groups)==11,'reference packing')
        self.masks=[int.from_bytes(bytes([255*(s in g) for s in range(256)]),'little') for g in self.groups]

    def oracle(self,t,prefix,d):
        buf=ctypes.create_string_buffer(65536)
        self.c.forecast(bytes(prefix),len(prefix),d,buf)
        words=buf.raw
        bits=int.from_bytes(t,'little')
        errors=[int.from_bytes(words[x:x+256],'little')^bits for x in range(0,65536,256)]
        scores=[x.bit_count() for x in errors]
        ranking=sorted(range(256),key=scores.__getitem__)
        order=list(range(256))
        lead=min(order,key=lambda i:(errors[i]&self.masks[0]).bit_count())
        order[0],order[lead]=lead,0
        bounds=[];best=(2049,256)
        for r in order:
            total=0
            for j,mask in enumerate(self.masks,1):
                total+=(errors[r]&mask).bit_count()
                if (total,r)>=best:break
            take=(total,r)<best
            if take:best=(total,r)
            bounds.append([r,total,j,int(take)])
        require(best==(min(scores),ranking[0]),'reference argmin')
        return dict(scores=scores,bounds=bounds,groups=sum(row[2] for row in bounds),mode='swar-screen',
                    id=best[1],loss=best[0],runner_up=scores[ranking[1]])

def verify_ops(data,id):
    # Re-evaluate recorded instructions through a vectorized sum of minterms.
    # The archived primary on trace uses one learned prefix rule.
    mask=0xffffffff;count=0;last=-1
    for start,end,pc,op,x,y,z in struct.iter_unpack('<7I',data):
        require(last<start<end and op&0x607f==0x2b and ((op>>25)|((op>>5)&128))==id,'transaction ordering')
        last=end;count+=1
        l=(x<<4|x>>28)&mask
        r=(x>>4|x<<28)&mask
        out=0
        for k in range(8):
            if (id>>k)&1:
                out|=(l if k&4 else ~l)&(x if k&2 else ~x)&(r if k&1 else ~r)
        require(y^(out&mask)==z,'transaction result')
    return count
