"""Interpret logs without trusting the guest's answer or its cycle counter."""
from hashlib import sha256
from struct import iter_unpack,unpack_from
from tools.record import require
from .tasks import IDENTITY,reference,encode

STRATEGIES=('inherit','operand','flatten','scratch','reload','service','vector','refresh','hot','cold','compile','home')


def digest(data):return sha256(data).hexdigest()


def parse(out):
    log={}
    boot=final=None
    active=None
    for s in out.splitlines():
        tag,*v=s.split()
        v=list(map(int,v))
        if tag=='B':boot=v
        elif tag=='Z':final=v
        elif tag=='G':
            g,m,start=v
            active=(g,m)
            require(active not in log,'duplicate mask')
            log[active]=dict(start=start,events=[])
        elif tag=='E':
            log[active]['events'].append(v)
        elif tag=='M':
            require(active is not None,'unexpected summary')
            log[active]['meta']=v
            active=None
        else:raise ValueError('unknown event')
    require(boot and final and active is None,'missing markers')
    return boot,log,final


def at(map_,x):
    return (map_>>(3*(x&7)))&7


def composed(left,right):
    return sum(at(right,at(left,i))<<(3*i) for i in range(8))


def transactions(raw,fw,initial,mask,kind,begin,end,n):
    require(len(raw)==28*n,'operation count')
    slots=initial.copy()
    used=[0,0,0]
    writes=0
    prior=-1
    reads=0
    for i,(issue,ret,pc,ins,a,b,z) in enumerate(iter_unpack('<7I',raw)):
        require(prior<issue<ret and pc%4==0 and pc+4<=len(fw) and unpack_from('<I',fw,pc)[0]==ins,'opcode or timing')
        prior=ret
        k=ins>>25
        slot=b&15
        require((ins&0x707f)==43 and k<=5,'encoding')
        if k==0:v=composed(a,b)
        if k==1:v=at(b,a)
        if k==3:
            slots[slot]=a&0xffffff
            v=0
            writes+=1
        if k in [2,4,5]:
            require(slots[slot] is not None,'uninitialized read')
            if begin<=i<end and slot>=4:
                parent=slot//4-1
                require((kind in [0,6] and mask>>parent&1) or kind in [4,7,8,9,11],'disabled call')
                used[parent]+=1
            t=slots[slot]
            v=at(t,a) if k==2 else composed(a,t) if k==4 else composed(t,a)
            reads+=1
        require(v==z,'transaction result')
    return slots,used,writes,reads


def check(task,fw,version,out,read,limit,forks):
    boot,log,final=parse(out)
    require(boot[0]==version and boot[1]==boot[2],'boot clock')
    total=8193+boot[1]
    past=[IDENTITY]
    slots=[None]*16
    rows=[]
    verdict=0
    for g,job in enumerate(task['jobs']):
        if version not in [0,6,8,11]:slots=[None]*16  # cold arms must rewrite before using
        oracle=reference(job,past)
        full=(1<<g)-1
        masks=list(range(full+1)) if forks else [full]
        require(sorted(m for j,m in log if j==g)==masks,'missing interventions')
        row=dict(masks={},winner=oracle['k'],target=job['target'],tried=len(oracle['trial']))
        for m in masks:
            event=log[g,m]
            ev=event['events']
            dt,last,ret,n,reads,stores,fetch,verdict=event['meta']
            require(event['start']==total-8193 and last==event['start']+dt,'edge count')
            require(verdict!=99,'unresolved time limit')
            require(ev[-1][2]+1==dt and ev[-1][0] in (1,7),'end')
            require(all(x[2]<y[2] for x,y in zip(ev,ev[1:])),'edge order')
            marks=[e for e in ev if e[0]==3]
            expect=[0xa0+g,0xb0000000+oracle['k']]+([0xc0+g,0xd0+g,0xe0+g] if oracle['correct'] else [])
            require([a[1] for a in marks]==expect,'phase or winner')
            before=[v for e,v,t,*_ in ev if e==4 and t<marks[1][2]]
            require(before==oracle['trial']+[0x80000000|x for x in encode(oracle['fn'])],'proposal order, rejection or answer')
            service=[v for e,v,t,*_ in ev if e==4 and t>marks[1][2]]
            require(service==(oracle['output'] if oracle['correct'] else []),'service')
            require(verdict==(0 if oracle['correct'] else 2),'verification outcome')
            raw=read(f'g{g}m{m}.bin')
            assigned,used,writes,uses=transactions(raw,fw,slots,m,version,marks[0][4],marks[1][4],n)
            if oracle['correct'] and version in [0,6,8,11]:
                loc=((g+1)%4)*4
                require(tuple(assigned[loc:loc+4])==encode(job['reference']),'failed integration')
            if version in [0,6,8,9,11]:
                for j in range(g):
                    expected=sum((k>>5==j+1)+((k>>2)&7==j+1) for k in [v>>16 for v in oracle['trial']])
                    require((used[j]>0)==bool((m>>j&1) and expected),'missing exposure')
                    if version in [6,8,9,11]:require(used[j]==4*expected*(m>>j&1),'composition call count')
            if version in (8,9,10,11) and oracle['correct']:
                expected_writes=4*(len(oracle['trial'])+(version==8 and g<3)+g*(version==9))
                require(writes==expected_writes,'write ledger')
            a,b=[i[2] for i in marks[:2]]
            x=dict(cycles=dt,search=b-a,emit=b+1,setup=a,read_calls=used,stores=stores,loads=reads,
                   fetch=fetch,retired=ret,ops=n,slot_writes=writes,slot_reads=uses,raw=digest(raw))
            if not verdict:
                c,d,e=[i[2] for i in marks[2:]]
                x.update(verify=c-b,install_check=d-c,serve=e-d,exit=dt-e)
                require(sum(x[k] for k in ['setup','search','verify','install_check','serve','exit'])==dt,'ledger')
            row['masks'][str(m)]=x
            if m==full:new_slots=assigned
        total+=row['masks'][str(full)]['cycles']
        slots=new_slots
        rows.append(row)
        if verdict:break
        past.append(job['reference'])
    require(final==[verdict,total] and total<=limit and all(g<len(rows) for g,m in log),'cost')
    return dict(boot=boot[1],load=8193,verdict=verdict,actual=total,charged=limit if verdict else total,rows=rows)
