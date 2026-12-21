import subprocess,sys,json,statistics,tempfile,time
from pathlib import Path
from .archive import Archive
from .study import BASE
from tools.record import require,sha,save
from .model import digest


def native():
    e=Archive()
    blocks=[]
    wanted=[]
    for f in sorted(e.index):
        if f.startswith('l') and f.endswith('f/try0/image.bin'):
            blocks.append(e.read(f)[0x6800:0x6800+337*4])
            result=[]
            for line in e.read(f[:-9]+'sim.out').decode().splitlines():
                tag,*v=line.split()
                if tag=='M':selected=int(v[0]) in (3,0)
                if tag=='E' and selected and int(v[0]) in (2,4,5,6):result.append(int(v[1]))
            wanted.append(result)
    with tempfile.TemporaryDirectory() as d:
        exe=Path(d)/'cpu'
        cmd=['cc','-O3','-Wall','-Werror','-std=c11','rewire/native.c','-o']
        t=time.perf_counter()
        subprocess.run(cmd+[exe],timeout=60,check=True)
        built=time.perf_counter()
        out=subprocess.run([exe],input=b''.join(blocks),capture_output=True,timeout=60,check=True).stdout.splitlines()
    require(wanted==[list(map(int,line.split())) for line in out[21:]],'native outputs')
    values=list(map(int,out[:21]))
    return dict(jobs=len(wanted),words=sum(map(len,wanted)),compile_s=built-t,command=cmd+['<temp>'],
                reps=1024,batch_ns=values,source=sha('rewire/native.c'),outputs=digest(str(wanted).encode()),
                median_us_job=statistics.median(values)/1024000/len(wanted))


if __name__=='__main__':
    data=native()
    dest=BASE/'native.json'
    if '--write' in sys.argv:save(dest,data)
    else:require(all(json.loads(dest.read_text())[k]==data[k] for k in ('jobs','words','outputs','source')),'native repeat')
    print(data)
