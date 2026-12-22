"""One serial clean-room repetition. Run from the repository root under tools/env.sh."""
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from tools.record import Run, require, save, sha
from .archive import Archive
from .audit import repeat
from .receipts import collect, digest
from . import isolate, noise, transfer, sparse, run as original, extend, standalone


def compare(path):
    """Compare deterministic products. Host times, dates and local paths legitimately change."""
    first=Archive('pulse/receipts.zip')
    second=Archive(path/'primary.zip')
    first.replay()
    second.replay()
    repeat(first,second)
    count = {'states':0,'traces':0,'firmware':0,'bitstreams':0,'ram':0}
    names={'state':'states','sim.out':'traces','guest.bin':'firmware','image.bin':'ram'}
    outputs={}
    def identical(source,dest):
        entries={}
        with ZipFile(source) as a, ZipFile(dest) as b:
            require(sorted(a.namelist())==sorted(b.namelist()),'rebuild coverage '+source)
            for key in a.namelist():
                leaf=key.split('/')[-1]
                if leaf not in names and not leaf.endswith('.bit'):
                    continue
                require(a.read(key)==b.read(key),'rebuild drift '+source+'/'+key)
                count[names.get(leaf,'bitstreams')]+=1
                entries[key]=digest(a.read(key))
        outputs[source]=dict(original=sha(source),members=len(entries),
                             digest=digest(json.dumps(entries,sort_keys=True).encode()))
    identical('pulse/receipts.zip',path/'primary.zip')
    for name in ['sparse','matched','transfer','noise']:
        identical('pulse/'+name+'.zip', path/(name+'.zip'))
    require(isolate.replay(path/'matched.zip')==isolate.replay(),'matched report')
    require(transfer.review(path/'transfer.zip')==transfer.review(transfer.BASE),'transfer report')
    require(noise.check(path/'noise.zip')==noise.check(),'null control')
    require(sparse.replay(path/'sparse.zip')==sparse.replay(sparse.BUNDLE),'sparse replay')
    require(count==dict(states=68,traces=68,firmware=8,bitstreams=21,ram=68),'fork count')
    report=dict(equal_bytes=count,route_reports=33,
                note='Route measurements agree. Absolute paths, build times and timestamps excluded.',
                bundles=outputs)
    print(count)
    return report


def rebuild(root):
    root.mkdir(exist_ok=True,parents=True)
    base=root/'processor'
    dedicated=root/'dedicated'
    # The long phases already checkpoint each successful individual stage.
    original.experiment(base)
    original.evaluation(base)
    extend.run(base)
    standalone.run(dedicated)
    if not (root/'primary.zip').exists():
        collect(base,dedicated,root/'primary.zip')
    # Short variants write to a new attempt when a previous one was interrupted.
    for module,name,extra in [('sparse','sparse',['--rebuilt','--archive']),
                              ('isolate','matched',['--bundle']),('transfer','transfer',['--bundle']),
                              ('noise','noise',['--bundle'])]:
        out=root/(name+'.zip')
        if out.exists():
            continue
        folder=root/(name+'-try'+str(len(list(root.glob(name+'-try*')))))
        runner=Run(folder)
        temp=folder/'archive.zip'
        runner.call('run',sys.executable,'-B','-m','pulse.'+module,'--run',folder/'build',
                    '--original',base,*extra,temp,timeout=240)
        temp.rename(out)
    save(root/'comparison.json',compare(root))


if __name__=='__main__':
    rebuild(Path(sys.argv[1]))
