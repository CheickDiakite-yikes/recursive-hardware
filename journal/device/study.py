"""Replay the integrated service and design searches, or run on local simulators."""
from argparse import ArgumentParser
from functools import lru_cache
import json
from pathlib import Path
import re
import struct
from zipfile import ZipFile

from edgepulse import oracle, serial_run, service
from edgepulse.chips import LOCK, guard
from edgepulse.fault import FLAGS
from edgepulse.run import dataset, memory
from flagship.matched.study import board
from pulse.receipts import digest
from tools.record import Run, require, save, sha

HERE = Path('journal/device')
EXTRA = Path('journal/inputs/batches.json')
TAG = 'integrated-v1'
LOAD = 8193
REPEATS = (1,2,3)


def headers():
    common = Path('edgepulse/guest.c').read_text().split('enum { WIRED')[0]
    code = serial_run.source(3)
    start = code.index('typedef struct { U x, y; } Banks;')
    packed = (code[start:code.index('INLINE void service(')] +
              code[code.index('INLINE U search('):code.index('INLINE void race(')])
    return {'common.h':common.encode(), 'packed.h':packed.encode()}


def compile_args(path):
    return [*FLAGS,'-I'+str(path),str(HERE/'kernel.c'),'-o',str(path/'guest.elf')]


def compile_firmware(r):
    for file,content in headers().items():
        (r.d/file).write_bytes(content)
    r.call('compiler',*compile_args(r.d),timeout=60)
    r.call('flat','python3','-B','tools/flat.py',r.d/'guest.elf',r.d/'guest.bin',timeout=60)
    fw = (r.d/'guest.bin').read_bytes()
    require(0 < len(fw) <= 0x47ff, 'program overlaps job')
    return dict(firmware=digest(fw), bytes=len(fw))


@lru_cache(maxsize=3)
def original(case):
    return dataset(case)[:3]


def suite(path=None):
    out = {case:dict(case=case,service=[[f'{x:016x}' for x,_ in batch] for batch in original(case)[2]])
           for case in service.CASES}
    if path is not None:
        extra = json.loads(Path(path).read_bytes())
        require(type(extra) is dict and not (set(extra) & set(out)), 'suite keys')
        out.update(extra)
    for name,job in out.items():
        require(re.fullmatch('[a-z0-9_]{1,40}',name) and set(job)=={'case','service'}
                and job['case'] in service.CASES and type(job['service']) is list
                and len(job['service']) == 4 and all(type(batch) is list and len(batch)==32
                and all(type(x) is str and re.fullmatch('[0-9a-f]{16}',x) for x in batch)
                for batch in job['service']), 'suite geometry')
    return out


def intervals():
    for g in range(4):
        for h in range(g+1):
            for span in range(1,(4-g if g == h else 1)+1):
                yield f'w-{g}-{h}-{span}',False,g,h,span
        for span in range(1,5-g):
            yield f's-{g}-{span}',True,g,0,span


def example(job):
    c,w,_ = original(job['case'])
    # Dummy labels for the prediction API. No service label enters RAM.
    s = [[(int(x,16),0) for x in batch] for batch in job['service']]
    return c,w,s


def ram(fw, inputs, g, h, span, n, history):
    c,w,s = inputs
    buf,end = memory(fw,history[h],history[g],w[g:g+span],s[g:g+span],c)
    buf = buf[:0x4814]+struct.pack('<I',n)+buf[0x4818:]
    payload = struct.pack('<6I10Q',history[h],span,32,128,history[g],n,*c)
    for j in range(g,g+span):
        payload += struct.pack('<32Q',*(x for x,_ in s[j]))
        payload += b''.join(struct.pack('<QI',x,y) for x,y in w[j])
    require(buf == (fw.ljust(0x4800,b'\0')+payload).ljust(32768,b'\0') and
            0x4800+len(payload) == end <= 0x7800, 'wrong inputs or labels')
    return buf,end


def reference(inputs):
    c,w,s = inputs
    history,preds,scores = [0],[],[]
    for rows,batch in zip(w,s,strict=True):
        mask = history[-1]
        votes = oracle.scores(rows,c,mask)
        scores.append([list(kv) for kv in votes.items()])
        preds.append(oracle.predictions(batch,c,mask))
        history.append(mask | 1 << max(votes,key=votes.get))
    return dict(history=history,predictions=preds,scores=scores)


@lru_cache(maxsize=40000)
def layers(d):
    # Direct bit indexing, independent of the eight software permutations.
    return tuple(sum(((((d>>i) ^ (d>>(32+(i^k)))) & 1)<<i) for i in range(32))
                 for k in range(8))


def result(d, mask, serial, k=0):
    terms = layers(d)
    score = d.bit_count() + sum(x.bit_count() for j,x in enumerate(terms) if (mask >> j)&1)
    require(score < 256, 'score byte overflow')
    if not serial:
        return score
    return (score<<24) | sum(terms[4*k+j].bit_count()<<(6*j) for j in range(4))


def requests(x,center,serial,logical,physical,search):
    d = x ^ center
    if serial:
        yield 0,d,result(d,logical,True)
        if search:
            yield 1,d,result(d,logical,True,1)
        return
    yield 0,d,result(d,physical,False)
    terms = layers(d)
    missing = [x for k,x in enumerate(terms) if ((logical^physical)>>k)&1]
    for i in range(0,len(missing),2):
        packed = missing[i] | ((missing[i+1]<<32) if i+1<len(missing) else 0)
        yield 2,packed,packed.bit_count()
    if search:
        for k,x in enumerate(terms):
            if not (logical>>k)&1:
                yield 2,x,x.bit_count()


def check(text,fw,inputs,ref,serial,g,h,span,n):
    modes = service.MODES['serial' if serial else 'wired']
    traces = service.parse(text,modes)
    (e,start),(z,(boot,r,ops,loads,stores,fetch,waits)) = traces[7]
    require(e=='E' and z=='Z' and start==(1,1,boot-1,r,0) and ops==waits==0 and
            boot>r>0 and fetch>=r and stores>0 and loads+stores+fetch<=boot,'boot')
    it = iter(traces[int(modes[0])])
    calls = stalls = retired = prior_calls = 0
    last = previous = boot-1

    def take(tag):
        actual,values = next(it,(None,None))
        require(tag == actual,'missing '+tag)
        return values

    def event(tag,value):
        nonlocal previous,last,retired,prior_calls
        k,v,t,r,count = take('E')
        require((k,v,count)==(tag,value,calls) and t>last and
                calls-prior_calls+1<=r-retired<=t-previous,'event or timing')
        last=previous=t
        retired,prior_calls=r,calls
        return LOAD+t+1

    def operation(k,d,want):
        nonlocal last,calls,stalls
        start,end,pc,insn,a,b,answer,wait = take('R')
        require(start>last and wait==int(serial and k!=2) and end==start+3+wait
                and pc%4==0 and pc+4<=len(fw) and struct.unpack_from('<I',fw,pc)[0]==insn
                and insn&0x707f==43 and insn&0xf80 and insn>>25==k and
                (b<<32|a)==d and answer==want,'incorrect operation or wait')
        last=end
        calls+=1
        stalls+=wait
        return pc

    def install(mask):
        operation(2,mask,0)
        probe = 0x10000ff00 | mask
        answer = result(probe,mask,True)
        for _ in range(3):
            operation(0,probe,answer)

    c,w,s = inputs
    history = ref['history']
    initial_install = 0
    if serial and g:
        start = event(6,history[g])
        install(history[g])
        initial_install = event(9,g)-start
    stages = []
    for j in range(g,g+span):
        first,ends,times,pc0 = [],[],[],None
        before,delay = calls,stalls
        for _ in range(n if j else 1):
            first.append(event(3,j))
            for (x,_),answer in zip(s[j],ref['predictions'][j],strict=True):
                pcs = [operation(*item) for center in c
                       for item in requests(x,center,serial,history[j],history[h],False)]
                if pc0 is None:
                    pc0 = pcs
                require(pcs==pc0 and len(set(pcs))==len(pcs),'service sites or order')
                event(2,answer)
            ends.append(event(8,j))
            times.append(ends[-1]-first[-1])
        used,waits = calls-before,stalls-delay
        for x,_ in w[j]:
            for center in c:
                for item in requests(x,center,serial,history[j],history[h],True):
                    operation(*item)
        for key,value in ref['scores'][j]:
            event(4,(key<<16)|value)
        emit = event(5,history[j+1])
        if serial:
            install(history[j+1])
        end = event(9,j)
        stages.append(dict(g=j,service=times,begin=first[0],end=ends[-1],
                           starts=first,service_ops=used,service_waits=waits,
                           search=emit-ends[-1],emit=emit,install=end-emit))
    complete = event(7,0)
    cycles,r,ops,loads,stores,fetch,waits = take('Z')
    require(next(it,None) is None and complete==cycles+boot+LOAD<=LOCK['limit_cycles']
            and cycles>r==retired and ops==calls and waits==stalls
            and loads>0 and stores>=sum(len(s['service'])*32 for s in stages)
            and fetch>=r and loads+stores+fetch<=cycles,'terminal counters')
    return dict(ticks=complete,boot=boot,initial_install=initial_install,waits=waits,
                calls=calls,rounds=stages)


def args(serial,end,g,h,span,n):
    seed = LOCK['arm_seed'] + 1000*g+100*h+10*span+n
    return list(map(str,[seed,LOCK['limit_cycles'],end,service.MODES['serial' if serial else 'wired']]))


def simulate(r,exe,fw,inputs,ref,serial,g,h,span,n):
    buf,end = ram(fw,inputs,g,h,span,n,ref['history'])
    image = r.d/'image.bin'
    image.write_bytes(buf)
    out = r.call('sim',exe,image,r.d/'state',*args(serial,end,g,h,span,n),timeout=60)
    require(buf[:0x7800] in (r.d/'state').read_bytes(),'wrong checkpoint')
    return check(out,fw,inputs,ref,serial,g,h,span,n)


def jobs(extra,primary,serial):
    """Bind all experiment inputs before any integrated study launch."""
    guard()
    inputs = suite(extra)
    q = json.loads(Path('edgepulse/results.json').read_bytes())
    masks = set()
    for s in inputs.values():
        ref = reference(example(s))
        require(ref['history']==q['data'][s['case']]['history'],'different original search')
        masks.update(ref['history'])
    with ZipFile(primary) as w,ZipFile(serial) as a:
        boards = {f'wired-{mask:02x}': board(w,f'wired-{mask:02x}') for mask in sorted(masks)}
        boards['serial'] = board(a,'serial')
    files = ['kernel.c','PLAN.md','study.py']
    sources = {str(HERE/f):sha(HERE/f) for f in files}
    for f in ('edgepulse/guest.c','edgepulse/known.h','edgepulse/serial_run.py','edgepulse/race.c',
              'edgepulse/lock.json','edgepulse/serial_build.py','edgepulse/service.py',
              'edgepulse/oracle.py','edgepulse/chips.py','edgepulse/fault.py','edgepulse/run.py',
              'edgepulse/results.json','src/start.S','src/link.ld','tools/flat.py','tools/record.py',
              'shared/stage.py','pulse/build.py','pulse/receipts.py','flagship/matched/study.py'):
        sources[f] = sha(f)
    return dict(tag=TAG,files=sources,headers={k:digest(v) for k,v in headers().items()},
                flags=FLAGS,primary=sha(primary),serial=sha(serial),boards=boards,
                extra=sha(extra) if extra else None,inputs=digest(json.dumps(inputs,sort_keys=True).encode()),
                cases=sorted(inputs),intervals=[x[0] for x in intervals()],repeats=list(REPEATS))


def label(name,key,n):
    return f'{name}-{key}-{n}'


def chip(serial,ref,h):
    return 'serial' if serial else f'wired-{ref["history"][h]:02x}'


def assemble(case, ref, runs):
    """Report actual launches even if the marginal timing is nonlinear."""
    rates = {}
    for key,serial,g,h,span in intervals():
        if span == 1 and g:
            a,b,c = runs[key]
            rates[key] = b['ticks']-a['ticks']
    mismatches = []
    for key,serial,g,h,span in intervals():
        a,b,c = runs[key]
        expected = sum(rates[f's-{j}-1' if serial else f'w-{j}-{h}-1']
                       for j in range(max(g,1),g+span))
        if b['ticks']-a['ticks'] != expected or c['ticks']-b['ticks'] != expected:
            mismatches.append([key,'total',expected,b['ticks']-a['ticks'],c['ticks']-b['ticks']])
        for launch in (b,c):
            for stage in launch['rounds']:
                j = stage['g']
                if not j:
                    continue
                expected_step = rates[f's-{j}-1' if serial else f'w-{j}-{h}-1']
                v = stage['starts']
                if any(y-x!=expected_step for x,y in zip(v,v[1:])):
                    mismatches.append([key,'spacing',j,expected_step,v])
    return dict(case=case,**ref,runs={**runs,'serial':runs['s-0-4']},
                slopes=rates,mismatches=mismatches)


def compile_cost(events):
    rows = [json.loads(line) for line in events.splitlines()]
    require([e['stage'] for e in rows]==['compiler','flat'],'compile receipts')
    return sum(e['wall_s'] for e in rows)


def run(root,extra,primary,serial_path,wired_root,serial_root):
    from shared.stage import stage
    manifest = jobs(extra,primary,serial_path)
    frozen = json.loads((HERE/'freeze.json').read_bytes())
    if primary==service.PRIMARY and serial_path==service.SERIAL and extra==EXTRA:
        require(frozen==manifest,'local freeze drift')
    root.mkdir(exist_ok=True,parents=True)
    if not (root/'freeze.json').exists():
        save(root/'freeze.json',manifest)
    require(json.loads((root/'freeze.json').read_bytes())==manifest,'changed run inputs')
    scope = sha(root/'freeze.json')
    firmware = stage(root,'fw',compile_firmware,dict(scope=scope))
    target = root/'fw'/firmware['attempt']
    fw = (target/'guest.bin').read_bytes()
    results = dict(tag=TAG,freeze=scope,firmware=digest(fw),firmware_bytes=len(fw),
                   firmware_s=compile_cost((target/'events.jsonl').read_bytes()),cases={})
    for name,job in suite(extra).items():
        inputs = example(job)
        ref = reference(inputs)
        runs = {}
        for key,serial,g,h,span in intervals():
            data = manifest['boards'][chip(serial,ref,h)]
            exe = (serial_root if serial else wired_root)/data['path']
            require(sha(exe)==data['sha256'],'wrong simulator')
            runs[key] = []
            for n in REPEATS:
                stage_name = label(name,key,n)
                record = stage(root,stage_name, lambda r: dict(record=simulate(
                    r,exe,fw,inputs,ref,serial,g,h,span,n)),
                    dict(scope=scope,exe=data['sha256'],firmware=digest(fw),label=stage_name))
                runs[key].append(record['record'])
            print(name,key,[item['ticks'] for item in runs[key]],flush=True)
        row = assemble(job['case'],ref,runs)
        results['cases'][name] = row
        print(name,row['slopes'],row['mismatches'][:5],flush=True)
        save(root/'results.json',results)
        size = sum(f.stat().st_size for f in root.rglob('*') if f.is_file())
        require(size<1300*1024**2,'scratch limit')
    return results


def main():
    p = ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--freeze',action='store_true')
    mode.add_argument('--run',type=Path)
    p.add_argument('--extra',type=Path,default=EXTRA)
    p.add_argument('--wired-root',type=Path,default=Path('runs/edge-v1'))
    p.add_argument('--serial-root',type=Path,default=Path('runs/edge-complete'))
    p.add_argument('--primary',type=Path,default=service.PRIMARY)
    p.add_argument('--serial',type=Path,default=service.SERIAL)
    args = p.parse_args()
    if args.freeze:
        path = HERE/'freeze.json'
        require(not path.exists(),'already frozen')
        save(path,jobs(args.extra,args.primary,args.serial))
        print('local freeze',sha(path))
    elif args.run:
        run(args.run,args.extra,args.primary,args.serial,args.wired_root,args.serial_root)
    else:
        from journal.device.replay import review
        review(HERE)


if __name__ == '__main__':
    main()
