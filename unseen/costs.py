"""Attribute the fixed gap by phase, reject cost omissions and check reporting totals."""
import json,math,sys
from itertools import accumulate
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from pathlib import Path
from .archive import Evidence
from .study import ROOT,lock
from tools.record import sha,require

PILOT=ROOT/'first.zip'


def early():
    with ZipFile(PILOT,'x') as z:
        for where in ['pilot/first','vector/pilot']:
            folder=Path('runs/unseen-'+where)
            for p in sorted(folder.rglob('*')):
                if not p.is_file():continue
                data=p.read_bytes()
                require(b'/Users/' not in data and b'/private/' not in data,'path')
                z.writestr(ZipInfo(where+'/'+str(p.relative_to(folder))),data,compress_type=ZIP_DEFLATED)
    PILOT.with_suffix('.sha256').write_text(sha(PILOT)+'  first.zip\n')


def compute():
    cfg=lock()
    require(sha(PILOT)==PILOT.with_suffix('.sha256').read_text().split()[0],'pilot')
    with ZipFile(PILOT) as z:
        for key,cost in [(0,81429),(3,74800)]:
            require(z.read(f'pilot/first/mode{key}.out').decode().splitlines()[-1]==f'Z 0 {cost}','pilot receipt')
    e=Evidence()
    phases=['setup','search','verify','install_check','serve','exit','slot_writes']
    sums={str(v):{k:0 for k in ['load','boot']+phases} for v in (8,9,10,11)}
    stage=set()
    byphase=set()
    for panel,n in cfg['panels'].items():
        for i in range(n):
            row=e.json(f'eval/{panel}-{i:02d}/complete.json')['strategies']
            def full(v):
                return [r['masks'][str((1<<g)-1)] for g,r in enumerate(row[v]['rows'])]
            for v,d in sums.items():
                totals={k:sum(x[k] for x in full(v)) for k in phases}
                totals.update(load=row[v]['load'],boot=row[v]['boot'])
                require(sum(totals.values())-totals['slot_writes']==row[v]['charged'],'deployment omission')
                if panel=='main':
                    for k in d:d[k]+=totals[k]
            both=list(zip(full('8'),full('9')))
            stage.add(tuple(b['cycles']-a['cycles'] for a,b in both))
            byphase.add(tuple(sum(b[k]-a[k] for a,b in both) for k in phases))
    require(stage=={(-77,43,143,324)} and byphase=={(0,676,0,-243,0,0,12)},'copy cost')
    stage,=stage
    prior=json.loads((ROOT/'audit.json').read_text())['host']['prior_to_eval_s']
    rate=25000000
    delta=sum(stage)
    return dict(primary_totals=sums,per_stage=stage,cumulative=list(accumulate(stage)),
                projected_per_history_s=delta/rate,
                uses_to_recover=[dict(extra_s=s,n=math.ceil(s*rate/delta)) for s in [0.001,1,prior]],
                programmable_saving=0)


if __name__=='__main__':
    if '--early' in sys.argv:early()
    text=json.dumps(compute(),sort_keys=True,indent=2)+'\n'
    path=ROOT/'costs.json'
    if '--write' in sys.argv:path.write_text(text)
    else:require(path.read_text()==text,'cost summary')
    print('Verified 128 complete deployment ledgers. Cumulative advantage in cycles',json.loads(text)['cumulative'])
