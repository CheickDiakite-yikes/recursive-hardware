"""Compare a newly generated Make run with the published study, excluding host costs."""
from pathlib import Path
import json,sys
def get(p):return json.loads(p.read_text())
def equal(x,y,name):
    if x!=y:raise ValueError('Mismatch '+str(name))
root=Path(sys.argv[1]);tag=sys.argv[2]
e=Path('evidence')
p=e/'pilot01'
fresh=root/'pilot01'
q=get(p/'report.json')
r=get(fresh/'report.json')
for k in ['pairs','best','budget','random','sham','metrics']:equal(q[k],r[k],k)
n=0
for old,new in [(p,fresh),(e/'adapt01',root/('adapt-'+tag)),(e/'controls01',root/('controls-'+tag)),(e/'reclock01',root/('reclock-'+tag))]:
    for file in sorted(old.rglob('*.out')):
        if file.name=='native.out':continue
        data=file.read_bytes()
        if not data.startswith((b'E 2 ',b'1 0 ')):continue
        equal(data,(new/file.relative_to(old)).read_bytes(),file)
        n+=1
    for file in old.rglob('image.bin'):
        equal(file.read_bytes(),(new/file.relative_to(old)).read_bytes(),file)
    if old.name=='adapt01':
        for k in ('cases','parents','validation','shortcut','deadline'):
            equal(get(old/'report.json')[k],get(new/'report.json')[k],k)
    if old.name=='controls01':equal(get(old/'results.json')['controls'],get(new/'results.json')['controls'],'controls')
    if old.name=='reclock01':equal(get(old/'results.json'),get(new/'results.json'),'fixed clocks')
print('Identical loaded images,',n,'boot and execution logs, all pairs, approvals and placement metrics.')
