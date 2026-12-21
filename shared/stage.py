"""Bounded serial stages for the shared study (115 MiB for a complete run)."""
import json
import shutil
from tools.record import Run, require, save, sha


def stage(root,name,fn,sources):
    folder=root/name
    folder.mkdir(exist_ok=True,parents=True)
    done=folder/'complete.json'
    if done.exists():
        result=json.loads(done.read_text())
        require(result['sources']==sources,'source changed')
        for f,digest in result['files'].items():
            require(sha(folder/f)==digest,'stage modified')
    else:
        require(shutil.disk_usage(root).free>2*1024**3,'disk reserve')
        r=Run(folder/f'try{len(list(folder.glob("try*")))}')
        result=fn(r)
        result['attempt']=r.d.name
        result['sources']=sources
        result['files']={str(p.relative_to(folder)):sha(p) for p in r.d.rglob('*')
                         if p.is_file() and ('obj' not in p.parts or p.name=='Vsystem')}
        save(done,result)
    return result
