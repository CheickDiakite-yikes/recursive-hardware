"""Score predictions made before reading the new measurements."""
from collections import Counter
import json
import sys

from .forecast import (HERE, SHARDS, challenge, shard, fit, marks, predict, s, save,
                       sha, require, Path, ZipFile)
from . import evidence as e

EXPECTED='28102bc75377be978d2737ac276b00a2dffc6ad49b62096d09430211939d0e30'
RESULTS=HERE/'forecast.json'


def compact(index,root):
    doc=json.loads((root/'challenge.json').read_bytes())
    require(doc=={'index':index,**{k:sha(k) for k in ('compound/forecast.py','compound/FORECAST.md')}},
            'wrong protocol')
    with shard(index):
        e.pack(root,'ordinary',root.with_suffix('.compact.zip'))


def compare(expected,observed):
    require(len(expected)==len(observed)==257,'missing event')
    errors=[]
    for j,((uses,guess),(actual,cost)) in enumerate(zip(expected,observed,strict=True),1):
        require(uses==actual,'independent call count mismatch')
        if cost!=guess:
            errors.append([j,guess,cost])
    return errors


def before(a,ref,ordinary):
    jobs=[]
    for i in SHARDS:
        for row,p,d,t,_ in challenge(a,i):
            gold=ref.oracle(t,row['prefix'],d)
            pred=predict(gold,d,*fit(ordinary,row['seed']))
            jobs.append([row['seed'],d,pred])
    encoded=(json.dumps(jobs,sort_keys=True,indent=2)+'\n').encode()
    require(len(jobs)==192 and s.digest(encoded)==EXPECTED,'predictions differ')
    return {(seed,d):pred for seed,d,pred in jobs}


def historical():
    """Post hoc fit check. The old results are development data."""
    counts=Counter()
    for name in ('ordinary','isolated'):
        with ZipFile(HERE/(name+'.zip')) as z:
            for seed in range(10001,10097):
                m,b=fit(z,seed)
                counts[f'{name} {m} {b}']+=1
                for p in ('original','fresh'):
                    xy=marks(lambda k:z.read(f'{seed}-{p}/'+k))
                    require(all(m*x+b==y for x,y in xy),'failed historical fit')
    return dict(counts)


def score(replay=None):
    a,ref=s.archive(),s.Reference()
    path=HERE/'ordinary.zip'
    require(sha(path)==e.PINS['ordinary'],'training archive')
    jobs=[]
    bundles=[]
    with ZipFile(path) as earlier:
        forecast=before(a,ref,earlier)
        for i in SHARDS:
            path=(Path(replay)/f'new{i}.compact.zip' if replay else HERE/f'depth-{i}.zip')
            with shard(i):
                verified,host=e.rows('ordinary',a,ref,path,48)
            bundles.append(dict(sha256=sha(path),resources=host))
            with ZipFile(path) as z:
                for item in verified:
                    seed=item['seed']
                    depth=int(item['panel'].removeprefix('depth'))
                    def read(k):
                        return z.read(f'{seed}-depth{depth}/'+k)
                    require(read('guest.bin')==earlier.read(f'{seed}-original/guest.bin'),'code changed')
                    obs=marks(read)
                    pred=forecast.pop((seed,depth))
                    errors=compare(pred,obs)
                    require(obs[-1][1]==item['interaction'],'terminal mismatch')
                    jobs.append(dict(seed=seed,depth=depth,fit=fit(earlier,seed),errors=errors,
                                     expected=pred[-1][1],actual=obs[-1][1],calls=pred[-1][0],
                                     winner=item['winner'],loss=item['loss'],runner_up=item['second_score'],
                                     bank_lead=item['bank_lead'],repeat=item['winner'] in (item['r1'],item['r2'])))
    require(not forecast,'missing job')
    summary={}
    for d in (1,7):
        part=[v for v in jobs if v['depth']==d]
        summary[str(d)]=dict(n=len(part),points=257*len(part),bad=sum(len(v['errors']) for v in part),
                             failed_jobs=sum(bool(v['errors']) for v in part),
                             positive=sum(v['actual']>0 for v in part),
                             strict_wins=sum(v['bank_lead']>0 for v in part),
                             min_gap=min(v['bank_lead'] for v in part),
                             min_loss=min(v['loss'] for v in part),
                             ties=sum(v['loss']==v['runner_up'] for v in part))
    return dict(predictions=EXPECTED,calibration=historical(),bundles=bundles,summary=summary,jobs=jobs)


if __name__=='__main__':
    args=sys.argv[1:]
    if len(args)==3 and args[0]=='pack':
        compact(int(args[1]),Path(args[2]))
    else:
        require(args in ([],['--write']) or (len(args)==2 and args[0]=='compare'),'usage')
        data=score(args[1] if args and args[0]=='compare' else None)
        # JSON has arrays where fit returned tuples.
        data=json.loads(json.dumps(data))
        if args==['--write']:
            save(RESULTS,data)
        else:
            expected=json.loads(RESULTS.read_bytes())
            if args:
                for obj in (data,expected):
                    del obj['bundles']
            require(data==expected,'forecast review changed')
        print(data['summary'])
