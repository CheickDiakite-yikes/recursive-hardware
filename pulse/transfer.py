"""Run the previously chosen program on Semeion without recompilation."""
from argparse import ArgumentParser
import json
from pathlib import Path
from zipfile import ZipFile
import zlib

from tools.record import require, sha
from shared.stage import stage
from . import fixed, isolate, sparse, support
from .archive import Archive
from .build import guard, FULL, LOCK, image, sources
from .check import verify
from .data_model import train, test
from .oracle import predictions
from .receipts import collect, digest
from .standalone import build_model

DATA=Path('pulse/data/semeion.data.zlib')
HASH='f43228ae3da5ea6a3c95069d53450b86166770e3b719dcc333182128fe08d4b1'
BASE=Path('pulse/transfer.zip')


def decode(line):
    fields=line.split()
    require(len(fields)==266 and set(fields[:256])<={b'0.0000',b'1.0000'}
            and set(fields[256:])<={b'0',b'1'} and fields[256:].count(b'1')==1,'record')
    word=0
    for i in range(64):
        x,y=2*(i%8),2*(i//8)
        idx=x+16*y
        if sum(fields[idx+j]==b'1.0000' for j in (0,1,16,17))>=2:
            word |= 1<<i
    return word,fields[256:].index(b'1')


def partition():
    data=zlib.decompress(DATA.read_bytes())
    require(digest(data)==HASH,'UCI table drift')
    rows=[decode(s) for s in data.splitlines()]
    unique={}
    conflicts=0
    for x,y in rows:
        conflicts+=int(unique.setdefault(x,y)!=y)
    require(len(rows)==1593 and len(unique)>=1380,'sample size')
    ordered=sorted(unique.items(),key=lambda p:digest(b'pulse-transfer-v1'+p[0].to_bytes(8,'little')))
    centers=[]
    for digit in range(10):
        group=[x for x,y in ordered[:640] if y==digit]
        require(group,'empty class')
        centers.append(sum(1<<i for i in range(64) if 2*sum((x>>i)&1 for x in group)>=len(group)))
    windows=[ordered[i:i+128] for i in range(640,1152,128)]
    services=[ordered[i:i+32] for i in range(1152,1280,32)]
    return rows,tuple(centers),windows,services,ordered[1280:],conflicts


def firmware():
    with ZipFile(isolate.BUNDLE) as z:
        return {v:z.read(v+'/guest.bin') for v in isolate.VARIANTS}


def run(root, original):
    guard()
    rows,c,w,s,held,_=partition()
    chip=original/'live'
    entry=json.loads((chip/'complete.json').read_bytes())
    path=entry['attempt']+'/obj/Vsystem'
    exe=chip/path
    require(entry['sources']==dict(sources(),mask=None,seeds=LOCK['route_seeds'])
            and sha(exe)==entry['files'][path], 'wrong processor')
    src={f:sha(f) for f in ['pulse/transfer.py','pulse/standalone.py','pulse/compiler.py',
                             'pulse/support.py','pulse/check.py','pulse/matched.zip',
                             'pulse/lock.json','rewire/shared.lpf',str(DATA)]}
    for name,fw in firmware().items():
        def attempt(r):
            ram,end=image(fw,None,FULL,w,s,c)
            (r.d/'image.bin').write_bytes(ram)
            log=r.call('sim',exe,r.d/'image.bin',r.d/'state',isolate.SEED,
                       LOCK['limit_cycles'],end,isolate.MODES,timeout=120)
            return verify(log,fw,None,FULL,w,s,c,isolate.MODES,LOCK['limit_cycles'],shared_service=True)
        rec=stage(root/'matched',name,attempt,dict(src,exe=sha(exe),fw=digest(fw)))
        print(name,{k:v['cycles'] for k,v in rec['arms'].items()},flush=True)
    seeds=LOCK['route_seeds']
    for name,mask in [('direct',FULL),('reduced',support.mask(c))]:
        rec=stage(root/'chips',name,lambda r:build_model(r,mask,seeds,c,rows),
                  dict(files=src,mask=mask,seeds=seeds))
        print(name,mask.bit_count(),rec['checks'],[(v['TRELLIS_COMB'],round(v['mhz'],2))
              for v in rec['routes']],flush=True)


def choose(arms, fixed_only):
    return min((value['total']+entry['prefix']+8193,v,k)
               for v,entry in arms.items() for k,value in entry['arms'].items()
               if k in ('012' if fixed_only else '0123'))


def review(bundle):
    guard()
    source=isolate.replay()
    scheduled=choose(source,False)
    fixed_arm=choose(source,True)
    a=Archive(bundle)
    require(set(a.meta)=={'direct','reduced',*isolate.VARIANTS}, 'stage identity')
    rows,c,w,s,held,conflicts=partition()
    cert=support.certificate(c)
    timings={}
    stages=None
    with ZipFile(sparse.BASE) as z:
        simulator=json.loads(z.read('chain/complete.json'))['sources']['exe']
    for name,fw in firmware().items():
        a.steps(name,['sim'])
        m,f=a.meta[name],a.data[name]
        ram,end=image(fw,None,FULL,w,s,c)
        require(ram==f['image.bin'] and m['sources']['fw']==digest(fw)
                and len(f['state'])>=len(ram) and a.events[name]['sim']['command'][3:]==
                list(map(str,[isolate.SEED,LOCK['limit_cycles'],end,isolate.MODES])), 'transfer job')
        if Path(bundle)==BASE:
            require(m['sources']['exe']==simulator,'processor changed')
        res=verify(f['sim.out'].decode(),fw,None,FULL,w,s,c,isolate.MODES,
                   LOCK['limit_cycles'],shared_service=True)
        require(all(res[k]==m[k] for k in res) and (stages is None or stages==res['stages']),'work drift')
        stages=res['stages']
        arms={}
        for k,value in res['arms'].items():
            searches=[z['search'] for z in value['stages']]
            arms[k]=dict(total=value['cycles'],search=sum(searches),windows=searches,
                         other=value['cycles']-sum(searches),custom=value['custom'])
        require(len({v['other'] for v in arms.values()})==1,'non-search time changed')
        for kind in ('service','install'):
            require(len({tuple(t[kind] for t in v['stages']) for v in res['arms'].values()})==1,
                    'unmatched '+kind)
        timings[name]=dict(prefix=res['prefix'],arms=arms,trace=digest(f['sim.out']),
                           checkpoint=digest(f['state']),order=res['order'])
    for name,mask in [('direct',FULL),('reduced',cert['mask'])]:
        a.circuit(name,mask,c,rows,cert)

    def total(choice):
        _,v,k=choice
        return timings[v]['arms'][k]['total']+timings[v]['prefix']+8193

    chosen=total(scheduled)
    rival=total(fixed_arm)
    best=choose(timings,True)
    opt=fixed.select(sum(w,[]),c)
    masks=[FULL]+[e['next'] for e in stages]+[opt['mask'],cert['mask']]
    labels=[predictions(held,c,m) for m in masks]
    require(labels[0]==labels[-1], 'changed exact decision')
    correct=[sum(x==y for x,(_,y) in zip(pred,held,strict=True)) for pred in labels]
    quality=100*(max(correct[0],correct[5])-correct[4])<=2*len(held)
    practical=100*chosen<=95*min(rival,best[0])
    shared={x for x,y in rows} & {x for x,y in train()+test()}
    return dict(raw=len(rows),duplicates=len(rows)-1280-len(held),conflicting_rows=conflicts,
                overlap=len(shared),heldout=len(held),exact_pixels=cert['count'],
                templates=[f'{x:016x}' for x in c],masks=[f'{x:016x}' for x in masks],
                order=['G0','G1','G2','G3','G4','one_shot','exact'],correct=correct,
                one_shot_design=opt['correct'],one_shot_ties=sum(v==opt['correct'] for _,v in opt['scores']),
                counts=timings,choice_calibration=scheduled,fixed_calibration=fixed_arm,
                chosen_cycles=chosen,fixed_cycles=rival,hindsight=best,
                saving_vs_best_percent=100*(best[0]-chosen)/best[0],passes_quality=quality,
                passes_timing=practical,pass_both=quality and practical,
                circuits={name:[dict(seed=r['seed'],mhz=r['mhz'],cells=r['TRELLIS_COMB'],ff=r['TRELLIS_FF'])
                          for r in a.meta[name]['routes']] for name in ('direct','reduced')},
                predictions=[[f'{x:016x}',y,*outs] for (x,y),outs in zip(held,zip(*labels,strict=True),strict=True)])


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path)
    p.add_argument('--original',type=Path,default=Path('runs/pulse-v1'))
    p.add_argument('--bundle',type=Path,default=BASE)
    args=p.parse_args()
    if args.run:
        run(args.run,args.original)
        collect(args.run/'matched',args.run/'chips',args.bundle)
    print(json.dumps(review(args.bundle),sort_keys=True,indent=2))


if __name__=='__main__':
    main()
