"""Build and run the deadline forks or audit the archived simulation."""
from argparse import ArgumentParser
import json
from pathlib import Path
import struct
from zipfile import ZipFile

from edgepulse import oracle
from journal.device import study as d
from pulse.receipts import digest,write
from shared.stage import stage
from tools.record import require,save,sha

HERE = Path('journal/deadline')
CASES = ('optical','semeion','zero')
SEED = 234231
LIMIT = 30_000_000


def inputs():
    d.guard()
    meta = json.loads((d.HERE/'freeze.json').read_bytes())
    for f,h in meta['files'].items():
        require(sha(f)==h,'source drift')
    return dict(files={str(p):sha(p) for p in (HERE/'PLAN.md',HERE/'search.c',HERE/'study.py',
                    d.HERE/'freeze.json',d.HERE/'results.json',Path('pulse/bench.cpp'))},
                boards=meta['boards'],seed=SEED,limit=LIMIT)


def compiler(folder):
    return [*d.FLAGS,'-I'+str(folder),str(HERE/'search.c'),'-o',str(folder/'guest.elf')]


def compile_binary(r):
    (r.d/'common.h').write_bytes(d.headers()['common.h'])
    r.call('compiler',*compiler(r.d),timeout=60)
    r.call('flat','python3','-B','tools/flat.py',r.d/'guest.elf',r.d/'guest.bin',timeout=60)
    fw = (r.d/'guest.bin').read_bytes()
    require(0<len(fw)<0x4800,'code extent')
    return dict(firmware=digest(fw))


def job(name,fw):
    centers,windows,_ = d.original(name)
    base = json.loads((d.HERE/'results.json').read_bytes())['cases'][name]
    first = oracle.scores(windows[0],centers,0)
    mask = 1<<max(first,key=first.get)
    rows = windows[1]
    scores = oracle.scores(rows,centers,mask)
    require(mask==base['history'][1] and list(map(list,scores.items()))==base['scores'][1],
            'different round')
    payload = struct.pack('<6I10Q',mask,1,0,128,mask,0,*centers)
    payload += b''.join(struct.pack('<QI',x,y) for x,y in rows)
    end = 0x4800+len(payload)
    image = (fw.ljust(0x4800,b'\0')+payload).ljust(32768,b'\0')
    return dict(mask=mask,end=end,image=image,rows=rows,centers=centers,scores=scores,
                old=base['runs']['s-1-1'][0]['rounds'][0])


def launches(j,boards,name):
    for kind,modes in [('wired','014'),('serial','23')]:
        key = 'serial' if kind=='serial' else f"wired-{j['mask']:02x}"
        args = list(map(str,[SEED+CASES.index(name),LIMIT,j['end'],modes]))
        yield name+'-'+kind,boards[key],args


def run(root,wired,serial):
    manifest = inputs()
    root.mkdir(exist_ok=True,parents=True)
    if not (root/'manifest.json').exists():
        save(root/'manifest.json',manifest)
    require(manifest==json.loads((root/'manifest.json').read_bytes()),'different inputs')
    scope = sha(root/'manifest.json')
    fm = stage(root,'fw',compile_binary,dict(scope=scope))
    fw = (root/'fw'/fm['attempt']/'guest.bin').read_bytes()
    names = ['fw']
    for name in CASES:
        j = job(name,fw)
        for label,b,args in launches(j,manifest['boards'],name):
            exe = (serial if label.endswith('serial') else wired)/b['path']
            require(sha(exe)==b['sha256'],'simulator drift')
            def attempt(r):
                path = r.d/'image.bin'
                path.write_bytes(j['image'])
                out = r.call('sim',exe,path,r.d/'state',*args,timeout=60)
                require(j['image'][:0x7800] in (r.d/'state').read_bytes(),'different checkpoint')
                print(label, [s for s in out.splitlines() if s.startswith(('M ','E 4 ','Z '))],flush=True)
                return {}
            stage(root,label,attempt,dict(scope=scope,exe=b['sha256'],firmware=digest(fw),label=label))
            names.append(label)
    archive = root/'traces.zip'
    if archive.exists():
        return
    with ZipFile(root/'partial.zip','x') as z:
        write(z,'manifest.json',(root/'manifest.json').read_bytes())
        for label in names:
            path = root/label
            write(z,label+'/complete.json',(path/'complete.json').read_bytes())
            attempt = json.loads((path/'complete.json').read_bytes())['attempt']
            for f in sorted((path/attempt).iterdir()):
                if f.name!='guest.elf':
                    write(z,label+'/'+f.name,f.read_bytes())
    (root/'partial.zip').rename(archive)


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path)
    p.add_argument('--wired-root',type=Path,default=Path('runs/edge-v1'))
    p.add_argument('--serial-root',type=Path,default=Path('runs/edge-complete'))
    a = p.parse_args()
    if a.run:
        run(a.run,a.wired_root,a.serial_root)
    else:
        from .check import review
        review(HERE)


if __name__=='__main__':
    main()
