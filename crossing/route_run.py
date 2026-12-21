from pathlib import Path
from tools.record import Run,require,save,sha
import json,sys

def execute(root):
    r=Run(root)
    exe=r.d/'search'
    r.call('build','c++','-std=c++17','-Wall','-Wextra','-O3','crossing/routes.cpp','-o',exe)
    data={}
    for n in [2,3,4]:
        for sym in ([1,0] if n<4 else [1]):
            row=json.loads(r.call(f'grid{n}-{sym}',exe,n,sym,timeout=180))
            data[f'{n}-{sym}']=row
            print(n,sym,row['orbits'],len(row['choices']),flush=True)
        if n<4:require([p['cost'] for p in data[f'{n}-1']['choices']]==[p['cost'] for p in data[f'{n}-0']['choices']],'symmetry changed prices')
    data['4-restricted']=json.loads(r.call('restricted',exe,4,1,'mono',timeout=180))
    save(r.d/'routes.json',dict(data=data,source=sha('crossing/routes.cpp')))


if __name__=='__main__':execute(Path(sys.argv[1]))
