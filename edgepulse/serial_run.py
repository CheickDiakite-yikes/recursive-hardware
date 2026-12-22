"""Make one physical port return both the scalar and candidate lanes.

Run the fast and reference programs on the resulting two-cycle instruction.
Both use the same installation policy in each fork. This is a follow-up, not part
of the locked primary or a new sample.
"""
import json
from pathlib import Path
import struct
import sys
from tools.record import require, sha
from shared.stage import stage
from pulse.receipts import collect, digest
from . import oracle, probes, race, serial
from .chips import LOCK
from .run import dataset, memory
from .serial_build import SOURCES, prepare
from .audit import Archive, LOAD, files, routes
from rewire.device import system

INPUTS = SOURCES+['edgepulse/known.h','edgepulse/serial_run.py','edgepulse/probes.py',*race.sources()]


def source(repeat):
    # Compile the same comparison code, changing where it reads the
    # parent total. Both banks now include the entire installed subset.
    code = Path('edgepulse/race.c').read_text()
    i = code.index('INLINE U probe_failed')
    j = code.index('// Each E_k counts',i)
    require(repeat in (1,3,4),'diagnostic length')
    diagnostic = (probes.self_check() if repeat==4 else
                  f'#define REPEAT {repeat}\n'+Path('edgepulse/known.h').read_text())
    code = code[:i]+diagnostic+'\n\n'+code[j:]
    for old,new in [('KIND == SPLIT','KIND == PARALLEL'),
                    (' + (b.y >> 24)',''),
                    ('if (mask) total += op1(a,b) >> 24;','')]:
        require(code.count(old)==1,'race source changed')
        code = code.replace(old,new)
    return code


def firmware(r,repeat):
    (r.d/'race_reference.h').write_bytes(race.reference())
    (r.d/'program.c').write_text(source(repeat))
    flags = race.COMPILE[:race.COMPILE.index('-DKIND=4')]
    r.call('compiler',*flags,'-DKIND=3','src/start.S',r.d/'program.c','-o',r.d/'guest.elf')
    r.call('flat','python3','-B','tools/flat.py',r.d/'guest.elf',r.d/'guest.bin')
    require((r.d/'guest.bin').stat().st_size<0x4800,'serial code limit')
    return dict(program=sha(r.d/'program.c'),reference=sha(r.d/'race_reference.h'))


def tape(c,w,s,repeat):
    events,calls,mask = [],[],0
    def event(k,y):
        events.append((k,y,len(calls)))
    def read(d,k):
        e = [oracle.layer(d,j) for j in range(8)]
        score = d.bit_count()+sum(v for j,v in enumerate(e) if mask>>j&1)
        require(score<256,'serial probe overflow')
        lanes = sum(e[4*k+t]<<(6*t) for t in range(4))
        calls.append((k,d,(score<<24)|lanes))
    for g,(rows,service) in enumerate(zip(w,s,strict=True)):
        event(3,g)
        for (x,_),pred in zip(service,oracle.predictions(service,c,mask),strict=True):
            for t in c:
                read(x^t,0)
            event(2,pred)
        event(8,g)
        for x,_ in rows:
            for t in c:
                read(x^t,0)
                read(x^t,1)
        scores = oracle.scores(rows,c,mask)
        for i,v in scores.items():
            event(4,i<<16|v)
        mask |= 1<<max(scores,key=scores.get)
        event(5,mask)
        calls.append((2,mask,0))
        for x in (probes.WORDS if repeat==4 else [0x10000ff00|mask]*repeat):
            read(x,0)
        event(9,g)
    event(7,0)
    return events,calls


def check(text,fw,case,repeat):
    want,answers = tape(*dataset(case)[:3],repeat)
    records,parts,mode = {},[],None
    for line in text.splitlines():
        key,*v = line.split()
        nums = tuple(map(int,v))
        require(all(0<=n<1<<32 for n in nums),'field')
        if key=='M':
            require(mode is None and len(nums)==1 and nums[0] not in records,'arm')
            mode, = nums
            parts = []
        else:
            require(mode is not None and key in ('R','E','Z'),'record')
            parts.append((key,nums))
            if key=='Z':
                records[mode] = parts
                mode = None
    require(mode is None and set(records)=={7,0,1,4} and list(records)[0]==7 and
            records[1]==records[4],'checkpoint arms')
    (e,begin),(z,(prefix,n,op,l,b,f,q)) = records[7]
    require(e=='E' and z=='Z' and begin==(1,1,prefix-1,n,0) and op==q==0
            and 0<n<prefix and l+b+f<=prefix and f>=n and b>=1,'boot')
    result = dict(prefix=prefix,order=list(records)[1:],calls=len(answers),arms={})
    for arm in (0,1,4):
        trace = records[arm]
        _,(cycles,retired,num,loads,stores,fetch,waits) = trace[-1]
        index = events = pending = r = used = 0
        last = previous = prefix-1
        times = {3:[],8:[],5:[],9:[]}
        for key,v in trace[:-1]:
            if key=='E':
                tag,y,t,ret,count = v
                require(events<len(want) and (tag,y,count)==want[events] and index==count
                        and t>last and count-used+1<=ret-r<=t-previous,'event')
                if tag in times:
                    times[tag].append(t)
                last,previous,r,used = t,t,ret,count
                events += 1
            else:
                issue,end,pc,code,a,b,z,stall = v
                require(index<len(answers),'excess PCPI')
                k,d,target = answers[index]
                require(stall==int(k!=2) and issue>last and end==issue+3+stall and
                        pc%4==0 and pc+4<=len(fw) and struct.unpack_from('<I',fw,pc)[0]==code
                        and code>>25==k and code&0x707f==43 and code&0xf80 and
                        b<<32|a==d and z==target,'serial response or wait')
                index += 1
                pending += stall
                last = end
        require(events==len(want) and pending==waits and index==num==len(answers)
                and cycles+prefix==last+1 and cycles>retired==r and loads>0 and stores>=events
                and fetch>=r and loads+stores+fetch<=cycles and cycles+prefix+LOAD<=LOCK['limit_cycles'],
                'terminal counters')
        def intervals(i,j):
            return [y-x for x,y in zip(times[i],times[j],strict=True)]
        result['arms'][str(arm)] = dict(cycles=cycles,with_load=cycles+prefix+LOAD,
            service=intervals(3,8),search=intervals(8,5),install=intervals(5,9),waits=waits)
    return result


def args(case,end):
    return list(map(str,[LOCK['arm_seed']+race.CASES.index(case),LOCK['limit_cycles'],end,'014']))


def run(root):
    board = prepare(root)
    require(board['fit'],'serial area or clock')
    exe = root/'serial'/board['attempt']/'obj/Vsystem'
    for repeat in (4,3,1):
        run_policy(root,exe,repeat)
    collect(root,root/'unused',root/'serial.zip')


def run_policy(root,exe,repeat):
    tag = str(repeat)+'-'
    m = stage(root,tag+'fw',lambda r:firmware(r,repeat),files(INPUTS))
    fw = (root/(tag+'fw')/m['attempt']/'guest.bin').read_bytes()
    for case in race.CASES:
        def single(r):
            ram,end = memory(fw,0,0,*dataset(case)[1:3],dataset(case)[0])
            (r.d/'image.bin').write_bytes(ram)
            log = r.call('sim',exe,r.d/'image.bin',r.d/'state',*args(case,end),timeout=120)
            return check(log,fw,case,repeat)
        stage(root,tag+case,single,dict(source=files(INPUTS),binary=digest(fw),processor=sha(exe)))


def review(path):
    a = Archive(path)
    require(set(a.meta)=={'serial'}|{f'{i}-{k}' for i in (1,3,4) for k in ['fw',*race.CASES]},'serial coverage')
    m,f = a.meta['serial'],a.data['serial']
    routes(a,'serial',m)
    require(m['sources']==files(SOURCES) and m['fit'] and f['extension.v']==serial.rtl().encode()
            and f['contract.v']==serial.contract().encode() and f['debug.v']==system(True).encode()
            and f['system.v']==system().encode() and b'SUCCESS!' in f['proof.out']
            and b'FAIL!' in f['mutant.out'] and b'WITNESS' in f['traffic.out'] and b'PASS' in f['traffic.out'],
            'serial circuit')
    a.steps('serial',['proof','mutant','traffic-build','traffic','synth',
                      'pnr7','pack7','pnr19','pack19','pnr41','pack41','simulator'])
    return {str(i):review_policy(a,m,i) for i in (4,3,1)}


def review_policy(a,m,repeat):
    tag = str(repeat)+'-'
    fw = a.data[tag+'fw']['guest.bin']
    b = a.meta[tag+'fw']
    require(b['sources']==files(INPUTS) and b['program']==digest(source(repeat).encode())
            and b['reference']==digest(race.reference()) and b['program']==a.raw_hash(tag+'fw','program.c')
            and b['reference']==a.raw_hash(tag+'fw','race_reference.h'),'serial firmware')
    a.steps(tag+'fw',['compiler','flat'])
    report = {}
    for case in race.CASES:
        a.steps(tag+case,['sim'])
        c,w,s,_ = dataset(case)
        ram,end = memory(fw,0,0,w,s,c)
        log = a.data[tag+case]
        cmd = a.events[tag+case]['sim']['command']
        require(a.meta[tag+case]['sources']==dict(source=files(INPUTS),binary=digest(fw),
                processor=a.raw_hash('serial','obj/Vsystem')) and log['image.bin']==ram
                and ram[:0x7800] in log['state'] and cmd[3:]==args(case,end)
                and cmd[0].endswith('/serial/'+m['attempt']+'/obj/Vsystem'),'fork identity')
        data = check(log['sim.out'].decode(),fw,case,repeat)
        require(all(a.meta[tag+case][k]==v for k,v in data.items()),'serial transcript')
        report[case] = data
    return report


if __name__=='__main__':
    path = Path('edgepulse/serial.zip')
    if len(sys.argv)>1:
        root = Path(sys.argv[1])
        run(root)
        path = root/'serial.zip'
    for k,v in review(path).items():
        print(k,[(n,x['arms']['0']['with_load'],x['arms']['0']['install'][0]) for n,x in v.items()])
