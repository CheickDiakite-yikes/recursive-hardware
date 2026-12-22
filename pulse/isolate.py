"""Keep hardware inference and installation, varying only the guest's search method."""
from argparse import ArgumentParser
from pathlib import Path
from zipfile import ZipFile
import json
from tools.record import Run, require, save, sha
from . import sparse
from .build import FULL, LOCK, guard, model, partition, image, execute, sources
from .check import verify
from .receipts import digest, write

MODES = '01234'
VARIANTS = ('scaled','small')
SEED = 2484373611
BUNDLE = Path('pulse/matched.zip')
FILES = ('guest.c','guest.bin','image.bin','state','sim.out','events.jsonl','meta.json')


def program(variant):
    require(variant in VARIANTS, 'variant')
    src = sparse.source(variant).split('int main(void)')[0]
    changes = [
        ('INLINE void run(U method)', 'static __attribute__((noinline)) void run(U method)'),
        ('method==0 && job->writable','job->writable'),
        ('infer(p[0],p[1],mask,method)', 'infer(p[0],p[1],mask,0)'),
        ('mask=design(p,mask,method);', '''// Starts at eight rows, deleting exactly one at each step.
        U use=method==3 ? (g>=2) : method;
        mask=design(p,mask,use);''')]
    for old,new in changes:
        require(src.count(old)==(2 if old.startswith('method==0') else 1),'unmatched edit')
        src = src.replace(old,new)
    return src+"""int main(void) {
    io[1]=1;
    U mode=io[0]; // the sham is presented as 1 by the monitor
    if(mode>3 || !job->writable || job->steps!=4 ||
       job->mask.lo!=~0u || job->mask.hi!=~0u) {io[7]=7;return 1;}
    run(mode);
    return 0;
}
"""


def run(dest, original):
    guard()
    chip = original/'live'
    entry = json.loads((chip/'complete.json').read_bytes())
    path = entry['attempt']+'/obj/Vsystem'
    exe = chip/path
    require(entry['sources']==dict(sources(),mask=None,seeds=LOCK['route_seeds'])
            and sha(exe)==entry['files'][path], 'unexpected simulator')
    w,s,_ = partition()
    for variant in VARIANTS:
        r = Run(dest/variant)
        c, elf, flat = (r.d/('guest.'+s) for s in ('c','elf','bin'))
        c.write_text(program(variant))
        r.call('compiler','zig','cc','-target','riscv32-freestanding','-mcpu=generic_rv32',
               '-mabi=ilp32','-ffreestanding','-nostdlib','-fno-stack-protector','-O3',
               '-mno-relax','-fomit-frame-pointer','-g0','-Wl,-T,src/link.ld',
               'src/start.S',c,'-o',elf)
        r.call('flat','python3','-B','tools/flat.py',elf,flat)
        execute(r,flat.read_bytes(),exe,None,FULL,w,s,MODES,SEED)
        save(r.d/'meta.json',dict(simulator=sha(exe),hashes={k:sha(r.d/k) for k in FILES[:-1]}))


def collect(root,dest):
    with ZipFile(dest,'x') as z:
        for v in VARIANTS:
            for f in FILES:
                write(z,v+'/'+f,(root/v/f).read_bytes())


def replay(path=BUNDLE):
    guard()
    w,s,_ = partition()
    with ZipFile(sparse.BASE) as z:
        baseline = json.loads(z.read('chain/complete.json'))
    report = {}
    with ZipFile(path) as z:
        require(sorted(z.namelist())==sorted(v+'/'+f for v in VARIANTS for f in FILES),'matched bundle')
        for v in VARIANTS:
            data = {f:z.read(v+'/'+f) for f in FILES}
            meta = json.loads(data['meta.json'])
            require(meta['hashes']=={k:digest(data[k]) for k in FILES[:-1]},'matched evidence')
            if Path(path)==BUNDLE:
                require(meta['simulator']==baseline['sources']['exe'],'simulator drift')
            fw = data['guest.bin']
            ram,end = image(fw,None,FULL,w,s,model())
            require(ram==data['image.bin'] and data['guest.c']==program(v).encode() and
                    len(data['state'])>=len(ram),'firmware')
            events = [json.loads(line) for line in data['events.jsonl'].splitlines()]
            require([e['stage'] for e in events]==['compiler','flat','sim'] and
                    all(e['exit']==0 and not e.get('timeout') for e in events)
                    and events[-1]['stdout_sha']==digest(data['sim.out'])
                    and events[-1]['command'][3:]==list(map(str,(SEED,LOCK['limit_cycles'],end,MODES))),
                    'execution mismatch')
            results = verify(data['sim.out'].decode(),fw,None,FULL,w,s,model(),MODES,LOCK['limit_cycles'],
                             shared_service=True)
            require(all(results[k]==baseline[k] for k in ('work','stages')), 'different choices')
            for k in ('service','install'):
                require(len({tuple(d[k] for d in a['stages']) for a in results['arms'].values()})==1,
                        'changed '+k)
            arms = {}
            for mode in MODES:
                m = results['arms'][mode]
                require(m['custom']==1316+{'0':5120,'1':0,'2':5120,'3':2560,'4':0}[mode],
                        'custom exposure')
                searches = [e['search'] for e in m['stages']]
                arms[mode] = dict(total=m['cycles'],search=sum(searches),windows=searches,
                                  other=m['cycles']-sum(searches),custom=m['custom'])
            report[v] = dict(checkpoint=digest(data['state']),bytes=len(fw),order=results['order'],
                             prefix=results['prefix'],work=results['work'],arms=arms)
    return report


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path)
    p.add_argument('--original',type=Path,default=Path('runs/pulse-v1'))
    p.add_argument('--bundle',type=Path,default=BUNDLE)
    args = p.parse_args()
    if args.run:
        run(args.run,args.original)
        collect(args.run,args.bundle)
    print(json.dumps(replay(args.bundle),sort_keys=True,indent=2))


if __name__=='__main__':
    main()
