"""Find which timestamps reveal ancestry on the original intact machines, then try a fault."""
from .break_clock import Bundle,need,relation,extract
from pathlib import Path
from collections import Counter
import sys,json


def marks(b,v,mode):
    now=False
    times=[]
    for line in b.read(f'run{v}.out').decode().splitlines():
        if line.startswith('G '):
            now=line.startswith(f'G 3 {mode} ')
        if not now or not line.startswith('E '):continue
        _,tag,val,t,inst,custom=map(int,['0']+line.split()[1:])
        if tag==3 and val>>28==11:break
        if tag==4 and val<1<<31:times.append((t,inst,custom))
    need(len(times)==2,'trials')
    return times


def run():
    bundle=Bundle('twins')
    equal=Counter();unequal=Counter()
    for i in range(32):
        pairs=[]
        for name in ('last','skip'):
            bundle.load(f'twins/{name}-{i:02d}')
            pairs.append({(v,m):marks(bundle,v,m) for v in range(12) for m in (range(8) if v in (0,6) else [7])})
        for (v,m),a in pairs[0].items():
            (equal if a==pairs[1][v,m] else unequal)[f'{v}/{m}']+=1
    # Timing measures the attempted use. The old early substitution creates
    # a shift in actual functions with the same intended parent operand.
    fault=Bundle('fault')
    failure=[]
    for i in range(32):
        fault.load(f'fault/skip-{i:02d}')
        h,k,_=list(relation(fault.ram))[-1]
        out=fault.read('v8f1.out').decode().split('G 3 7 ')[1]
        claim=next(int(line.split()[2])&255 for line in out.splitlines() if line.startswith('E 3 295279'))
        need(claim==44 and not h and k==40,'countercontrol')
        failure.append(i)
    return dict(equal=dict(equal),different=dict(unequal),claim_wrong_under_fault=failure)


if __name__=='__main__':
    rec=run()
    dest=Path('rewire/boundary.json')
    if '--write' in sys.argv:dest.write_text(json.dumps(rec,indent=2,sort_keys=True)+'\n')
    else:need(json.loads(dest.read_text())==rec,'boundary')
    print(rec['different'],sum(rec['equal'].values()))
