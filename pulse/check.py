"""Reconstruct inference, every search and every physical instruction independently."""
from hashlib import sha256
from struct import unpack_from
import json

from .oracle import candidates, predictions
from .split import FULL
from tools.record import require


def segments(text):
    logs = {}
    mode = None
    for line in text.splitlines():
        kind, *fields = line.split()
        xs = tuple(map(int,fields))
        require(all(0 <= n < 1 << 32 for n in xs), 'unsigned field width')
        if kind == 'M':
            require(mode is None and len(xs)==1 and xs[0] not in logs,'fork boundary')
            mode, = xs
            ops, events = [], []
            last = -1
        elif kind == 'Z':
            require(mode is not None and len(xs)==7,'terminal stats')
            logs[mode] = events, ops, xs
            mode = None
        elif kind == 'R':
            require(mode is not None and len(xs)==8,'retirement record')
            require(last < xs[0] and xs[1] == xs[0]+3, 'issue order or latency')
            last = xs[1]
            ops.append(xs)
        elif kind == 'E':
            require(mode is not None and len(xs)==5,'event record')
            require(last < xs[2] and xs[4] == len(ops), 'interleaved event')
            last = xs[2]
            events.append(xs)
        else:
            raise ValueError('bad trace tag')
    require(mode is None and list(logs)[:1]==[7],'incomplete trace')
    return logs


def verify(text, fw, physical, start, windows, services, centers, arms, limit, *, shared_service=False):
    require(arms and set(arms)<=set('012345') and len(set(arms))==len(arms)
            and ('4' not in arms or '1' in arms), 'arm declaration')
    require(type(start) is int and 0<=start<=FULL and
            (physical is None or (type(physical) is int and physical==start)), 'parent circuit')
    require(windows and services, 'empty workload')
    if shared_service:
        require(arms=='01234' and physical is None and start==FULL and len(windows)==4
                and all(len(x)==128 for x in windows) and all(len(x)==32 for x in services),
                'shared service workload')
    logs = segments(text)
    require(set(logs)=={7,*map(int, arms)},'arm coverage')
    if 4 in logs:
        require(logs[1]==logs[4], 'sham mismatch')
    boot, idle, (prefix, retired, custom, loads, stores, fetch, waits) = logs[7]
    require(boot==[(1,1,prefix-1,retired,0)] and not idle and not custom and not waits
            and prefix>retired>0 and stores>=1 and fetch>=retired
            and loads+stores+fetch<=prefix, 'checkpoint')
    checks, stages = [], []
    mask = start
    for g,(w,s) in enumerate(zip(windows,services,strict=True)):
        pred = predictions(s, centers, mask)
        scores = candidates(w, centers, mask) if w else []
        after = mask ^ (255 << (8*max(scores,key=lambda item:item[1])[0])) if scores else mask
        stages.append(dict(parent=mask, next=after, predictions=pred,
                           scores=[list(pair) for pair in scores]))
        checks.extend([(3,g), *((2,y) for y in pred), (8,g)])
        if scores:
            checks.extend([(4,i*65536+v) for i,v in scores])
            checks.extend([(5,after&0xffffffff),(6,after>>32),(9,g)])
        mask = after
    checks.append((7,0))
    stats = {}
    for arm, (events, ops, counts) in logs.items():
        if arm==7:
            continue
        cycles, retired, n, loads, stores, fetch, waits = counts
        require([(tag,v) for tag,v,*_ in events]==checks,'prediction, choice or score')
        require(n==len(ops) and not waits and cycles+prefix==events[-1][2]+1
                and 8193+cycles+prefix<=limit and retired==events[-1][3]
                and cycles>retired>len(events) and loads>0 and stores>=len(events)
                and fetch>=retired and loads+stores+fetch<=cycles
                and n==events[-1][4], 'clocks or counters')
        previous = prefix-1
        last_retired = 0
        cum = 0
        for tag,v,t,r,num in events:
            require(0 < r-last_retired <= t-previous and r-last_retired >= num-cum+1,
                    'event sequence')
            while cum<len(ops) and ops[cum][1]<t:
                cum+=1
            require(num==cum, 'event operation count')
            if cum<len(ops):
                require(t<ops[cum][0], 'early issue')
            previous, last_retired = t,r
        # Predict operands from every public feature and centroid independently.
        calls = []
        live = (arm==0 or shared_service) and physical is None
        if live and start!=FULL:
            calls.append((1,start,0))
        times = []
        idx = 0
        for g, (w,s,entry) in enumerate(zip(windows,services,stages,strict=True)):
            mask, after = entry['parent'], entry['next']
            service = events[idx]
            require(service[4]==len(calls), 'old state')
            step = len(centers) if shared_service or arm in (0,2,5) else 0
            for i in range(1,len(s)+1):
                require(events[idx+i][4]==len(calls)+step*i,'prediction before work')
            for part, rows in enumerate([s,w]):
                method = arm
                if shared_service:
                    if not part:
                        method = 0
                    elif arm==3:
                        method = 0 if mask.bit_count()>48 else 1
                if method in (0,2,5):
                    for x,_ in rows:
                        for c in centers:
                            raw = x^c
                            operand = raw if method==0 else raw&mask
                            calls.append((2 if method==2 else 0,operand,(raw&mask).bit_count()))
                if not part:
                    idx += len(s)+1
                    search = events[idx]
                    require(search[4]==len(calls),'inference calls')
            metrics = dict(service=search[2]-service[2], search=0, install=0)
            if w:
                require(all(e[4]==len(calls) for e in events[idx+1:idx+3+len(entry['scores'])]),
                        'score or mask before work')
                idx += len(entry['scores'])+2
                emission = events[idx]
                require(emission[4]==len(calls),'discovery calls')
                if live:
                    calls.append((1,after,0))
                    calls.extend((0,255<<(8*i),8 if after>>(8*i)&255 else 0) for i in range(8))
                idx += 1
                require(events[idx][4]==len(calls),'commit probes')
                metrics.update(search=emission[2]-search[2], install=events[idx][2]-emission[2],
                               emit=emission[2]-prefix+1)
            idx += 1
            times.append(metrics)
        require(len(calls)==n, 'instruction exposure')
        previous = prefix-1
        active = FULL if physical is None else physical
        for op, (k,x,y) in zip(ops,calls,strict=True):
            issue, finish, pc, opcode, a, b, z, stall = op
            require(previous<issue<finish<prefix+cycles and not stall, 'timing')
            require(0<=pc<=len(fw)-4 and pc%4==0 and unpack_from('<I',fw,pc)[0]==opcode
                    and (opcode&0x707f)==43 and opcode>>25==k,'opcode')
            require((b<<32|a)==x and z==y, 'operand, result or order')
            if k==1:
                require(live,'illegal installation')
                active=x
            else:
                require(z==(x & (FULL if k==2 else active)).bit_count(), 'wrong mask')
            previous = finish
        stats[str(arm)] = dict(cycles=cycles,retired=retired,loads=loads,stores=stores,
                               fetch=fetch,custom=n,stages=times)
    digest = sha256(json.dumps(checks,separators=(',',':')).encode()).hexdigest()
    return dict(work=digest,prefix=prefix,order=list(logs)[1:],stages=stages,arms=stats)
