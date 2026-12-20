"""Local deployment comparator. Replay the exact primary tasks on the host."""
import json,sys,statistics,time
from pathlib import Path
from ring.results.archive import Archive,name,require,sha,sha_bytes
from ring.packed.backend import Run,save,generate

def bench(path,root):
    a=Archive(path)
    root=Path(root)
    root.mkdir(parents=True,exist_ok=True)
    spec={'sources':{k:sha(k) for k in ('ring/packed/search.c','ring/packed/bench.inc','ring/results/native.py')},
          'archive':sha(path)}
    stamp=root/'spec.json'
    if stamp.exists():require(json.loads(stamp.read_text())==spec,'version')
    else:save(stamp,spec)
    records=[]
    for r in a.rows:
        if r['stage']!=1:continue
        seed=r['seed']
        target=root/str(seed)
        done=target/'done.json'
        if done.exists():
            doc=json.loads(done.read_text())
            for k,h in doc['files'].items():require(sha(target/k)==h,'modified bench')
            records.append(doc['result'])
            continue
        work=Run(target/('try%d'%len(list(target.glob('try*')))))
        (work.d/'bank.h').write_text(generate(r['prefix']))
        args=['cc','-O3','-DNATIVE','-DSCREEN','-std=gnu11','-I'+str(work.d),'ring/packed/search.c']
        work.call('test_build',*args,'-o',work.d/'test')
        work.call('bench_build',*args,'-DBENCH','-o',work.d/'bench')
        task=a.raw(f'p{seed}/g1/search/fork/image.bin')[0x6800:0x6830]
        (work.d/'input.bin').write_bytes(task)
        # POSIX shell only redirects stdin. No archive values are interpolated.
        run=['sh','-c','exec "$1" 0 < "$2"','bench']
        lines=work.call('test',*run,work.d/'test',work.d/'input.bin').splitlines()
        trace,_=a.trace(f'p{seed}/g1/search/fork/fixed_off')
        require([[int(z) for z in ln.split()] for ln in lines]==[[1,0]]+[e[:2] for e in trace],'native decisions')
        out=work.call('bench',*run,work.d/'bench',work.d/'input.bin')
        ns,sink=zip(*[map(int,row.split()) for row in out.splitlines()])
        require(len(ns)==9 and min(ns)>0 and any(sink),'bench failure')
        events=[json.loads(row) for row in (work.d/'events.jsonl').read_text().splitlines()]
        record=dict(seed=seed,ns_per_1000=ns,checksum=sink,median_ns=statistics.median(ns)/1000,
                    timing=events,input=sha_bytes(task),same_trace=True)
        files={str(f.relative_to(target)):sha(f) for f in work.d.iterdir() if f.is_file()}
        save(done,dict(files=files,result=record))
        records.append(record)
    save(root/'native.json',dict(spec=spec,runs=records))
    print(len(records),'tasks, median of within-task medians in ns',statistics.median(x['median_ns'] for x in records))
if __name__=='__main__':bench(*sys.argv[1:])
