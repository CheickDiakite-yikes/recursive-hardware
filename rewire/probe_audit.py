"""Check all 512 inputs and retained RTL logs. Separate generator work from processor work."""
import json,sys
from collections import Counter
from math import sqrt
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from .archive import Archive
from .audit import csvfile
from .questions import params,record,LOCK
from .study import BASE,read
from .model import digest,image
from .repair import alternatives
from .dual_audit import cardinality
from .questions import make
from tools.record import require,sha

FILE=BASE/'probe.zip'


def wilson(k,n):
    z=1.959963984540054
    v=z*z
    return [k/n]+[(k+v/2+s*z*sqrt(k*(n-k)/n+v/4))/(n+v) for s in [-1,1]]


def pack(root):
    n,_=params()
    with ZipFile(FILE.with_suffix('.tmp'),'w') as out:
        for i in range(n):
            for f in sorted((root/f'probe{i:03d}').rglob('*')):
                if f.is_file():
                    b=f.read_bytes()
                    require(all(token not in b for token in [b'/Users/',b'/private/',b'ghp_',b'github_pat_']),'path')
                    out.writestr(ZipInfo(str(f.relative_to(root))),b,compress_type=ZIP_DEFLATED)
    FILE.with_suffix('.tmp').replace(FILE)
    FILE.with_suffix('.sha256').write_text(sha(FILE)+'  probe.zip\n')


def run(live=None):
    n,seed=params()
    require(sha(FILE)==FILE.with_suffix('.sha256').read_text().split()[0],'archive')
    z=ZipFile(FILE)
    fw=Archive().read('fw/try0/guest.bin')
    rows=[];elapsed=0
    for i in range(n):
        key=f'probe{i:03d}/'
        raw=json.loads(z.read(key+'complete.json'))
        for name,h in raw['files'].items():require(digest(z.read(key+name))==h,'file')
        pre=key+raw['attempt']+'/'
        for k,v in dict(lock=sha(LOCK),seed=seed,i=i,fw=digest(fw)).items():require(raw['sources'][k]==v,'source')
        def emit(t):
            require(z.read(pre+'ram.bin')==image(t,fw),'RAM')
            return z.read(pre+'sim.out').decode()
        result=record(seed,i,fw,emit)
        compare=[raw]
        if live:compare.append(read(live/key/'complete.json'))
        for obj in compare:
            require(all(obj[k]==v for k,v in result.items() if not k.endswith('_ns')),'trial')
            if result.get('usable'):
                require(obj['files'][obj['attempt']+'/sim.out']==raw['files'][raw['attempt']+'/sim.out'],'trace')
        g=result['stop']
        row=dict(i=i,stop=g,observed='',potential='',exact='',small_flag='',chosen='',accepted=0,cycles='',
                 prep=raw['setup_ns'],extra=raw.get('extra_ns',0))
        if g==4:
            r=alternatives(seed,i,4)
            require((r['original'],r['possible'],r['rescued'])==(result['original'],result['possible'],result['usable']),'replication')
            full=result['count']
            if full is None and r['possible']<24:full=cardinality(make(seed,i)[1],range(32))
            row.update(observed=r['original'],potential=r['possible'],exact=full,
                       small_flag=int(result['count'] is not None and result['count']<24),
                       chosen=' '.join(map(str,result['selected'])),accepted=int(result['usable']),cycles=result.get('cycles'))
            if result['usable']:
                ev=json.loads(z.read(pre+'events.jsonl'))
                require(not ev['exit'] and ev['stdout_sha']==digest(z.read(pre+'sim.out')),'run')
                elapsed+=ev['wall_s']
        rows.append(row)
    failed=[r for r in rows if r['stop']==4]
    ready=sum(r['stop']==5 for r in rows)
    eligible=ready+len(failed)
    rescued=[r for r in failed if r['accepted']]
    new=len(rescued)
    possible=sum(r['potential']>=24 for r in failed)
    out=dict(n=n,eligible=eligible,original=ready,after=ready+new,rescued=new,possible=possible,
             gain=wilson(new,eligible),conditional=wilson(new,possible),
             selected=Counter(len(r['chosen'].split()) for r in rescued),max_cycles=max(r['cycles'] for r in rescued),
             impossible=sum(r['exact'] is not None and r['exact']<24 for r in failed),
             flags=sum(r['small_flag'] for r in failed),host_s=sum(r['prep'] for r in rows)/1e9,
             extra_s=sum(r['extra'] for r in rows)/1e9,sim_s=elapsed)
    print(out)
    for name,body in [('probe.csv',csvfile(rows)),('probe.json',json.dumps(out,indent=2,sort_keys=True)+'\n')]:
        if '--write' in sys.argv:(BASE/name).write_text(body)
        else:require((BASE/name).read_text()==body,'output')


if __name__=='__main__':
    if '--pack' in sys.argv:pack(Path(sys.argv[2]))
    run(Path(sys.argv[2]) if '--live' in sys.argv else None)
