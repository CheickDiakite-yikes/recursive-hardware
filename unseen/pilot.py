from pathlib import Path
import sys,json,random
from .tasks import create,ram
from .compile import compiler
from tools.record import Run,save


def pilot(root):
    exe,fw=compiler(root,32)
    r=Run(root/'first')
    data=create('early','pilot',0,32)
    print([j['target'] for j in data['jobs']],flush=True)
    save(r.d/'task.json',data)
    (r.d/'ram').write_bytes(ram(fw.read_bytes(),data))
    for mode in range(6):
        d=r.d/str(mode)
        d.mkdir()
        out=r.call('mode'+str(mode),exe,r.d/'ram',d,mode,2000000,137,int(mode==0))
        print(mode,out.splitlines()[-1],flush=True)


if __name__=='__main__':pilot(Path(sys.argv[1]))
