"""Hash every completed step. Package reproducible inputs, outputs and timing ledgers."""
from pathlib import Path
import json,sys,zipfile
from ring.packed.study import sha,load,require,sources,manifest
from ring.packed.backend import sha_bytes

def put(arc,name,data):
    require(name not in arc.NameToInfo and '..' not in name and not name.startswith('/'),'bad name')
    data=data.replace(str(Path.cwd()).encode()+b'/',b'./') if name.endswith(('proof.out','route7.json','route19.json','route41.json')) else data
    for pat in [b'/Users/',b'/private/',b'/home/',b'/var/folders/',b'github_pat_',b'ghp_',b'BEGIN PRIVATE']:
        require(pat not in data,'nonportable '+name)
    arc.writestr(zipfile.ZipInfo(name),data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=5)

def keep(key,name):
    if name.endswith('events.jsonl'):return True
    if key.startswith('cores/'):
        return name in ('hardware.json','extension.v','proof.out','route7.json','route19.json','route41.json')
    if key.startswith('firmware/'):return name in ('guest.bin','firmware.json')
    if '/g1/search' in key and name in ('fork/checkpoint','fork/fixed_on.ops','fork/image.bin'):return True
    return name.endswith(('.json','.out','truth.bin'))

def export(root,dest):
    root=Path(root)
    spec=load(root/'run.json')
    cfg=spec['cfg']
    require(spec['sources']==sources() and load(root/'tasks.json')==manifest(cfg),'wrong run')
    report=load(root/'report.json')
    require(report==sum([load(root/f'p{x}/result.json') for x in cfg['lineages']],[]),'wrong report')
    prog=[json.loads(x) for x in (root/'progress.jsonl').read_text().splitlines()]
    require(len(prog)==len(set(item['step'] for item in prog)),'progress duplication')
    with zipfile.ZipFile(dest,'x') as arc:
        for name in ['report.json','run.json','tasks.json','progress.jsonl']:
            put(arc,name,(root/name).read_bytes())
        for r in report:
            name=f"p{r['seed']}/g{r['stage']}/admission.json"
            require({k:v for k,v in r.items() if k!='held'}==load(root/name),'admission')
            put(arc,name,(root/name).read_bytes())
        for item in prog:
            key=item['step']
            end=root/key/'done.json'
            require(sha(end)==item['sha'],'completed step changed')
            receipt=load(end)
            put(arc,key+'/done.json',end.read_bytes())
            base=end.parent/receipt['attempt']
            for name,digest in receipt['files'].items():
                data=(base/name).read_bytes()
                require(sha_bytes(data)==digest,'modified '+str(base/name))
                if keep(key,name):put(arc,key+'/'+name,data)
    print(len(prog),'stages verified',Path(dest).stat().st_size,'bytes',sha(dest))
if __name__=='__main__':export(*sys.argv[1:])
