import sys
from record import Run,save,require,sha
from oracle import SMOKE,FAULT,verify,truth
def smoke(dest):
    r=Run(dest)
    exe=r.d/'native'
    r.call('compile','cc','-std=c11','-DNATIVE','-O3','-Wall','-Werror','src/designer.c','-o',exe)
    outs=[r.call('trace'+str(i),exe,0,0,f'{SMOKE:08x}') for i in (1,2)]
    require(outs[0]==outs[1],'trace drift')
    trace=[tuple(map(int,l.split())) for l in outs[0].splitlines()]
    (err,s,h,l),=verify(trace,[SMOKE],0)
    require(err==0 and s<4 and SMOKE&65535==SMOKE>>16,'four-input target')
    rows=[dict(row=i,target=(SMOKE>>i)&1,found=(truth(s,h,l)>>i)&1,fault=(FAULT>>i)&1) for i in range(16)]
    require([r['row'] for r in rows if r['target']!=r['fault']]==[11,15],'broken control')
    result=dict(table=hex(SMOKE&65535),circuit=[s,h,l],rows=rows,trace_sha=sha(r.d/'trace1.out'),source=sha('src/designer.c'))
    save(r.d/'result.json',result)
    print(result)
if __name__=='__main__': smoke(sys.argv[1])
