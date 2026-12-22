"""Serial recovery and byte comparisons. Reuse a tag only with identical inputs."""
from hashlib import sha256
from pathlib import Path
import sys

from tools.record import Run
from .check import HERE


def main(root):
    root.mkdir(exist_ok=True, parents=True)
    files = [*sorted(HERE.glob('*.py')), HERE/'protocol.json', HERE.parent/'bridge/cells.zlib']
    stamp = sha256(b''.join(p.read_bytes() for p in files)).hexdigest()
    version = root/'version'
    if version.exists() and version.read_text() != stamp:
        raise ValueError('changed source or corpus, supply a fresh tag')
    version.write_text(stamp)
    attempt = len(list(root.glob('attempt-*')))
    run = Run(root/f'attempt-{attempt}')
    for stage, module, path, limit in [
        ('hints','search',root/'hints',420), ('proof','generate',root,500),
        ('witness','witness',root/'examples.json',100), ('census','census',root,600),
        ('optima','optimum',root,600), ('ties','ties',root/'ties.json',180),
        ('complete','verify_optimum',root/'ties.zlib',230), ('edge','edge',root/'edge.json',80)
    ]:
        output = run.call(stage,'python3','-B','-m','eighth.'+module,path,timeout=limit)
        print(stage,output.strip().splitlines()[-1],flush=True)
    for name in ('proof.jsonl.xz','examples.json','blocks.zlib','summary.json',
                 'optima.json','optima.zlib','ties.json','ties.zlib','edge.json'):
        if (root/name).read_bytes() != (HERE/name).read_bytes():
            raise ValueError(name+' differs, retain for inspection')
        print(name, 'identical')
    print(run.call('check','make','eighth',timeout=240))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
