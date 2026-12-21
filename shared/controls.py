"""Fixed-work validation and two software challengers. Atomic per workload."""
import sys
from pathlib import Path
from tools.record import Run,require,sha,save
from frontier.study import stage
from .chip import execute
from .loop import tasks,verify_choice,packed
from .feedback import setup,pair


def compare(r,exe,fast,codes,child,units,words):
    base=codes[0]
    hard,_=pair(Run(r.d/'hardware'),fast,[base,child],units,words)
    soft=execute(Run(r.d/'software'),exe,codes[1:],*packed(words),limit=40000000)
    a,b=hard['arms']
    c,d=soft['arms']
    for arm,cert in [(c,False),(d,True)]:
        verify_choice(arm,words,cert)
        require(not arm['custom'],'software leak')
    require(c['events']==a['events'] and b['events']==a['events'],'exact disagreement')
    return dict(hardware=hard,software=soft,words=list(words.items()),
                row=[x['cycles'] for x in (a,b,c,d)]+[d['certified'],d['events'][-1][1]])


def run(root):
    root=Path(root)
    s,one,two=setup(root)
    exe=root/'base'/s['attempt']/'obj/Vsystem'
    fast=root/'child'/two['attempt']/'obj/Vsystem'
    skey=dict(controls=sha('shared/controls.py'),base=sha(root/'base/complete.json'),
              child=sha(root/'child/complete.json'))
    rows={}
    for name,w in tasks():
        rec=stage(root/'control',name,lambda r:compare(r,exe,fast,s['codes'],two['code'],two['units'],w),skey)
        print(name,rec['row'],flush=True)
        rows[name]=rec['row']
    save(root/'controls.json',rows)


if __name__=='__main__':run(sys.argv[1])
