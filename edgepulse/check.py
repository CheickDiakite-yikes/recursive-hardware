"""Independent oracle for event payloads, opcodes, arguments and returned values."""
from functools import lru_cache
from struct import unpack_from
from tools.record import require
from pulse.check import segments
from . import oracle
from .chips import LOCK, FIXED, name


@lru_cache(maxsize=25000)
def values(d):
    return tuple(oracle.layer(d,k) for k in range(8))


def custom(kind,d,active,design):
    layers = values(d)
    if kind=='wired':
        yield 0,d,d.bit_count()+sum(v for k,v in enumerate(layers) if active>>k&1)
        return
    width = 2 if kind in ('tile','dual') else 4
    steps = 8//width
    if not design and (not active or kind in ('dual','parallel')):
        steps = 1
    for bank in range(steps):
        score = d.bit_count()
        packed = sum(layers[bank*width+i]<<(6*i) for i in range(width))
        if kind in ('dual','parallel'):
            score += sum(v for k,v in enumerate(layers) if active>>k&1)
        elif kind=='split':
            score = (score if bank==0 else 0) + sum(v for k,v in enumerate(layers)
                                                  if k//4==bank and active>>k&1)
        require(0<=score<=160,'byte overflow')
        yield bank,d,(score<<24)|packed


def calls_for(kind,arm,physical,mask,design,rows,centers):
    if arm in (1,4):
        return
    hard = physical if not arm else 0
    missing = [k for k in range(8) if mask>>k&1 and not hard>>k&1]
    rest = [k for k in range(8) if not mask>>k&1] if design else []
    for x,_ in rows:
        for center in centers:
            d = x^center
            if kind!='wired':
                yield from custom(kind,d,mask,design)
            else:
                if arm==0:
                    yield from custom(kind,d,hard,design)
                else:
                    yield 2,d,d.bit_count()
                for k in missing+rest:
                    word = (d&0xffffffff)^sum(((d>>(32+(j^k)))&1)<<j for j in range(32))
                    yield 2,word,word.bit_count()


def verify(text,fw,kind,physical,start,windows,services,centers,arms):
    name(kind,physical)
    require(arms==('0124' if kind=='wired' else '014') and
            type(start) is int and 0<=start<256 and start.bit_count()<=4 and
            physical&start==physical and (kind!='dual' or physical==start)
            and (kind in FIXED or kind=='wired' or len(windows)==1)
            and windows and len(windows)==len(services),'fork declaration')
    logs = segments(text)
    require(set(logs)=={7,*map(int,arms)} and logs[1]==logs[4],'arm coverage or sham')
    boot,idle,(prefix,r,n,l,b,f,q) = logs[7]
    require(not idle and not n and not q and boot==[(1,1,prefix-1,r,0)]
            and prefix>r>0 and f>=r and l+b+f<=prefix and b>=1,'checkpoint')
    stages = []
    mask = start
    for w,s in zip(windows,services,strict=True):
        picks = oracle.scores(w,centers,mask) if w else {}
        winner = max(picks,key=picks.get) if w else None
        after = mask|1<<winner if w else mask
        require(after.bit_count()<=4,'too many additions')
        stages.append(dict(start=mask,after=after,predictions=oracle.predictions(s,centers,mask),
                           scores=[list(kv) for kv in picks.items()]))
        mask = after
    out = {}
    for arm in map(int,arms):
        events,ops,(cycles,retired,n,loads,stores,fetch,waits) = logs[arm]
        require(events and cycles>retired>len(events) and retired==events[-1][3]
                and cycles+prefix==events[-1][2]+1 and loads>0 and stores>=len(events)
                and fetch>=retired and loads+stores+fetch<=cycles and not waits
                and 8193+prefix+cycles<=LOCK['limit_cycles'] and n==len(ops),'counter or deadline')
        live = kind in ('parallel','split') and arm==0
        expected = [(2,start,0)] if live and start else []
        pos = 0
        last,ret,used = prefix-1,0,0
        def event(tag,value):
            nonlocal pos,last,ret,used
            require(pos<len(events),'short events')
            kind_,v,t,r,c = events[pos]
            pos += 1
            require((kind_,v)==(tag,value) and used<=c==len(expected)<=len(ops)
                    and c-used+1<=r-ret<=t-last and (not c or ops[c-1][1]<t)
                    and (c==len(ops) or t<ops[c][0]),'score, timing or exposure')
            last,ret,used = t,r,c
            return t
        times = []
        for g,(st,w,s) in enumerate(zip(stages,windows,services,strict=True)):
            begin = event(3,g)
            for row,y in zip(s,st['predictions'],strict=True):
                expected.extend(calls_for(kind,arm,physical,st['start'],False,[row],centers))
                event(2,y)
            search = event(8,g)
            before = len(expected)
            expected.extend(calls_for(kind,arm,physical,st['start'],True,w,centers))
            exposure = len(expected)-before
            emit = end = search
            if w:
                for k,count in st['scores']:
                    event(4,(k<<16)|count)
                emit = event(5,st['after'])
                if live:
                    expected.append((2,st['after'],0))
                    expected.extend(custom(kind,1,st['after'],False))
                    if kind=='split' and expected[-1][0]!=1:
                        raise ValueError('probe bank')
                end = event(9,g)
            times.append(dict(service=search-begin,search=emit-search,install=end-emit,
                              search_ops=exposure,emission=emit-prefix+1))
        event(7,0)
        require(pos==len(events) and n==len(expected),'terminal count')
        for (issue,finish,pc,op,a,b,z,stall),(k,d,y) in zip(ops,expected,strict=True):
            require(prefix<=issue<finish<prefix+cycles and not stall and pc%4==0
                    and 0<=pc<=len(fw)-4 and unpack_from('<I',fw,pc)[0]==op
                    and op&0x707f==43 and op>>25==k and b<<32|a==d and z==y,'PCPI mismatch')
        out[str(arm)] = dict(cycles=cycles,retired=retired,loads=loads,stores=stores,fetch=fetch,
                             custom=n,times=times)
    choices = [v for tag,v,*_ in logs[0][0] if tag==5]
    return dict(prefix=prefix,stages=stages,arms=out,choice=choices[-1] if choices else start,
                order=list(logs)[1:])
