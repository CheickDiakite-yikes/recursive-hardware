"""Ablate the terminal requirement and then the return of A. Keep the first solver pinned."""
from pathlib import Path
from fractions import Fraction as F
from tools.record import Run,require,sha,save
from .odds import hull,decide,line
from .frontier import trace,literal
import json,sys


def variant(source,remove_tail):
    def replace(old,new):
        nonlocal source
        require(source.count(old)==1,'unrecognized source')
        source=source.replace(old,new)
    replace('back.push_back(start);','back.push_back(Layer(N,0));')
    replace('assert(x==full);','assert(!forward||x==full);')
    if remove_tail:
        replace('for(int t=1;t<=96;t++){','for(int t=1;t<=72;t++){')
        replace('price[t>24][i]','price[1][i]')
        replace('price[t>24][j]','price[1][j]')
        source=source.replace('back[24]','back[0]').replace('back[96]','back[72]')
        replace('witness(reps[id],24,false);','witness(reps[id],0,false);')
        replace('witness(reps[id],96,false);','witness(reps[id],72,false);')
    return source


def run(path):
    root=Path('crossing')
    original=json.loads((root/'all_paths.json').read_text())
    src=root/'routes.cpp'
    require(sha(src)==original['sources'][str(src)],'version')
    result={}
    r=Run(path)
    for name,no_tail in [('free',False),('stop',True)]:
        alt=path/(name+'.cpp')
        alt.write_text(variant(src.read_text(),no_tail))
        exe=path/name
        r.call(name+'Build','c++','-std=c++17','-O3',alt,'-o',exe)
        data=json.loads(r.call(name+'Run',exe,4,1,timeout=120))
        rows=data['choices']
        for i,row in enumerate(rows):
            row['position']=i
            row['distance']=row['distance_mask'].bit_length()-1
            prefix,at=trace(4,row['prefix'],[1]*16,literal(4,65535))
            for j,key in enumerate(['short','long']):
                after,_=trace(4,row[key],[1]*(72*j)+[0]*(0 if no_tail else 24),at)
                require(sum(v+w for _,_,v,w in prefix+after)==row['cost'][j],'ablation path')
        intervals=hull(rows)
        for p in intervals:p['endings']=rows[p['position']]['endings']
        result[name]=dict(rows=rows,active=intervals,source=sha(alt))
        print(name,'all costs and signatures agree',[(u['cost'],u['endings']) for u in rows]==
              [(u['cost'],u['endings']) for u in original['graph']['choices']])
        print([(u['after'],u['endings']) for u in intervals])
    file=root/'terminal.json'
    if '--write' in sys.argv:
        require(not file.exists(),'present')
        save(file,result)
    else:require(result==json.loads(file.read_text()),'changed')


if __name__=='__main__':run(Path(sys.argv[1]))
