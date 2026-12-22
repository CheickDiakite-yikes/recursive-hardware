"""Run the locked experiment. Stages resume after verification of file hashes."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from tools.record import require, sha, save
from shared.stage import stage
from . import fixed, native
from .build import LOCK, FULL, prepare, execute, guard, sources, model, partition
from .check import verify


def play(root, key, physical, start, windows, services, arms):
    fw, exe = prepare(root, physical, LOCK['route_seeds'])
    seed = int(sha256(key.encode()).hexdigest()[:8],16)
    inputs = dict(exe=sha(exe),fw=sha256(fw).hexdigest(),check=sha('pulse/check.py'),
                  oracle=sha('pulse/oracle.py'),seed=seed,arms=arms,physical=physical,start=start,
                  data=sha256(repr((windows,services)).encode()).hexdigest())

    def attempt(r):
        text = execute(r,fw,exe,physical,start,windows,services,arms,seed)
        t = time.monotonic_ns()
        result = verify(text,fw,physical,start,windows,services,model(),arms,LOCK['limit_cycles'])
        result.update(audit_ns=time.monotonic_ns()-t,state=sha(r.d/'state'))
        return result

    result = stage(root,key,attempt,inputs)
    print(key, [f"{entry['next']:016x}" for entry in result['stages']],
          {k:v['cycles'] for k,v in result['arms'].items()},flush=True)
    return result


def controls(windows, centers):
    rows = sum(windows, [])
    start = time.monotonic_ns()
    opt = fixed.select(rows,centers)
    elapsed = time.monotonic_ns()-start
    greedy = fixed.greedy(rows,centers)
    return dict(opt=opt,greedy=greedy,opt_ns=elapsed)


def experiment(root):
    guard()
    w,s,_ = partition()
    ct = model()
    # First run the live, uninterrupted chain. Its emissions supply the masks
    # for the subsequent hardware builds. Then redo each choice in the static chain.
    chain = play(root,'chain',None,FULL,w,s,'012345')
    host = stage(root,'native', lambda r:native.run(r,ct,w,s),
                 {f:sha(f) for f in ['pulse/native.py','pulse/native.c','pulse/oracle.py','pulse/lock.json']})
    require(host['masks']==[x['next'] for x in chain['stages']], 'native mismatch')
    stage(root,'controls',lambda r:controls(w,ct),dict(fixed=sha('pulse/fixed.py'),lock=sha('pulse/lock.json')))
    parent = FULL
    for g,entry in enumerate(chain['stages']):
        args = (parent,w[g:g+1],s[g:g+1],'012345')
        writable = play(root,'live'+str(g),None,*args)
        static = play(root,'static'+str(g),parent,*args)
        require(static['work']==writable['work'] and static['stages']==[entry], 'cross-design drift')
        parent = static['stages'][0]['next']
    prepare(root,parent,LOCK['route_seeds'])
    print('chain complete, final circuit built',flush=True)


def evaluation(root):
    guard()
    # The test program receives feature words only. Labels stay in the host.
    from .data_model import test
    rows = test()
    stages = json.loads((root/'chain/complete.json').read_text())['stages']
    final = stages[-1]['next']
    for label,physical in [('deployed',None),('compiled',final)]:
        for i in range(0,len(rows),512):
            play(root,label+str(i//512),physical,final,[[]],[rows[i:i+512]],'012')


if __name__=='__main__':
    root = Path(sys.argv[1])
    experiment(root)
    if sys.argv[2:] == ['--test']:
        evaluation(root)
    else:
        require(len(sys.argv)==2,'unknown flags')
