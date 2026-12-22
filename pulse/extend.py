"""Exploratory support comparison and persistent-hardware falsifiers."""
from functools import reduce
import json
import operator
from pathlib import Path
import sys
from .build import FULL, LOCK, model, guard, prepare, partition, execute
from .check import verify
from .run import play
from .data_model import test
from shared.stage import stage
from tools.record import require, sha


def exact_mask():
    return reduce(operator.or_, model()) ^ reduce(operator.and_, model())


def persistent(root,key,physical,windows,services):
    fw,exe = prepare(root, physical, LOCK['route_seeds'])
    # Use precisely the live image format. Neither selected arm reads
    # writable or executes a write. Both explicitly mask the operands.
    def run(r):
        trace=execute(r, fw,exe,None,physical,windows,services,'25',131)
        return verify(trace,fw,physical,physical,windows,services,model(),'25',LOCK['limit_cycles'])
    return stage(root,key,run,dict(exe=sha(exe),check=sha('pulse/check.py'),
                                   lock=sha('pulse/lock.json'),extend=sha('pulse/extend.py'),
                                   guest=sha('pulse/guest.c'),physical=physical))


def run(root):
    guard()
    chain = json.loads((root/'chain/complete.json').read_text())
    w,s,_ = partition()
    for g in [0,1]:
        mask = chain['stages'][g]['parent']
        result = persistent(root,'persistent'+str(g),mask,w[g:],s[g:])
        require(result['stages']==chain['stages'][g:],'persistent rival diverged')
    rows = test()
    for label,physical,mask in [('exact', exact_mask(),exact_mask()),
                                ('writeexact',None,exact_mask()),('unpruned',FULL,FULL)]:
        for i in range(0,len(rows),512):
            play(root,label+str(i//512),physical,mask,[[]],[rows[i:i+512]],'012')


if __name__=='__main__':
    run(Path(sys.argv[1]))
