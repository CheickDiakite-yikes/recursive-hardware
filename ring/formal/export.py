"""Preserve proofs and failing traces with machine-local workspace prefixes removed."""
import sys,zipfile
from pathlib import Path
from ring.results.export import put
from ring.packed.study import load,require,sha

def bundle(root,dest):
    root=Path(root);dest=Path(dest)
    info=load(root/'formal.json')
    with zipfile.ZipFile(dest/'controls.zip','x') as z:
        put(z,'formal.json',(root/'formal.json').read_bytes())
        for case in ('normal','dead','stalled','wrong_write'):
            folder=root/case
            x=info[case]
            require(x['verdict']==('PASS' if case=='normal' else 'FAIL'),'verdict')
            require(sha(folder/'check.out')==x['log'] and sha(folder/'extension.v')==x['rtl'],'control logs')
            for k in ('extension.v','check.out','events.jsonl','job.sby'):
                put(z,case+'/'+k,(folder/k).read_bytes().replace(str(Path.cwd()).encode()+b'/',b'./'))
            for v in folder.glob('bmc/engine_0/*.vcd'):
                require(sha(v) in x['witness'],'control witness')
                put(z,case+'/'+v.name,v.read_bytes())
        for k in ('extension.v','fault.out','events.jsonl','fault.json','witness.json'):
            put(z,'wrap/'+k,(root/'wrap'/k).read_bytes().replace(str(Path.cwd()).encode()+b'/',b'./'))
    (dest/'witness.json').write_bytes((root/'wrap/witness.json').read_bytes())

def check(dest):
    with zipfile.ZipFile(Path(dest)/'controls.zip') as z:
        import json
        info=json.loads(z.read('formal.json'))
        for k in ('normal','dead','stalled','wrong_write'):
            v='PASS' if k=='normal' else 'FAIL'
            require(f'DONE ({v}, rc=0)' in z.read(k+'/check.out').decode(),'verdict mismatch')
            if k!='normal':
                import hashlib
                require(hashlib.sha256(z.read(k+'/trace.vcd')).hexdigest() in info[k]['witness'],'witness')
        require(info['mutation']==load(Path(dest)/'witness.json') and b'FAIL!' in z.read('wrap/fault.out'),'fault')
        print('Symbolic integration, three failing VCDs and the wrap mutation verified.')
if __name__=='__main__':
    if len(sys.argv)==3:bundle(*sys.argv[1:])
    check(sys.argv[-1])
