import run as a
from pathlib import Path
import sys,json,statistics
from record import Run,save,require,sha
def read(p):return json.loads(p.read_text())
a.base=Path(sys.argv[1]);s=Path(sys.argv[2]);r=Run(sys.argv[3])
ref=read(s/'report.json')
fw=min(ref['tune'],key=ref['tune'].get)
# Pick one of the validation ties by smaller instruction count.
fixed=min(ref['validation'],key=lambda m:(ref['validation'][m],int(m).bit_count()))
rank=a.compile_guest(r,'classifier',['-DSWAR'])
results=[]
for case in ref['cases']:
    id=case['case'];orig=s/id
    meta=read(orig/'initial.json')
    known=meta['inherited'];ts=meta['tasks']
    pure=Run(r.d/('predict_'+id))
    exe=a.ex(known)
    state=a.checkpoint(pure,exe,rank,ts,known)
    raw=pure.call('test',exe,pure.d/'checkpoint',0,2000000)
    ev=[[int(x) for x in row.split()[1:3]] for row in raw.splitlines() if row.startswith('E ')]
    m,=[[int(x) for x in row.split()[1:]] for row in raw.splitlines() if row.startswith('M ')]
    orig_trace=read(orig/'fixed_on.json')
    require(ev==[[2,0]]+orig_trace['events'][-6:] and m[2]-m[1]==m[0] and m[4]==m[5]==0 and m[9]==0,'predictor')
    rival=a.one(r.d/('fixed_'+id),fw,int(fixed),ts,known)
    require(rival['digest']==orig_trace['digest'],'fixed work')
    results.append(dict(case=id,predict=m[0],staged=orig_trace['cycles'],fixed=rival['cycles']))
    print(results[-1])
# In-process native host, repeated solver with volatile inputs and observable result.
code=(s/'search.c').read_text()
src=code[:code.index('int main(int argc')].replace('static U tasks','static volatile U tasks').replace('static void emit','static volatile U sink; static void emit').replace('printf("%u %u\\n",type,data);','sink=(sink<<1)^type^data;')
file=r.d/'bench.c'
file.write_text(src+'#endif\n'+Path('adaptive/bench.inc').read_text())
exe=r.d/'host'
r.call('compile','cc','-O3','-DSWAR','-DNATIVE',file,'-o',exe)
val=read(s/'val0/initial.json')['tasks']
out=r.call('native',exe,*[f'{t:x}' for t in val])
samples=[int(l.split()[0])/10000 for l in out.splitlines()]
require(len(samples)==7 and min(samples)>0,'host')
save(r.d/'results.json',dict(fixed=fixed,controls=results,host_ns_per_suite=samples,median_ns=statistics.median(samples)))
print(samples)
