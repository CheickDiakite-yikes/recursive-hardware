"""Two worlds. Same timings? Manufacture a difference in ancestry, never in elapsed work by fiat."""
from copy import deepcopy
from pathlib import Path
import json,sys
from tools.record import require,sha
from shared.stage import stage
from .study import lock,seed
from .compile import compiler
from .tasks import IDENTITY,candidate,create,roll,reference
from .experiment import play
from .inspect import digest,STRATEGIES

N=32


def worlds(i):
    base=create(seed()+'/twins-v1','chain',i,32)
    past=[IDENTITY]+[j['reference'] for j in base['jobs'][:3]]
    new=base['jobs'][3]['prim']
    A,B=44,40
    funcs={k:candidate(past,new,k) for k in [A,B]}
    for g in (1,2):
        j=base['jobs'][g]
        require(candidate(past[:g]+[IDENTITY],j['prim'],j['target'])!=j['reference'],'irrelevant ancestor')
    same=[]
    different=[]
    for w in range(1<<15):
        if roll(funcs[A],w,6)==roll(funcs[B],w,6):
            if len(same)<11:same.append(w)
        elif not different:different.append(w)
        if len(same)==11 and different:break
    require(len(same)==11 and different,'unable to construct')
    for label,k,other in [('last',A,B),('skip',B,A)]:
        task=deepcopy(base)
        j=task['jobs'][3]
        fn=funcs[k]
        j.update(order=[other,k]+[x for x in j['order'] if x not in (A,B)],
                 examples=[w+(roll(fn,w,6)<<15) for w in same+different],reference=fn,target=k)
        ref=reference(j,past)
        require(ref['correct'] and [v&255 for v in ref['trial']]==[11,12],'last rejection')
        require((candidate(past[:3]+[IDENTITY],new,k)!=fn)==(label=='last'),'functional descent')
        yield label,task


FIELDS=('emit','cycles','search','setup','verify','install_check','serve','exit','loads','stores','retired',
        'fetch','ops','slot_reads','slot_writes','read_calls')


def compare(left,right):
    mismatch={key:0 for key in FIELDS}
    pairs=0
    for v in range(len(STRATEGIES)):
        a,b=[x['strategies'][str(v)] for x in [left,right]]
        require(a['verdict']==b['verdict']==0 and a['rows'][:3]==b['rows'][:3],'prefix')
        require(a['rows'][3]['winner']==44 and b['rows'][3]['winner']==40,'wrong winner')
        require(a['boot']==b['boot'] and a['load']==b['load'],'boot')
        x,y=a['rows'][3]['masks'],b['rows'][3]['masks']
        require(x.keys()==y.keys(),'fork coverage')
        for m in x:
            pairs+=1
            for key in FIELDS:mismatch[key]+=int(x[m][key]!=y[m][key])
    return dict(pairs=pairs,mismatch=mismatch)


def execute(root,hw):
    cfg=lock()
    exe,image=compiler(hw,cfg['tests'])
    fw=image.read_bytes()
    require(digest(fw)==cfg['firmware'],'changed firmware')
    for i in range(N):
        record=[]
        for label,task in worlds(i):
            name=f'{label}-{i:02d}'
            sources=dict(twins=sha('unseen/twins.py'),firmware=digest(fw),root=seed(),case=name,exe=sha(exe))
            record.append(stage(root,name,lambda r:play(r,exe,fw,task,cfg['cycles']),sources))
        print(i,json.dumps(compare(*record)),flush=True)


if __name__=='__main__':execute(*map(Path,sys.argv[1:3]))
