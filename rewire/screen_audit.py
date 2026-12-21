"""Replay both binaries and disaggregate graph, observation and sampling ceilings."""
import csv,io,json,sys
from pathlib import Path
from statistics import mean,median
from zipfile import ZipFile,ZIP_DEFLATED,ZipInfo
from tools.record import require,sha
from .archive import Archive
from .study import read,BASE,params
from .model import digest,image,rand,initial
from .screen import LOCK,ROOT,assess
from .capacity import census

ZIP=BASE/'screen.zip'


def pack(root):
    with ZipFile(ZIP.with_suffix('.tmp'),'w') as z:
        for folder in sorted(root.glob('check*'))+[root/'screen-fw']:
            for f in sorted(folder.rglob('*')):
                if not f.is_file() or f.name=='guest.elf':continue
                data=f.read_bytes()
                require(b'/Users/' not in data and b'/private/' not in data,'path')
                z.writestr(ZipInfo(str(f.relative_to(root))),data,compress_type=ZIP_DEFLATED)
    ZIP.with_suffix('.tmp').replace(ZIP)
    ZIP.with_suffix('.sha256').write_text(sha(ZIP)+'  screen.zip\n')


def check(live=None):
    require(sha(ZIP)==ZIP.with_suffix('.sha256').read_text().split()[0],'checksum')
    draw=read(ROOT);lock=read(LOCK)
    require(draw['lock']==sha(LOCK) and all(sha(f)==v for f,v in lock['sources'].items()),'binding')
    z=ZipFile(ZIP)
    data=[Archive().read('fw/try0/guest.bin'),z.read('screen-fw/try0/guest.bin')]
    require(digest(data[1])==json.loads(z.read('screen-fw/complete.json'))['firmware'],'firmware')
    records=[]
    cost=0
    for i in range(lock['n']):
        key=f'check{i:03d}/'
        obj=json.loads(z.read(key+'complete.json'))
        for f,h in obj['files'].items():require(digest(z.read(key+f))==h,'raw data')
        prefix=key+obj['attempt']+'/'
        for ev in map(json.loads,z.read(prefix+'events.jsonl').splitlines()):cost+=ev['wall_s']
        def invoke(i,g,m,t):
            name=prefix+f'g{g}m{m}'
            require(image(t,data[m])==z.read(name+'/image.bin'),'wrong image')
            return z.read(name+'.out').decode()
        rec=assess(draw['root'],i,invoke,data)
        require(all(rec[k]==obj[k] for k in rec),'changed screen')
        if live:
            other=read(live/key/'complete.json')
            require(all(rec[k]==other[k] for k in rec),'fresh replay')
        g=len(rec['stages'])
        last=rec['stages'][-1]
        row=dict(index=i,answered=g,ready=rec['next_job'],flag=last['issued'],live=last['live'],classes=last['classes'],
                 limit=last['upper'],extra=last['delta'],all_extra=sum(j['delta'] for j in rec['stages']),
                 base=last['base'],full='',observed='',cause='ready')
        if rec['next_job']!=True:
            # Reconstruct directly from emitted configuration words in the original program.
            r=rand(draw['root'],i,g+1)
            for _ in range(256):r.getrandbits(32)
            probes=r.sample(range(32),12)
            log=z.read(prefix+f'g{g}m0.out').decode()
            a=[]
            for line in log.splitlines():
                if line.startswith('M '):taking=line=='M 0'
                if taking and line.startswith('E 6 '):a.append(int(line.split()[2]))
            require(len(a)==32,'rows')
            full=census(a,range(32))['distinct'];seen=census(a,probes)['distinct']
            require(seen<=full and (not row['flag'] or full<=row['limit']<24),'upper bound')
            row.update(full=full,observed=seen,cause='graph' if full<24 else 'probes' if seen<24 else 'sample')
        records.append(row)
    valid=[r for r in records if r['answered']==3]
    report=dict(started=len(records),eligible=len(valid),ready=sum(r['ready'] for r in valid),
        declared=sum(r['flag'] for r in valid),false=sum(r['flag']*r['ready'] for r in valid),
        simple=sum(r['live']<=4 for r in valid),mean_overhead=mean(r['extra'] for r in valid),
        max_overhead=max(r['extra'] for r in valid),all_extra=sum(r['all_extra'] for r in records),
        non_ready={k:sum(r['cause']==k for r in valid) for k in ['graph','probes','sample']},
        early={k:sum(r['cause']==k and r['answered']<3 for r in records) for k in ['graph','probes','sample']},
        timed_simulator_s=cost)
    out=io.StringIO()
    w=csv.DictWriter(out,fieldnames=list(records[0]),lineterminator='\n')
    w.writeheader();w.writerows(records)
    for name,s in [('screen.json',json.dumps(report,sort_keys=True,indent=2)+'\n'),('screen.csv',out.getvalue())]:
        if '--write' in sys.argv:(BASE/name).write_text(s)
        else:require((BASE/name).read_text()==s,'reproduction')
    print(report)


if __name__=='__main__':
    if '--pack' in sys.argv:pack(Path(sys.argv[2]))
    check(Path(sys.argv[2]) if '--live' in sys.argv else None)
