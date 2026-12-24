"""Exploratory intervention after inspecting interactions. Same RTL, different compiler visibility."""
from pathlib import Path
import json
import sys
from . import study
from tools.record import require,sha,save


def isolated(prefix,source=study.sources):
    code,header=source(prefix)
    left='b=c;c=out; } { U C=c,L=left(c),R=right(c);'
    right='b=c;c=out; } __asm__ volatile("" : "+r"(c), "+r"(b)); { U C=c,L=left(c),R=right(c);'
    return code,study.replace(header,left,right)


def run(root,pilot):
    root.mkdir(exist_ok=True,parents=True)
    stamp=root/'barrier.json'
    note={'barrier':sha(__file__),'plan':sha('compound/BARRIER.md')}
    if stamp.exists():
        require(json.loads(stamp.read_bytes())==note,'wrong intervention')
    else:
        require(not any(root.iterdir()),'use a new folder')
        save(stamp,note)
    ordinary=study.sources
    study.sources=isolated
    try:
        study.run(root,pilot)
    finally:
        study.sources=ordinary


if __name__=='__main__':
    require(len(sys.argv)==3 and sys.argv[1] in ('pilot','run'),'pilot|run DIRECTORY')
    run(Path(sys.argv[2]),sys.argv[1]=='pilot')
