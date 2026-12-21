"""Fairness boundary. Native in-memory reference on trusted generated inputs only."""
import sys,json,subprocess,statistics,platform,tempfile,time
from pathlib import Path
from .study import ROOT
from .archive import Evidence
from .inspect import parse,digest
from tools.record import sha,require,save


def measure():
    e=Evidence()
    data=bytearray()
    expect=[]
    for i in range(64):
        prefix=f'eval/main-{i:02d}/try0/'
        data+=e.read(prefix+'image.bin')
        events=parse(e.read(prefix+'run8.out').decode())[1]
        expect.append([v for g in range(4) for tag,v,*_ in events[g,2**g-1]['events'] if tag==4])
    with tempfile.TemporaryDirectory() as d:
        cmd=['cc','-std=c11','-Wall','-Wextra','-Werror','-O3','unseen/native.c','-o']
        start=time.perf_counter()
        exe=str(Path(d)/'native')
        subprocess.run(cmd+[exe],check=True,timeout=60)
        built=time.perf_counter()
        result=subprocess.run([exe],input=data,capture_output=True,timeout=60,check=True)
        elapsed=time.perf_counter()-built
    lines=result.stdout.decode().splitlines()
    require([list(map(int,r.split())) for r in lines[21:]]==expect,'native outputs')
    ns=list(map(int,lines[:21]))
    return dict(host=platform.machine(),compiler=subprocess.check_output(['cc','--version']).decode().splitlines()[0],
                cmd=cmd+['<temporary>'],compile_seconds=built-start,elapsed=elapsed,batch_ns=ns,repeats=256,per_batch=16384,
                median_us=statistics.median(ns)/16384000,values=sum(map(len,expect)),source=sha('unseen/native.c'),
                input=digest(data),output=digest(json.dumps(expect).encode()))


if __name__=='__main__':
    data=measure()
    if '--write' in sys.argv:save(ROOT/'native.json',data)
    else:
        saved=json.loads((ROOT/'native.json').read_text())
        require(all(data[k]==saved[k] for k in ['source','input','output','values']),'native repeat')
    print(data)
