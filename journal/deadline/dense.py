"""A second deadline calculation from plain text, plus the failed run."""
from collections import Counter
import json
from zipfile import ZipFile
from . import check,study
from tools.record import require
from pulse.receipts import digest


def samples(text):
    seen={}
    for line in text.splitlines():
        if line.startswith('M '):
            mode=int(line[2:])
            seen[mode]=[]
        if line.startswith('E 4 '):
            payload,t=map(int,line.split()[2:4])
            seen[mode].append((t+8194,(payload>>8)&255))
    return seen


def dense(emissions,size):
    empty=255
    values=bytearray([empty])*size
    for at,k in emissions:
        values[at:]=bytes([k])*(size-at)
    return values


def verify():
    results=json.loads((study.HERE/'results.json').read_bytes())
    with ZipFile(study.HERE/'traces.zip') as z:
        for name,row in results['cases'].items():
            w=samples(z.read(name+'-wired/sim.out').decode())
            p=samples(z.read(name+'-serial/sim.out').decode())
            size=1+max(v[-1][0] for v in (w[0],w[1],p[2]))
            arrays=[dense(v,size) for v in (w[0],w[1],p[2])]
            joint=Counter(zip(*arrays,strict=True))
            observed=Counter()
            for (a,b,c),count in joint.items():
                if a==b==255:
                    key='empty'
                elif a==255:
                    key='bypass_only'
                elif b==255:
                    key='enabled_only'
                elif a==b:
                    key='same'
                else:
                    key='different'
                observed[key]+=count
            require(size==row['last']+1 and observed==Counter(row['counts']),'deadline totals')
            first=0
            for interval in row['intervals']:
                n=interval['last']+1-first
                require(n>0 and first==interval['first'],'coverage')
                for label,values in zip(('enabled','bypass','P'),arrays,strict=True):
                    k=interval['winners'][label]
                    require(values.count(255 if k is None else k,first,first+n)==n,'deadline status')
                first+=n
            require(first==size,'final deadline')
            print(name,size,'integer deadlines',dict(observed))
    with ZipFile(study.HERE/'rejected.zip') as z:
        fw=z.read('fw/try0/guest.bin')
        text=z.read('optical-wired/try0/sim.out')
        meta=json.loads(z.read('optical-wired/complete.json'))
        require(digest(text)==meta['files']['try0/sim.out'] and
                digest(fw)==meta['sources']['firmware'],'rejected trial drift')
        arms=check.parse(text.decode(),False)
        try:
            check.check_arm(arms[1],1,study.job('optical',fw),fw,arms[7][1][1][0])
        except ValueError as exc:
            require(str(exc)=='wrong custom operation','unrelated failure')
            print('Rejected first attempt:',exc)
            return
        raise ValueError('wrong inherited term accepted')


if __name__=='__main__':
    verify()
