"""Test a frozen tick model on two new rotation-equivariant targets per assignment."""
from contextlib import contextmanager
from fractions import Fraction
from pathlib import Path
from zipfile import ZipFile
import json
import sys

from . import study as s
from .tasks import tasks, stream
from ring.rules.oracle import GROUPS, rot8, validate
from ring.measure import parse
from tools.record import require, save, sha

HERE=Path('compound')
SHARDS=range(4)


def random_table(seed,d):
    rng=stream(f'ring-forecast-v1/{seed}/{d}')
    t=bytearray(256)
    for width,starts in GROUPS:
        for x in starts:
            y=rng.randrange(1<<width)*(255//((1<<width)-1))
            for j in range(width):
                t[rot8(x,j)]=rot8(y,j)
    return validate(bytes(t))


def challenge(old,index):
    known={h for row in old.tasks.values() for h in row.values()}
    previous=list(tasks(old))
    known.update(s.digest(t[3]) for t in previous)
    parents=[t[0] for t in previous if t[1]=='original']
    require([r['seed'] for r in parents]==list(range(10001,10097)), 'order')
    for i,r in enumerate(parents):
        for depth in (1,7):
            t=random_table(r['seed'],depth)
            require(s.digest(t) not in known,'target collision')
            known.add(s.digest(t))
            if i//24==index:
                yield r,'depth'+str(depth),depth,t,None


@contextmanager
def shard(index):
    require(index in SHARDS,'index')
    previous=s.tasks
    try:
        s.tasks=lambda a: challenge(a,index)
        yield
    finally:
        s.tasks=previous


def marks(read):
    rows=[parse(read(k+'.out').decode())[0][1:] for k in ('first','second','neither','both')]
    require(all(len(v)==257 for v in rows),'candidate count')
    result=[]
    for a,b,n,d in zip(*rows,strict=True):
        require(a[:2]==b[:2]==n[:2]==d[:2] and a[4]==b[4] and d[4]==2*a[4]
                and n[4]==0,'different work')
        result.append((a[4],a[2]+b[2]-n[2]-d[2]))
    return result


def fit(z,seed):
    pts=marks(lambda k:z.read(str(seed)+'-original/'+k))
    (x,y),(u,v)=pts[0],pts[255]
    m=Fraction(v-y,u-x)
    intercept=y-x*m
    require(m.denominator==intercept.denominator==1,'noninteger fit')
    return int(m),int(intercept)


def predict(gold,depth,m,offset):
    calls=11+(depth-1)*256
    rows=[]
    for _,_,groups,_ in gold['bounds']:
        calls+=(depth-1)*(groups-1)
        rows.append((calls,m*calls+offset))
    return rows+[rows[-1]]


def run(root,index,pilot):
    stamp={file:sha(file) for file in ['compound/forecast.py','compound/FORECAST.md']}
    with shard(index):
        s.run(root,pilot)
    stamp['index']=index
    file=root/'challenge.json'
    if file.exists():
        require(json.loads(file.read_bytes())==stamp,'challenge changed')
    else:
        save(file,stamp)


if __name__=='__main__':
    mode,folder,index=sys.argv[1:]
    require(mode in ('pilot','run'),'mode')
    run(Path(folder),int(index),mode=='pilot')
