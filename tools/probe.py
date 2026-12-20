import sys
from record import Run
from hardware import build
from fork import checkpoint,arm
from oracle import SMOKE
r=Run(sys.argv[1])
op=int(sys.argv[2])
exe=build(r,op)
r.call('compile','sh','tools/firmware.sh',r.d/'fw')
meta=checkpoint(r,exe,r.d/'fw.bin',[SMOKE],op)
print(arm(r,exe,meta,'smoke',op))
