"""Publish only portable inputs, receipts, traces and proofs. Keep all build directories locally."""
import json,zipfile,sys
from .study import load,inputs,manifest,Path,sha,require,batches,pack
from .sweep import ALL,select
from .freeze import qualify_extra
from .execute import digest

def add(z,key,raw):
    require('..' not in key and not key.startswith('/') and key not in z.NameToInfo,'bad export key')
    for flag in (b'/Users/',b'/private/',b'/home/',b'github_pat_',b'ghp_',b'BEGIN PRIVATE'):
        require(flag not in raw,'sensitive path '+key)
    z.writestr(zipfile.ZipInfo(key),raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=4)

def clean(p):
    return p.read_bytes().replace(str(Path.cwd()).encode()+b'/',b'./')

def export_cores(root,target):
    choices=select(root)
    qualify_extra(root,choices)
    require(choices==load('drift/protocol/confirm.json')['hardware'],'area drift')
    with zipfile.ZipFile(target,'x') as z:
        for series in ['screen','compact','challenge','layout','cross','cores','sweep','rewrite','qualified',
                       'fw','fast','early','pilot01']:
            base=root/series
            for p in sorted(base.rglob('*')):
                if not p.is_file() or any(par.name in ('obj','check') for par in p.parents):continue
                if p.name not in ('contract.v','extension.v','system.v','sim.cpp','bmc.out','proof.json','check.sby',
                     'job.sby','guest.bin','guest.c','events.jsonl','exe.json','report.json','done.json','result.json',
                     'route7.json','route19.json','route41.json'):continue
                add(z,str(p.relative_to(root)),clean(p))
        for key in ['dev01','dry01']:
            for p in sorted((root/key).glob('*/try*/outcome.json')):
                add(z,str(p.relative_to(root)),p.read_bytes())
        add(z,'choices.json',json.dumps(choices,sort_keys=True).encode())

def export_trials(base,root,target):
    ver=load(root/'run.json')
    require(ver==load('drift/protocol/confirm-lock.json')['study'] and inputs()==ver['inputs'],'wrong study')
    events=[json.loads(s) for s in (root/'progress.jsonl').read_text().splitlines()]
    require(len(events)==len(ver['tasks'])==len({e['batch'] for e in events}),'completion')
    checks={r['batch']:r['receipt'] for r in events}
    with zipfile.ZipFile(target,'x') as z, zipfile.ZipFile(target.with_name('bank-ops.zip'),'x') as banks:
        for name in ('run.json','machines.json','progress.jsonl'):
            add(z,name,(root/name).read_bytes())
        add(z,'ATTRIBUTION.md',Path('drift/sources.md').read_bytes())
        for key,fit,test in batches(ver['cfg'],base/'optdigits.zip'):
            folder=root/key
            require(sha(folder/'done.json')==checks[key],'changed receipt')
            obj=load(folder/'done.json')
            add(z,key+'/done.json',(folder/'done.json').read_bytes())
            add(z,key+'/held.bin',pack(test))
            for f,h in obj['files'].items():
                p=folder/f
                data=p.read_bytes()
                require(digest(data)==h,'changed measurement '+f)
                if p.name.endswith('.err'):
                    require(not data,'simulation stderr')
                    continue
                if p.name=='image.bin' or p.name=='boot.out':continue
                if p.name=='checkpoint' and not key.endswith('-00') and key!='uci00':continue
                add(banks if p.name=='m3.ops' else z,key+'/'+str(p.relative_to(folder/obj['attempt'])),data)

if __name__=='__main__':
    base=Path(sys.argv[1]);dest=Path(sys.argv[2])
    if len(sys.argv)==3:export_cores(base,dest)
    else:export_trials(base,base/sys.argv[3],dest)
    print(dest,sha(dest),dest.stat().st_size)
