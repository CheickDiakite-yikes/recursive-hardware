"""Red-team the released clock claim using RAM, marker logs and raw transaction records only."""
import itertools, json, lzma, struct, sys, zipfile
from hashlib import sha256
from pathlib import Path
from collections import Counter


def need(test,why):
    if not test: raise ValueError(why)


class Bundle:
    def __init__(self,key):
        path=Path('unseen',key+'.zip')
        need(sha256(path.read_bytes()).hexdigest()==path.with_suffix('.sha256').read_text().split()[0],'container')
        self.z=zipfile.ZipFile(path)
        self.idx=json.loads(self.z.read('index.json'))

    def load(self,key):
        self.name=key+'/try0/'
        blob=lzma.decompress(self.z.read(key+'/transactions.xz'))
        n=len(blob)//28
        raw=bytearray(n*28)
        for j in range(28): raw[j::28]=blob[j*n:(j+1)*n]
        self.tx=raw
        self.ram=self.read('image.bin')

    def read(self,file):
        name=self.name+file
        meta=self.idx[name]
        if isinstance(meta,list):
            h,i,n=meta
            data=self.tx[i:i+n]
        else:h,data=meta,self.z.read(name)
        need(sha256(data).hexdigest()==h,'file')
        return data


def relation(ram):
    # Flatten the 4 symbols x 8 states. Compose via explicit table substitution.
    unit=bytes(range(8))*4
    def table(start):
        return bytes(((int.from_bytes(ram[start+4*s:start+4*s+3],'little')>>(3*x))&7)
                   for s in range(4) for x in range(8))
    past=[unit]
    for g in range(4):
        addr=0x6800+1024*g
        prim=[table(addr+16*j) for j in range(4)]
        goal=table(addr+384)
        length=struct.unpack_from('<I',ram,addr+112)[0]
        order=struct.unpack_from('<%dI'%length,ram,addr+128)
        pool={}
        for p,q,i,j in itertools.product(range(g+1),range(g+1),range(2),range(2)):
            if p==q and p: continue
            def apply(a,b):
                return bytes(b[(pos//8)*8+x] for pos,x in enumerate(a))
            v=apply(apply(past[p],prim[i]),prim[j+2])
            pool[32*p+4*q+2*i+j]=apply(v,past[q])
        need(sorted(order)==sorted(pool),'grammar')
        matches=[k for k in pool if pool[k]==goal]
        need(len(matches)==1,'ambiguity')
        k=matches[0]
        # Substitution of identity maps to another legal proposal.
        omit=k%4+32*(0 if k//32==g else k//32)+4*(0 if k//4%8==g else k//4%8)
        necessary=pool[omit]!=goal
        trials=[]
        for idx in order:
            for t,word in enumerate(struct.unpack_from('<12I',ram,addr+64)):
                state=word%8
                for h in range(6):state=pool[idx][8*((word>>(3+2*h))%4)+state]
                if state!=word//32768:
                    trials.append(idx*65536+state*256+t)
                    break
            else:
                trials.append(idx*65536+12)
                break
        need(trials[-1]//65536==k,'first match')
        yield necessary,k,trials
        past.append(goal)


def extract(b,v,truth):
    first, *body, final=b.read(f'run{v}.out').decode().splitlines()
    total=int(first.split()[2])+8193
    rec={}
    for line in body:
        tag,*n=line.split()
        a=list(map(int,n))
        if tag=='G':
            g,m,start=a
            phases=[]; trials=[]; times=[]
        elif tag=='E':
            if a[0]==3:phases.append(a)
            if a[0]==4 and len(phases)==1 and a[1]<(1<<31):
                trials.append(a[1]);times.append(a[2])
        else:
            need(tag=='M' and len(phases)==5 and a[-1]==0,'incomplete')
            need(a[0]+start==a[1],'clock')
            need(trials==truth[g][2] and phases[1][1]==0xb0000000+truth[g][1],'trace')
            need((g,m) not in rec,'duplicate')
            raw=b.read(f'{v}/g{g}m{m}.bin')
            need(len(raw)==a[3]*28,'bad length')
            calls=Counter()
            for row in struct.iter_unpack('<7I',raw):
                issue,ret,pc,ins,left,right,result=row
                need(0<=issue<ret<a[0],'transaction time')
                if (ins>>25) in (2,4,5):calls[(right%16)//4]+=1
            t=tuple(a+sum([r[2:] for r in phases],[]))+tuple(calls[j] for j in range(4))
            rec[g,m]=(t,times[0],times[-1]-(times[-2] if len(times)>1 else phases[0][2]))
            if m==(1<<g)-1:total+=a[0]
    need(final==f'Z 0 {total}' and len(rec)==(15 if v in (0,6) else 4),'total or count')
    return rec


def attack():
    twins=Bundle('twins')
    proof=[]
    for i in range(32):
        both=[]
        for label in ('last','skip'):
            twins.load(f'twins/{label}-{i:02d}')
            truth=list(relation(twins.ram))
            need(truth[3][0]==(label=='last'),'wrong H')
            both.append([extract(twins,v,truth) for v in range(12)])
        mismatches=Counter()
        for v,(a,b) in enumerate(zip(*both)):
            need(a.keys()==b.keys(),'different masks')
            mismatches.update({f'{v}/{g}/{m}':1 for g,m in a if a[g,m][0]!=b[g,m][0]})
        # Both programs and both worlds, paired with their own all-off times.
        deltas=[[t[v][3,0][1]-t[v][3,2][1] for t in both] for v in (0,6)]
        proof.append(dict(case=i,mismatches=dict(mismatches),first_earlier=deltas,
                          matched=sum(map(len,both[0]))-sum(mismatches.values())))
    main=Bundle('evidence')
    counts=Counter()
    diffs={}
    for pop,n in [('main',64),('flat',32),('chain',32)]:
        for i in range(n):
            main.load(f'eval/{pop}-{i:02d}')
            truth=list(relation(main.ram))
            for v in (0,6):
                rec=extract(main,v,truth)
                for g in range(1,4):
                    delta=rec[g,0][2]-rec[g,1<<(g-1)][2]
                    actual=truth[g][0]
                    counts[f'{v}/{int(actual)}/{int(delta>0)}']+=1
                    diffs.setdefault(f'{v}/{int(actual)}',set()).add(delta)
    return dict(twins=proof,latest_true_pred=dict(counts),latest_deltas={k:sorted(v) for k,v in diffs.items()})


if __name__=='__main__':
    out=attack()
    p=Path('rewire/attack.json')
    if '--write' in sys.argv:p.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
    else:need(json.loads(p.read_text())==out,'changed attack')
    print('twin cells',sum(x['matched'] for x in out['twins']),'first split',Counter(str(x['first_earlier']) for x in out['twins']))
    print(out['latest_true_pred'],out['latest_deltas'])
