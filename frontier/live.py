"""Rebuild the fork that selects a nested instruction, then verify both implementations."""
import sys
from pathlib import Path
from .audit import Archive, audit
from .study import Run,require,build,fork
from .prove import run as direct


def main(root):
    d=audit()
    e=Archive()
    x=e.data('hw02/results.json')
    s=x['steps'][3]
    r=Run(root)
    exe=build(r,s['units'])
    f=fork(Run(r.d/'search'),exe,s['units'],[x['base']['code'],s['code']],s['code'],s['weights'])
    require(f['arms']==s['search']['arms'] and f['candidates']==s['search']['candidates'],'search changed')
    for name in ('arm0.out','arm1.out','ops0.bin','ops1.bin'):
        require((r.d/'search'/name).read_bytes()==e.z.read('hw02/g3/try0/search/'+name),'changed trace')
    print('Fresh checkpoint',f['checkpoint'])
    print('Both paths agree on all',len(f['candidates']),'candidates and on the winner',f['arms']['1']['emitted'])
    print('The fourth instruction includes the first:',x['steps'][4]['units'][3]['expr'])
    for name in ('hw02/results.json','hw02/g4/try0/extension.v','hw02/flat/try0/extension.v',
                 'witness01/first/extension.v','witness01/center/extension.v',
                 'witness01/first/witness-run.json','witness01/center/witness-run.json'):
        p=root/'artifacts'/name
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(e.z.read(name))
    direct(root/'proof',root/'artifacts/hw02',root/'artifacts/witness01')
    print('Direct all-operand proof passed. The deliberate bit-field fault failed as expected.')
    print('Recorded design costs including one profile')
    for c in d['hardware']['costs']:
        print(f"{c['k']} actions   disabled {c['inactive']:,}   enabled {c['staged']:,}   static {c['static']:,}")
    print('Both final implementations ran the fixed workload in',d['hardware']['rows'][-1]['fixed'],'cycles.')
    e.z.close()


if __name__=='__main__':
    main(Path(sys.argv[1]))
