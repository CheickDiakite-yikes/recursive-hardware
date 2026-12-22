"""Run a separate RV32 program accepting a different batch count per gap."""
import json
from pathlib import Path
import struct
import sys
from zipfile import ZipFile,ZIP_DEFLATED
from tools.record import Run,require,sha,save
from .compare import pieces,DATA,NEW,HERE
from .device import study as d, replay as codec

ARCH = HERE/'unequal.zip'
OUT = HERE/'unequal.json'
EXTRA = [(0,0,0),(0,32,0),(0,0,32),(4,17,31)]
PATHS = ('0000','PPPP','0022','0123')
STEPS = sorted({k for p in PATHS for _,k in pieces(p)})


def program():
    text = (d.HERE/'kernel.c').read_text()
    old = 'U g=bits[mask], n=mask ? reps : 1;'
    require(text.count(old)==1,'source edit')
    # The original spare job word is fixed at 1 in this variant.
    return text.replace(old,'''U g=bits[mask], n=((const U*)0x47f0)[g];
        if (!n || n>1000000 || (!mask && n!=1)) { io[7]=6; return 0; }''').encode()


class Reps:
    """study.check uses range(n) once for every noninitial round."""
    def __init__(self,counts):
        self.counts = iter(counts)

    def __index__(self):
        return next(self.counts)


def files():
    return {**d.headers(),'unequal.c':program()}


def compile_fw(root):
    job = Run(root/'fw')
    for f,b in files().items():
        (job.d/f).write_bytes(b)
    args = d.compile_args(job.d)
    args[-3] = str(job.d/'unequal.c')
    job.call('compiler',*args,timeout=60)
    job.call('flat','python3','-B','tools/flat.py',job.d/'guest.elf',job.d/'guest.bin',timeout=60)
    return (job.d/'guest.bin').read_bytes()


def study(root=None):
    import contextlib
    meta = json.loads((d.HERE/'freeze.json').read_bytes())
    original = json.loads(DATA.read_bytes())
    blocks,rows,export = {},{},{}
    source = None if root else ZipFile(ARCH)
    with source if source else contextlib.nullcontext():
        fw = compile_fw(root) if root else source.read('fw/guest.bin')
        require(0<len(fw)<0x47f0,'firmware size')
        for k,v in {**files(),'guest.bin':fw}.items():
            if root:
                export['fw/'+k] = v
            else:
                require(source.read('fw/'+k)==v,'different source')
        def logs(key,folder,stdout):
            if root:
                export[key+'/commands'] = (folder/'events.jsonl').read_bytes()
            log = export[key+'/commands'] if root else source.read(key+'/commands')
            cmds = [json.loads(line) for line in log.splitlines()]
            require([c['stage'] for c in cmds]==(['compiler','flat'] if key=='fw' else ['sim'])
                    and all(c['exit']==0 and not c.get('timeout') and c['wall_s']>0 for c in cmds)
                    and (stdout is None or cmds[0]['stdout_sha']==d.digest(stdout)),'command record')
            return cmds
        logs('fw',root/'fw' if root else None,None)
        for name in NEW:
            inputs = d.example(d.suite(d.EXTRA)[name])
            ref = d.reference(inputs)
            old = original['cases'][name]
            require(all(old[k]==v for k,v in ref.items()),'different inputs')
            totals = {}
            for key,s,g,h,length in d.intervals():
                if key not in STEPS:
                    continue
                b = meta['boards'][d.chip(s,ref,h)]
                exe = Path('runs/edge-complete' if s else 'runs/edge-v1')/b['path']
                image,end = d.ram(fw,inputs,g,h,length,1,ref['history'])
                totals[key] = []
                for i,extras in enumerate(EXTRA):
                    label = f'{name}-{key}-{i}'
                    counts = [1]+[e+1 for e in extras]
                    buf = image[:0x47f0]+struct.pack('<4I',*counts)+image[0x4800:]
                    args = d.args(s,end,g,h,length,1)
                    if root:
                        require(sha(exe)==b['sha256'],'different simulator')
                        r = Run(root/label)
                        (r.d/'image.bin').write_bytes(buf)
                        r.call('sim',exe,r.d/'image.bin',r.d/'state',*args,timeout=60)
                        raw = (r.d/'sim.out').read_bytes()
                        state = (r.d/'state').read_bytes()
                        export[label+'/state'] = state
                        export[label+'/encoded'] = codec.encode(raw,blocks)
                    else:
                        raw = codec.decode(source.read(label+'/encoded'),lambda n:source.read(f'block/{n}'))
                        state = source.read(label+'/state')
                    cmd = logs(label,r.d if root else None,raw)[0]['command']
                    require(cmd[0]==str(exe) and cmd[3:]==args and buf[:0x7800] in state,'inputs')
                    reps = Reps(counts[max(1,g):g+length])
                    res = d.check(raw.decode(),fw,inputs,ref,s,g,h,length,reps)
                    require(next(reps.counts,None) is None,'missing count')
                    totals[key].append(res['ticks'])
            result = {}
            for p in PATHS:
                pieces_used = [k for _,k in pieces(p)]
                base = sum(old['runs'][k][0]['ticks'] for k in pieces_used)
                obs = [sum(totals[k][i] for k in pieces_used) for i in range(len(EXTRA))]
                slopes = [old['slopes'][f's-{g}-1' if h=='P' else f'w-{g}-{h}-1']
                          for g,h in enumerate(p) if g]
                errors = [t-obs[0]-sum(a*b for a,b in zip(slopes,x)) for t,x in zip(obs,EXTRA)]
                result[p] = dict(measured=obs,base_change=obs[0]-base,increment_errors=errors)
            rows[name] = dict(segments=totals,paths=result)
        if root:
            with ZipFile(root/'unequal.zip','x',compression=ZIP_DEFLATED,compresslevel=7) as z:
                for k,v in export.items():
                    z.writestr(k,v)
                for part,i in blocks.items():
                    z.writestr(f'block/{i}',part)
            require(not ARCH.exists(),'already saved')
            (root/'unequal.zip').replace(ARCH)
    return dict(source=sha(DATA),archive=sha(ARCH),binary=d.digest(fw),size=len(fw),
                extra=[list(x) for x in EXTRA],launches=len(NEW)*len(EXTRA)*len(STEPS),cases=rows)


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--run':
        root = Path(sys.argv[2])
        require(not root.exists() and not OUT.exists(),'use fresh paths')
        got = study(root)
        save(OUT,got)
    else:
        got = study()
        require(len(sys.argv)==1 and got==json.loads(OUT.read_bytes()),'unequal replay')
    print(got['launches'],{k:v['paths'] for k,v in got['cases'].items()})
