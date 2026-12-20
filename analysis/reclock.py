"""Compare the validation winner by routed frequency on the same streams."""
import sys,json
from pathlib import Path
sys.path[:0]=['adaptive','tools']
import run as a
from record import Run,save,require
a.base=Path(sys.argv[1])
s=Path(sys.argv[2]);r=Run(sys.argv[3]);ref=json.loads((s/'report.json').read_text())
fw=min(ref['tune'],key=ref['tune'].get)
rows=[]
for case in ref['cases']:
    id=case['case'];orig=s/id
    meta=json.loads((orig/'initial.json').read_text())
    target=json.loads((orig/'fixed_on.json').read_text())
    for m in [5,7]:
        fixed=a.one(r.d/(id+'_'+str(m)),fw,m,meta['tasks'],meta['inherited'])
        require(fixed['digest']==target['digest'],'work drift')
        rows.append(dict(case=id,mask=m,cycles=fixed['cycles']))
save(r.d/'results.json',rows)
