import sys
from .measure import *
from .rules.oracle import target,teacher
r=Run(sys.argv[1])
seq=teacher(11,3)
prior=seq[:1]
t=target(seq[:2],4,211)
o=evaluate(t,prior,4)
core=build(Run(r.d/'universal'),ALL,[7])
fw=compile_fw(Run(r.d/'sw'),prior)
pair=paired(Run(r.d/'fork'),core,fw,t,4,prior,11,1200000,o)
print(pair,flush=True)
extra=Run(r.d/'generic')
state=checkpoint(extra,core,fw,t,4,prior)
print(arm(extra,core,state,'all',3,50000000,o))
