"""Reference verification, independent of guest table layout and hardware mapping."""
from struct import unpack_from
from tools.record import require
from .model import expand,relay,reference


def verify(task,fw,text,limit):
    records={}
    for line in text.splitlines():
        tag,*data=line.split()
        values=list(map(int,data))
        if tag=='M':
            mode,=values
            require(mode not in records,'duplicate')
            events=[];ops=[]
            records[mode]=events,ops
        elif tag=='E':events.append(values)
        elif tag=='R':ops.append(values)
        elif tag=='Z':records[mode]=events,ops,values
        else:raise ValueError(tag)
    require(set(records)=={0,1,2,3},'fork coverage')
    rows=task['rows']
    physical=task.get('physical',rows)
    age=len(task.get('older',[]))
    ref,gate=reference(task)
    new=[w for tag,w in ref if tag==6]
    require(len(new)==32 and new!=rows,'no change')
    ready=set()
    stats={}
    for mode in (3,0,1,2):
        ev,ops,(cycles,retired,n,loads,stores,fetch,waits)=records[mode]
        t0=0 if mode==3 else prefix
        require(n==len(ops) and ev[-1][2]+1==t0+cycles and t0+cycles+8193<=limit,'clocks')
        require(all(x[2]<y[2] for x,y in zip(ev,ev[1:])),'event ordering')
        values=[(x[0],x[1]) for x in ev]
        if mode==3:
            expected=[(3,1),(3,2)]+[(2,relay(rows,x,b)) for x,b in task['work']]+[(1,1)]
            require(values==expected,'service inputs')
            prefix=cycles
        else:
            require(values==[(3,0)]+ref+[(3,3),(7,0)],'miss, score, winner, emission or output')
        previous=t0-1
        counts=[0,0,0]
        for issue,ret,pc,ins,a,b,z,stall in ops:
            require(previous<issue<ret<t0+cycles and pc%4==0 and unpack_from('<I',fw,pc)[0]==ins,'retirement trace')
            previous=ret
            kind=ins>>25
            require((ins&0x707f)==43 and kind<=2,'encoding')
            counts[kind]+=1
            if kind==1:
                require(mode==3 and task['fixed'] and b<128 and b not in ready,'write control')
                require(a==expand(rows,(b%16)<<(4*(b//16))),'bad write')
                ready.add(b)
                answer=0
            else:
                if task['fixed']:require(len(ready)==128,'incomplete setup')
                answer=expand(physical,a) if kind==2 else relay(physical,a,b)
            require(z==answer and stall==int(task['fixed'] and kind==0),'opcode or stall')
        require(waits==sum(x[-1] for x in ops),'wait cycles')
        d=dict(cycles=cycles,loads=loads,stores=stores,fetch=fetch,retired=retired,ops=counts,stalls=waits)
        if mode==3:
            require(counts==[128*(1<<age)+(32<<(age-1) if age else 0),128*int(task['fixed']),0 if age else 32],'integration')
            d.update(setup=ev[0][2]+1,readback=ev[1][2]-ev[0][2],service=cycles-ev[1][2]-1)
        else:
            tested=sum(min(12,v+1) for k,v in ref if k==5)
            single=[(tested+44)<<(age-1),0,0] if age else [0,0,tested+44]
            require(counts==[[(tested+32)<<age,0,0],[0,0,0],single][mode],'exposure')
            d.update(emission=ev[-2][2]+1-prefix,search=ev[-2][2]-ev[0][2],
                     prep=ev[0][2]+1-prefix,decision=ev[-35][2]+1-prefix)
        stats[str(mode)]=d
    return dict(gate=gate,next=new,tried=(len(ref)-32)//2,stats=stats,
                total=8193+prefix+stats['0']['cycles'])
