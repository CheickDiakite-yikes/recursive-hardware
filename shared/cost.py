"""Separate a native microbenchmark, serial host setup and modeled target time."""
import math,json,sys,statistics,zipfile
from pathlib import Path
from tools.record import Run,save,require,sha
from .migration_archive import EXTRA
from .chip import triple


def read():
    require(sha(EXTRA)==EXTRA.with_suffix('.sha256').read_text().split()[0],'digest')
    with zipfile.ZipFile(EXTRA) as z:
        rec=json.loads(z.read('migrate/migration.json'))
        f=z.read('migrate/replacement/try0/events.jsonl')
        routes=json.loads(z.read('routes/routes.json'))
    stages={v['stage']:v['wall_s'] for v in map(json.loads,f.splitlines())}
    choice=rec['inherited']['choice']
    ws={triple(t):n for t,n in choice['words']}
    selected=set(triple(t) for t in choice['winner'])
    require(selected==set(sorted(ws,key=ws.get,reverse=True)[:3]),'best')
    expected=[sum(ws[k] for k in selected)]+[v for k in ws if k in selected for v in [k,ws[k]]]
    return ws,expected,choice,stages,routes


def summarize(raw):
    ws,expected,choice,stages,routes=read()
    values=[list(map(int,l.split())) for l in raw.splitlines()]
    require(values[0]==expected and [r[0] for r in values[1:]]==list(range(21)),'native selection')
    out={}
    for label,index in [('kernel',1),('empty',2)]:
        ns=[r[index]/500000 for r in values[1:]]
        require(min(ns)>0,'timing')
        out[label]=dict(median=statistics.median(ns),low=min(ns),high=max(ns),ns=ns)
    rate=25e6
    scan=choice['direct']['arms'][1]['cycles']
    enabled=choice['search']['arms'][1]['cycles']
    out.update(scan_us=scan/25,enabled_us=enabled/25)
    out['uses']=[]
    for seeds in ([7],[7,19,41]):
        setup=sum(stages[k] for k in ['proof','fault','synth']+['pnr'+str(x) for x in seeds])
        for label in ['inherited','active','two_fixed']:
            saving=(routes[label]['cycles']-routes['replacement']['cycles'])/rate
            out['uses'].append(dict(seeds=seeds,setup=setup,saving=saving,versus=label,
                  panels=[math.ceil((setup+enabled/rate+sec)/saving) if saving>0 else None
                        for sec in (0,.1,1)]))
    return out


def run(path):
    r=Run(path)
    ws=read()[0]
    r.call('compiler','c++','--version')
    r.call('compile','c++','-std=c++17','-O3','shared/native.cpp','-o',r.d/'kernel')
    raw=r.call('trial',r.d/'kernel',*(v for item in ws.items() for v in item))
    save(r.d/'cost.json',summarize(raw))


if __name__=='__main__':
    if len(sys.argv)>1:run(sys.argv[1])
    else:
        path=Path('shared/native')
        out=summarize((path/'trial.out').read_text())
        require(out==json.loads((path/'cost.json').read_text()),'cost')
        print(out['kernel']['median'],out['uses'][0])
