"""Replay the same unequal-count program over every segment in the two Pen histories."""
from argparse import ArgumentParser
from functools import lru_cache
import json
from pathlib import Path
import shutil
import struct
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import zlib

from journal import unequal as u
from journal.device import study as d
from pulse.receipts import digest
from shared.stage import stage
from tools.record import require,Run,save,sha

HERE=Path('journal/longer')
NAMES=('pen_optical','pen_semeion')
EXTRA=((0,0,0),(1,1,1),(2,2,2),(103,59,17),(13,47,101))
BASE=d.HERE/'freeze.json'


def manifest():
    d.guard()
    earlier=json.loads(BASE.read_bytes())
    for path,h in earlier['files'].items():
        require(sha(path)==h,'program or checker changed')
    info=json.loads(u.OUT.read_bytes())
    require(info['source']==sha(u.DATA) and info['archive']==sha(u.ARCH),'unequal inputs')
    files=(BASE,u.OUT,u.DATA,u.ARCH,d.EXTRA,Path('journal/unequal.py'),Path('pulse/bench.cpp'),
           HERE/'study.py',HERE/'PLAN.md',d.HERE/'replay.py')
    return dict(files={str(f):sha(f) for f in files},boards=earlier['boards'],
                firmware=info['binary'],extra=list(map(list,EXTRA)))


def firmware(z):
    for k,v in u.files().items():
        require(z.read('fw/'+k)==v,'different firmware sources')
    fw=z.read('fw/guest.bin')
    require(0<len(fw)<0x47f0 and digest(fw)==json.loads(u.OUT.read_bytes())['binary'],'binary')
    events=z.read('fw/commands')
    a,b=(json.loads(line) for line in events.splitlines())
    folder=Path(a['command'][-1]).parent
    args=d.compile_args(folder)
    args[-3]=str(folder/'unequal.c')
    require(a['command']==args and b['command']==['python3','-B','tools/flat.py',
            str(folder/'guest.elf'),str(folder/'guest.bin')] and
            all(t['exit']==0 and t['timeout_s']==60 and not t.get('timeout') and
                t['wall_s']>0 and t['stdout_sha']==digest(b'') for t in (a,b)),'compiler receipts')
    return fw,d.compile_cost(events)


@lru_cache(maxsize=2)
def history(name):
    inputs=d.example(d.suite(d.EXTRA)[name])
    ref=d.reference(inputs)
    row=json.loads(u.DATA.read_bytes())['cases'][name]
    require(all(row[k]==v for k,v in ref.items()) and not row['mismatches'],'prior history')
    return inputs,ref,row


def job(fw,name,segment,i,boards):
    key,serial,g,h,span=segment
    inputs,ref,_=history(name)
    board=boards[d.chip(serial,ref,h)]
    image,end=d.ram(fw,inputs,g,h,span,1,ref['history'])
    counts=[1]+[j+1 for j in EXTRA[i]]
    payload=image[:0x47f0]+struct.pack('<4I',*counts)+image[0x4800:]
    require(len(payload)==32768 and payload[:len(fw)]==fw,'count table')
    return dict(label=f'{name}-{key}-{i}',board=board,serial=serial,g=g,h=h,span=span,
                image=payload,args=d.args(serial,end,g,h,span,1),inputs=inputs,ref=ref,
                counts=counts[max(1,g):g+span])


def verify(j,raw,state,fw):
    require(j['image'][:0x7800] in state,'input state')
    repeats=u.Reps(j['counts'])
    row=d.check(raw.decode(),fw,j['inputs'],j['ref'],j['serial'],j['g'],j['h'],j['span'],repeats)
    require(next(repeats.counts,None) is None,'unread counts')
    return row


def trial(r,j,fw,exe):
    # Preserve exact command bytes and stdout with lossless compression.
    # Only a single invocation needs temporary uncompressed storage.
    with TemporaryDirectory(dir=r.d) as tmp:
        sub=Run(Path(tmp).resolve().relative_to(Path.cwd())/'sim')
        image=sub.d/'image.bin'
        image.write_bytes(j['image'])
        try:
            sub.call('sim',exe,image,sub.d/'state',*j['args'],timeout=60)
        finally:
            for k in ('events.jsonl','sim.err','state'):
                if (sub.d/k).exists():
                    shutil.copyfile(sub.d/k,r.d/k)
            if (sub.d/'sim.out').exists():
                raw=(sub.d/'sim.out').read_bytes()
                (r.d/'stdout.z').write_bytes(zlib.compress(raw,1))
    require(not (r.d/'sim.err').read_bytes(),'stderr')
    row=verify(j,raw,(r.d/'state').read_bytes(),fw)
    return dict(ticks=row['ticks'],load=d.LOAD,calls=row['calls'],waits=row['waits'])


def sources(j,scope):
    return dict(scope=scope,exe=j['board']['sha256'],image=digest(j['image']),label=j['label'])


def run(root,wired,serial):
    m=manifest()
    with ZipFile(u.ARCH) as z:
        fw,cost=firmware(z)
    root.mkdir(exist_ok=True,parents=True)
    if not (root/'manifest.json').exists():
        save(root/'manifest.json',m)
    require(json.loads((root/'manifest.json').read_bytes())==m,'manifest drift')
    scope=sha(root/'manifest.json')
    totals={name:{key:[] for key,*_ in d.intervals()} for name in NAMES}
    for i,extra in enumerate(EXTRA):
        for name in NAMES:
            for seg in d.intervals():
                j=job(fw,name,seg,i,m['boards'])
                exe=(serial if j['serial'] else wired)/j['board']['path']
                require(sha(exe)==j['board']['sha256'],'executable mismatch')
                row=stage(root,j['label'],lambda r:trial(r,j,fw,exe),sources(j,scope))
                totals[name][seg[0]].append(row['ticks'])
                print(j['label'],row['ticks'],flush=True)
            save(root/'ticks.json',totals)
            size=sum(f.stat().st_size for f in root.rglob('*') if f.is_file())
            require(size<800_000_000,'scratch limit')
            print(name,extra,'scratch bytes',size,flush=True)


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path)
    p.add_argument('--wired-root',type=Path,default=Path('runs/edge-v1'))
    p.add_argument('--serial-root',type=Path,default=Path('runs/edge-complete'))
    a=p.parse_args()
    if a.run:
        run(a.run,a.wired_root,a.serial_root)
    else:
        from .replay import review
        review(HERE)


if __name__=='__main__':
    main()
