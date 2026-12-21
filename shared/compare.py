"""Path-independent comparisons of derived results, generated guests and raw trials."""
from collections import Counter
from pathlib import Path
import json,sys,zipfile
from tools.record import require,sha
from .export import ARCHIVE,clean,FOLDERS


def compare(root):
    root=Path(root)
    require(sha(ARCHIVE)==ARCHIVE.with_suffix('.sha256').read_text().split()[0],'archive digest')
    counts=Counter()
    with zipfile.ZipFile(ARCHIVE) as z:
        for name in z.namelist():
            f=Path(name)
            if f.parts[0] not in FOLDERS:continue
            if f.name in ('arm0.out','arm1.out','boot.out','trial.out','enumerate.out','small.out',
                          'compute.out','grid.json','loop.json','results.json','controls.json','result.json',
                          'witness.json','extension.v','spec.v','fault.v','ops0.bin','ops1.bin','guest.bin',
                          'image.bin','state'):
                data=(root/f).read_bytes()
                require(z.read(name)==data,'different '+name)
                counts[f.name]+=1
            elif f.name.startswith('route') and f.suffix=='.json':
                old=json.loads(z.read(name))
                new=json.loads(clean((root/f).read_bytes()))
                for key in ['fmax','utilization']:
                    require(old[key]==new[key],'different '+name+' '+key)
                counts['routes']+=1
            elif f.name in ('proof.out','fault.out'):
                outcome=b'SUCCESS!' if f.name=='proof.out' else b'FAIL!'
                require(outcome in z.read(name) and outcome in (root/f).read_bytes(),'proof '+name)
                counts['sat']+=1
    print(json.dumps(counts,sort_keys=True))


if __name__=='__main__':compare(sys.argv[1])
