"""Check source commitments, reconstruct RAM, re-score decisions, classify every failed job."""
import json,lzma,sys,base64
from pathlib import Path
from statistics import mean,median
from tools.record import require,sha
from .archive import Archive
from .study import read,BASE
from .model import digest,image,rand
from .dual import verify_lock,assess
from .capacity import census,rectangles
from .audit import csvfile

FILE=BASE/'dual.xz'


def pack(root):
    n,_=verify_lock()
    data={}
    for folder in [root/f'exact{i:03d}' for i in range(n)]+[root/'dual-fw']:
        for f in sorted(folder.rglob('*')):
            if not f.is_file() or f.suffix=='.elf' or (f.suffix=='.bin' and f.name!='guest.bin'):continue
            b=f.read_bytes()
            require(not any(x in b for x in [b'/Users/',b'/private/',b'ghp_',b'github_pat_']),'path')
            data[str(f.relative_to(root))]=base64.b64encode(b).decode() if f.suffix in ('.bin','.pre') else b.decode()
    FILE.with_suffix('.tmp').write_bytes(lzma.compress(json.dumps(data).encode(),preset=3))
    FILE.with_suffix('.tmp').replace(FILE)
    FILE.with_suffix('.sha256').write_text(sha(FILE)+'  dual.xz\n')


def cardinality(a,indices):
    # Retain all attainable weights per distinct bit matrix, even for >16 live relays.
    weights={0:1}
    for rect in rectangles(a,indices):
        nxt=weights.copy()
        for x,v in weights.items():nxt[x|rect]=nxt.get(x|rect,0)|(v<<1)
        weights=nxt
        require(len(weights)<500000,'state bound')
    k=sum(bool(v&0xff0000) for v in weights.values())
    if sum(bool(x) for x in rectangles(a,indices))<=12:
        require(k==census(a,indices)['distinct'],'independent count')
    return k


def classify(log,seed,i,g):
    a=[];taking=False
    for line in log.splitlines():
        if line.startswith('M '):taking=line=='M 0'
        if taking and line.startswith('E 6 '):a.append(int(line.split()[2]))
    require(len(a)==32,'rows')
    r=rand(seed,i,g+1)
    for _ in range(256):r.getrandbits(32)
    probes=r.sample(range(32),12)
    full=cardinality(a,range(32))
    seen=cardinality(a,probes)
    require(0<seen<=full,'subset')
    return full,seen,'graph' if full<24 else 'probes' if seen<24 else 'sample'


def check(live=None):
    n,seed=verify_lock()
    require(sha(FILE)==FILE.with_suffix('.sha256').read_text().split()[0],'checksum')
    z=json.loads(lzma.decompress(FILE.read_bytes()))
    data=[Archive().read('fw/try0/guest.bin'),base64.b64decode(z['dual-fw/try0/guest.bin'])]
    require(digest(data[1])==json.loads(z['dual-fw/complete.json'])['firmware'],'firmware')
    records=[]
    cost=0
    for i in range(n):
        key=f'exact{i:03d}/'
        obj=json.loads(z[key+'complete.json'])
        require(obj['sources']['guest']==list(map(digest,data)) and obj['sources']['seed']==seed,'binding')
        for f,h in obj['files'].items():
            if not f.endswith('.bin'):require(digest(base64.b64decode(z[key+f]) if f.endswith('.pre') else z[key+f].encode())==h,'raw data')
        path=obj['attempt']+'/'
        for ev in map(json.loads,z[key+path+'events.jsonl'].splitlines()):
            require(ev['exit']==0 and ev['stdout_sha']==obj['files'][path+ev['stage']+'.out'],'event')
            cost+=ev['wall_s']
        def invoke(g,m,t):
            name=path+f'g{g}m{m}'
            require(digest(image(t,data[m]))==obj['files'][name+'.bin'],'input image')
            return z[key+name+'.out']
        rec=assess(seed,i,invoke,data)
        require(all(rec[k]==obj[k] for k in rec),'changed result')
        if live:
            other=read(live/key/'complete.json')
            require(all(rec[k]==other[k] for k in rec),'live replay')
            require(all(other['files'][f]==h for f,h in obj['files'].items() if not f.endswith('.jsonl')),'traces')
        g=len(rec['stages']);last=rec['stages'][-1]
        row=dict(index=i,answered=g,ready=last.get('ready'),flag=last.get('issued'),
                 live=last['live'],classes=last['classes'],first=last['first'],simple=last['simple'],
                 extra=last.get('delta'),base=last.get('base'),full=last.get('upper'),observed='',cause='ready')
        if not row['ready']:
            full,seen,cause=classify(z[key+path+f'g{g}m0.out'],seed,i,g)
            require(row['full'] in (None,full) and (not row['flag'] or full<24),'false certificate')
            row.update(full=full,observed=seen,cause=cause)
        records.append(row)
    valid=[r for r in records if r['answered']==3]
    require(all(r['simple']<=r['first']<=r['flag'] for r in valid),'nested')
    report=dict(started=n,eligible=len(valid),ready=sum(r['ready'] for r in valid),
        declared=sum(r['flag'] for r in valid),false=sum(r['flag']*r['ready'] for r in valid),
        first=sum(r['first'] for r in valid),simple=sum(r['simple'] for r in valid),
        counted=sum(r['live']<10 for r in valid),mean_overhead=mean(r['extra'] for r in valid),
        median_overhead=median(r['extra'] for r in valid),max_overhead=max(r['extra'] for r in valid),
        sum_overhead=sum(r['extra'] for r in valid),
        non_ready={k:sum(r['cause']==k for r in valid) for k in ['graph','probes','sample']},
        early={k:sum(r['cause']==k and r['answered']<3 for r in records) for k in ['graph','probes','sample']},
        timed_simulator_s=cost)
    for name,s in [('dual.json',json.dumps(report,sort_keys=True,indent=2)+'\n'),('dual.csv',csvfile(records))]:
        if '--write' in sys.argv:(BASE/name).write_text(s)
        else:require((BASE/name).read_text()==s,'reproduction')
    print(report)


if __name__=='__main__':
    if '--pack' in sys.argv:pack(Path(sys.argv[2]))
    check(Path(sys.argv[2]) if '--live' in sys.argv else None)
