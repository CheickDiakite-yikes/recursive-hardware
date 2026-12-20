"""Clean-room check of a complete assigned lineage and its placed designs."""
import json,sys
from pathlib import Path
from ring.results.archive import Archive,sha_bytes,require,load,sha
from ring.packed.study import Experiment
from ring.packed.tasks import schedules,inputs

def replicate(archive,output,seed):
    a=Archive(archive)
    cfg=a.cfg
    root=Path(output)
    study=Experiment(root,'ring/protocol/confirm.json')
    require(study.cfg==cfg,'frozen spec')
    rows=study.lineage(seed,inputs(cfg,seed,schedules(cfg)[seed]))
    require(rows==[r for r in a.rows if r['seed']==seed],'row drift')
    count=0;routes=0;files=0
    for p in root.rglob('done.json'):
        key=str(p.parent.relative_to(root))
        d=load(p); directory=p.parent/d['attempt']
        saved=a.get(key+'/done.json')
        if key.startswith('cores/'):
            require(saved['result']['routes']==d['result']['routes'],'different placement')
            routes+=len(d['result']['routes'])
        for path,h in d['files'].items():
            if path.endswith(('.ops','image.bin','truth.bin','guest.bin','extension.v')) or path.endswith('.out') and key.startswith('p'):
                require(saved['files'][path]==h,'trace or binary drift '+key+'/'+path)
                if path.endswith('.out'):count+=1
                files+=1
    print(json.dumps(dict(seed=seed,matching_rows=len(rows),matching_logs=count,matching_placements=routes,matching_files=files)))
if __name__=='__main__':replicate(sys.argv[1],sys.argv[2],int(sys.argv[3]))
