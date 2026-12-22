"""Post hoc sparse byte search on the original Pulse simulators."""
from argparse import ArgumentParser
from pathlib import Path
from zipfile import ZipFile
import json

from tools.record import Run, require, sha, save
from .build import LOCK, guard, execute, image, sources
from .check import verify
from .split import FULL, partition
from .data_model import model
from .receipts import digest, write

ARMS = '0124'
BASE = Path('pulse/receipts.zip')
BUNDLE = Path('pulse/sparse.zip')

VARIANTS = {  # direct byte XOR, prescaled table, separate software dispatch
    'bytes': (1,0,1), 'word': (0,0,1), 'compact': (0,0,0),
    'scaled': (0,1,1), 'small': (0,1,0),
}


def source(name):
    direct,scaled,split = VARIANTS[name]
    defines = f'#define DIRECT {direct}\n#define SCALED {scaled}\n#define SPLIT {split}\n'

    raw = Path('pulse/guest.c').read_text()
    raw = (raw[:raw.index('INLINE Bits design(')] + Path('pulse/sparse.inc').read_text() + '\n'
           + raw[raw.index('INLINE void run('):])
    for method in (3,5):
        raw = raw.replace(f'        case {method}:run({method});break;\n','')
    return defines+raw


def firmware(r,name):
    c, elf, flat = (r.d/('guest.'+s) for s in ('c','elf','bin'))
    c.write_text(source(name))
    r.call('compiler','zig','cc','-target','riscv32-freestanding','-mcpu=generic_rv32',
           '-mabi=ilp32','-ffreestanding','-nostdlib','-fno-stack-protector','-O3',
           '-mno-relax','-fomit-frame-pointer','-g0','-Wl,-T,src/link.ld',
           'src/start.S',c,'-o',elf)
    r.call('flat','python3','-B','tools/flat.py',elf,flat)
    require(flat.stat().st_size < 0x4800,'code overflow')
    return flat.read_bytes()


def validate(start, windows):
    require(type(start) is int and 0<=start<=FULL, 'mask width')
    require(windows and len({len(w) for w in windows})==1, 'window lengths')
    if any(windows):
        lanes = start.to_bytes(8,'little')
        require(set(lanes)<={0,255},'partial search byte')
        require(1<=len(windows)<=lanes.count(255)-4,'unsupported search width')


def cases(base):
    w,s,_ = partition()
    for i,key in enumerate(('chain','static0','static1','static2','static3')):
        old = json.loads(base.read(key+'/complete.json'))
        physical, start = old['sources']['physical'], old['sources']['start']
        windows, services = (w,s) if i==0 else (w[i-1:i],s[i-1:i])
        validate(start,windows)
        require((physical is None and start==FULL) if i==0 else physical==start,'board')
        chip = 'live' if physical is None else f'fixed-{physical:016x}'
        deploy = json.loads(base.read(chip+'/complete.json'))
        src = old['sources']
        require(deploy['files']['try0/obj/Vsystem']==src['exe'] and deploy['fit']
                and deploy['sources']['mask']==physical, 'original simulator')
        require(sha('pulse/guest.c')==deploy['sources']['pulse/guest.c']
                and sha('pulse/oracle.py')==src['oracle'], 'source drift')
        require(digest(repr((windows,services)).encode())==src['data'], 'window drift')
        # The verifier can evolve. Recheck the old trace with the same code as the new.
        dense = base.read('fw/guest.bin')
        text = base.read(key+'/sim.out')
        require(digest(dense)==src['fw'] and digest(text)==old['included']['sim.out'],
                'original evidence')
        replay = verify(text.decode(),dense,physical,start,windows,services,model(),
                        src['arms'],LOCK['limit_cycles'])
        require(all(old[k]==v for k,v in replay.items()), 'original replay')
        yield key,old,physical,start,windows,services,chip


def checked(text,fw,physical,start,w,s,old):
    result = verify(text,fw,physical,start,w,s,model(),ARMS,LOCK['limit_cycles'])
    require(all(result[k]==old[k] for k in ('work','stages')),'changed outputs')
    return result


def confirm(meta, reference, rebuilt):
    """New host binaries may differ. The HDL, CPU and testbench must match."""
    attempt = meta['attempt']
    require(attempt.startswith('try') and attempt[3:].isdigit(), 'build attempt')
    require(meta['fit'] and meta['sources']['mask']==reference['sources']['mask'],
            'simulator circuit')
    for key in ('vendor/picorv32.v','pulse/bench.cpp'):
        require(meta['sources'][key]==reference['sources'][key], 'simulation source')
    for key in ('debug.v','extension.v'):
        require(meta['files'][attempt+'/'+key]==reference['files']['try0/'+key], 'HDL')
    if not rebuilt:
        require(meta['files'][attempt+'/obj/Vsystem']==reference['files']['try0/obj/Vsystem'],
                'published simulator')


def simulators(base, jobs, original, rebuilt):
    paths, builds = {}, {}
    current = sources()
    for *_,chip in jobs:
        meta = json.loads((original/chip/'complete.json').read_bytes())
        confirm(meta,json.loads(base.read(chip+'/complete.json')),rebuilt)
        require(all(meta['sources'][k]==v for k,v in current.items()), 'local source drift')
        attempt = meta['attempt']
        hashes = {}
        for name in ('obj/Vsystem','debug.v','extension.v'):
            key = attempt+'/'+name
            hashes[key] = sha(original/chip/key)
            require(meta['files'][key]==hashes[key], 'changed local build')
        paths[chip] = original/chip/attempt/'obj/Vsystem'
        builds[chip] = dict(attempt=attempt,files=hashes,fit=meta['fit'],sources=meta['sources'])
    return paths, builds


def run(root, original, rebuilt):
    guard()
    with ZipFile(BASE) as base:
        jobs = list(cases(base))
        paths, _ = simulators(base,jobs,original,rebuilt)
    for name in VARIANTS:
        d = root/name
        fw = firmware(Run(d/'fw'),name)
        print(name,len(fw),'code bytes',flush=True)
        for key,old,physical,start,w,s,chip in jobs:
            r = Run(d/key)
            text = execute(r,fw,paths[chip],physical,start,w,s,ARMS,old['sources']['seed'])
            save(r.d/'result.json',checked(text,fw,physical,start,w,s,old))


def collect(root, dest, original, rebuilt):
    """One manifest per fork. Preserve checkpoint bytes and the transcript."""
    guard()
    require(not dest.exists(),'choose a fresh archive path')
    temp = dest.with_suffix('.partial')
    with ZipFile(BASE) as base, ZipFile(temp,'x') as z:
        jobs = list(cases(base))
        _, builds = simulators(base,jobs,original,rebuilt)
        hashes = {}

        def add(path):
            key = str(path.relative_to(root))
            data = path.read_bytes()
            write(z,key,data)
            hashes[key] = digest(data)

        for name in VARIANTS:
            d = root/name
            require((d/'fw/guest.c').read_text()==source(name),'generated source')
            for f in ('guest.bin','guest.c','events.jsonl'):
                add(d/'fw'/f)
            for key,*_ in jobs:
                for f in ('sim.out','state','events.jsonl','result.json','image.bin'):
                    add(d/key/f)
        index = dict(files=hashes,check=sha('pulse/check.py'),builds=builds,rebuilt=rebuilt)
        write(z,'manifest.json',json.dumps(index,sort_keys=True,indent=2).encode())
    replay(temp)
    temp.rename(dest)


def report(name, result):
    print(name,'post-fork cycles / search total / search by window')
    for a,label in zip('012',('selected','software','generic'),strict=True):
        row = result['arms'][a]
        search = [t['search'] for t in row['stages']]
        print(' ',label,row['cycles'],sum(search),search)


def replay(path):
    guard()
    with ZipFile(BASE) as base, ZipFile(path) as z:
        index = json.loads(z.read('manifest.json'))
        files = index['files']
        require(len(z.namelist())==len(files)+1
                and set(z.namelist())==set(files)|{'manifest.json'},'archive members')

        def read(key):
            data = z.read(key)
            require(digest(data)==files[key],key+' drift')
            return data

        jobs = list(cases(base))
        require(type(index['rebuilt']) is bool and
                (not index['rebuilt'] or path.resolve()!=BUNDLE.resolve()),'published evidence')
        for *_,chip in jobs:
            confirm(index['builds'][chip],json.loads(base.read(chip+'/complete.json')),
                    index['rebuilt'])
        report('original',jobs[0][1])
        results = {}
        for name in VARIANTS:
            fw = read(name+'/fw/guest.bin')
            require(read(name+'/fw/guest.c').decode()==source(name),'generated source')
            events = [json.loads(row) for row in read(name+'/fw/events.jsonl').splitlines()]
            require([e['stage'] for e in events]==['compiler','flat']
                    and all(e['exit']==0 for e in events),'firmware build')
            group = results[name] = {}
            for i,(key,old,physical,start,w,s,chip) in enumerate(jobs):
                root = name+'/'+key+'/'
                ram,end = image(fw,physical,start,w,s,model())
                require(len(ram)==32768 and read(root+'image.bin')==ram,'RAM drift')
                require(read(root+'state'),'empty checkpoint')
                event = json.loads(read(root+'events.jsonl'))
                text = read(root+'sim.out')
                cmd = event['command']
                attempt = index['builds'][chip]['attempt']
                require(event['stage']=='sim' and event['exit']==0 and
                        digest(text)==event['stdout_sha'] and
                        cmd[0].endswith('/'+chip+'/'+attempt+'/obj/Vsystem') and
                        cmd[3:]==[str(old['sources']['seed']),str(LOCK['limit_cycles']),
                                 str(end),ARMS],'simulator invocation')
                result = checked(text.decode(),fw,physical,start,w,s,old)
                require(result==json.loads(read(root+'result.json')),'result drift')
                if i:
                    require(result['stages']==[group['chain']['stages'][i-1]],
                            'chain differs from static')
                group[key] = result
            report(f'{name} ({len(fw)} bytes)',group['chain'])
        return results


def main():
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--run',type=Path,help='fresh directory for compiler and simulations')
    mode.add_argument('--collect',type=Path,help='bundle an existing run')
    parser.add_argument('--original',type=Path,default=Path('runs/pulse-v1'))
    parser.add_argument('--rebuilt',action='store_true',help='use local rebuilt simulators')
    parser.add_argument('--archive',type=Path)
    args = parser.parse_args()
    if args.run:
        run(args.run,args.original,args.rebuilt)
    if args.run or args.collect:
        root = args.run or args.collect
        collect(root,args.archive or root/'sparse.zip',args.original,args.rebuilt)
    else:
        replay(args.archive or BUNDLE)


if __name__=='__main__':
    main()
