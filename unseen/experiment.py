"""Atomic job stages. Simulator interventions are separate from deployment work."""
from pathlib import Path
from time import perf_counter
import json,sys,random
from .compile import compiler,INPUTS
from .tasks import create,ram,seedof
from .inspect import check,STRATEGIES,digest
from tools.record import require,save,sha
from shared.stage import stage

FILES=INPUTS+['unseen/tasks.py','unseen/experiment.py','unseen/inspect.py','unseen/PROTOCOL.md']


def play(r,exe,fw,task,limit):
    image=r.d/'image.bin'
    image.write_bytes(ram(fw,task))
    save(r.d/'task.json',task)
    runs={}
    order=list(range(len(STRATEGIES)))
    seed=task['seed']
    random.Random(seed+333).shuffle(order)
    for v in order:
        d=r.d/str(v)
        d.mkdir()
        forks=v in (0,6)
        out=r.call(f'run{v}',exe,image,d,v,limit,seed&0xffffffff,int(forks),timeout=45)
        runs[str(v)]=check(task,fw,v,out,lambda f:(d/f).read_bytes(),limit,forks)
    require(len({rec['verdict'] for rec in runs.values()})==1,'unmatched success')
    return dict(order=order,strategies=runs)


def run(root,hardware,master,panels,tests,limit):
    info=json.loads((hardware/'core/complete.json').read_text())
    require(info['fit'] and all(sha(p)==v for p,v in info['sources'].items()),'board')
    exe,binpath=compiler(hardware,tests)
    fw=binpath.read_bytes()
    sources={p:sha(p) for p in FILES}
    sources.update(master=master,firmware=digest(fw),exe=sha(exe),tests=tests,limit=limit)
    known=set()
    for panel,n in panels.items():
        for i in range(n):
            task=create(master,panel,i,tests)
            for job in task['jobs']:
                for item in job['prim']+[job['reference']]:
                    require(item not in known,'duplicate primitive or target')
                    known.add(item)
            name=f'{panel}-{i:02d}'
            res=stage(root,name,lambda r:play(r,exe,fw,task,limit),dict(sources,task=name))
            print(name,*(res['strategies'][str(k)]['charged'] for k in range(len(STRATEGIES))),flush=True)


if __name__=='__main__':
    root,hardware=map(Path,sys.argv[1:3])
    run(root,hardware,'development-v1',{'dev':8},32,400000)
