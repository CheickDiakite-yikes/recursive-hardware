"""Compare optimized software mappings, with a timing-identical programmable PCPI."""
import sys,json
from pathlib import Path
from ring.packed.backend import *
from ring.lineage import make_inputs
def read(p):return json.loads(p.read_text())

def tune(folder,root):
    base=Path(folder)
    cfg=read(base/'inputs.json')['config']
    out=Run(root)
    core=hardware(Run(out.d/'core'),ALL,cfg['seeds'])
    print('bank',core['fits'],[v['TRELLIS_COMB'] for v in core['routes']],flush=True)
    allstat=[]
    for i,seed in enumerate(cfg['lineages']):
        parent=read(base/f'line{seed}/done.json')['result'][0]['rule']
        t=make_inputs(seed,cfg)['g1']
        for policy in ['swar','byte','swar-screen','byte-screen','swar-full']:
            r=Run(out.d/f's{seed}_{policy}')
            fw=compile_fw(Run(r.d/'fw'),[parent],policy,assembly=i==0)
            snap=checkpoint(r,core,fw,t,4,[parent])
            oracle=score(t,[parent],4,policy)
            bymode=[arm(r,core,snap,label,m,50000000,oracle) for label,m in [('off',0),('on',1),('all',3)]]
            require(len(set(a['semantic'] for a in bymode))==1 and all(a['complete'] for a in bymode),'mode mismatch')
            data=dict(seed=seed,parent=parent,policy=policy,groups=oracle['groups'],winner=oracle['id'],
                    off=bymode[0]['cycles'],on=bymode[1]['cycles'],bank=bymode[2]['cycles'])
            allstat.append(data)
            save(out.d/'tuning.json',allstat)
            print(data,flush=True)
if __name__=='__main__':tune(*sys.argv[1:])
