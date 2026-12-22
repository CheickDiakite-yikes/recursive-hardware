"""Does the advantage still appear with no handwriting and no signal?"""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile
from shared.stage import stage
from tools.record import require, sha
from .archive import Archive
from .check import verify
from .build import guard, FULL, LOCK, sources, image
from .isolate import SEED, MODES, VARIANTS, BUNDLE, replay
from .transfer import choose, firmware
from .receipts import digest, collect

CASES=('uniform0','uniform1','uniform2','identical')
PATH=Path('pulse/noise.zip')


def workload(case):
    require(case in CASES,'unknown control')
    def draw(i):
        if case=='identical':
            return (0,0)
        # Separate bytes for the word and class. Rejection avoids label bias.
        for salt in range(128):
            raw=sha256(f'pulse-{case}/{i}/{salt}'.encode()).digest()
            if raw[8]<250:
                return int.from_bytes(raw[:8],'little'),raw[8]%10
        raise ValueError('label rejection')
    c=tuple(draw(i)[0] for i in range(10))
    windows=[[draw(10+128*g+i) for i in range(128)] for g in range(4)]
    service=[[draw(522+32*g+i) for i in range(32)] for g in range(4)]
    return c,windows,service


def run(root,original,bundle):
    guard()
    chip=original/'live'
    info=json.loads((chip/'complete.json').read_bytes())
    binary=info['attempt']+'/obj/Vsystem'
    exe=chip/binary
    require(info['sources']==dict(sources(),mask=None,seeds=LOCK['route_seeds'])
            and sha(exe)==info['files'][binary],'processor identity')
    programs=firmware()
    for case in CASES:
        c,w,s=workload(case)
        for name,fw in programs.items():
            def attempt(r):
                ram,end=image(fw,None,FULL,w,s,c)
                (r.d/'image.bin').write_bytes(ram)
                log=r.call('sim',exe,r.d/'image.bin',r.d/'state',SEED,LOCK['limit_cycles'],end,MODES,timeout=120)
                return verify(log,fw,None,FULL,w,s,c,MODES,LOCK['limit_cycles'],shared_service=True)
            stage(root,case+'-'+name,attempt,dict(fw=digest(fw),exe=sha(exe),case=case,
                  file=sha('pulse/noise.py'),check=sha('pulse/check.py'),matched=sha(BUNDLE)))
    collect(root,root/'no-chips',bundle)


def check(bundle=PATH):
    baseline=replay()
    _,v,k=choose(baseline,False)
    _,u,j=choose(baseline,True)
    a=Archive(bundle)
    with ZipFile('pulse/receipts.zip') as z:
        reference=json.loads(z.read('chain/complete.json'))['sources']['exe']
    programs=firmware()
    require(set(a.meta)=={x+'-'+v for x in CASES for v in VARIANTS},'control coverage')
    records={}
    for case in CASES:
        c,w,s=workload(case)
        metrics={}
        for name,fw in programs.items():
            key=case+'-'+name
            a.steps(key,['sim'])
            f,m=a.data[key],a.meta[key]
            ram,end=image(fw,None,FULL,w,s,c)
            require(f['image.bin']==ram and len(f['state'])>=len(ram)
                    and m['sources']['fw']==digest(fw) and a.events[key]['sim']['command'][3:]==
                    list(map(str,[SEED,LOCK['limit_cycles'],end,MODES])), 'control job')
            if Path(bundle)==PATH:
                require(m['sources']['exe']==reference,'different simulator')
            work=verify(f['sim.out'].decode(),fw,None,FULL,w,s,c,MODES,LOCK['limit_cycles'],shared_service=True)
            require(all(m[field]==x for field,x in work.items()),'control log')
            metrics[name]=work
        require(len({x['work'] for x in metrics.values()})==1,'unequal tasks')
        def ticks(variant,arm):
            return 8193+metrics[variant]['prefix']+metrics[variant]['arms'][arm]['cycles']
        active,static=ticks(v,k),ticks(u,j)
        rows=metrics[v]['stages']
        records[case]=dict(chosen=active,fixed=static,saving=static-active,
                           chosen_retired=metrics[v]['arms'][k]['retired'],
                           fixed_retired=metrics[u]['arms'][j]['retired'],
                           deleted=[((r['next']^r['parent']).bit_length()-1)//8 for r in rows],
                           correct=[max(y for _,y in r['scores']) for r in rows])
    return records


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path)
    p.add_argument('--original',type=Path,default=Path('runs/pulse-v1'))
    p.add_argument('--bundle',type=Path,default=PATH)
    args=p.parse_args()
    if args.run:
        run(args.run,args.original,args.bundle)
    print(json.dumps(check(args.bundle),sort_keys=True,indent=2))


if __name__=='__main__':
    main()
