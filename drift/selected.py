"""Simulate the selected zero-wait RTL directly, including the compact mismatch counter."""
from .sweep import Path,read,Run,save,require,sha,system
from .chisel import realize
from .build import monitor

def selected(base,mapping):
    base=Path(base)
    folder=base/mapping
    tag=folder.name
    require(folder.parent==base/'rewrite' and tag in [f'{i:03b}' for i in range(1,8)],'invalid fixed variant')
    spec=read(folder/'done.json')
    cert=read(folder/'proof.json')
    require(cert['design']==spec['source']==sha(folder/'extension.v') and spec['fits'],'fixed receipt')
    require((folder/'extension.v').read_text()==realize(tag) and (folder/'system.v').read_text()==system(),'fixed source')
    require(sha(folder/cert['path']/'bmc.out')==cert['log'],'verification log changed')
    stamp=folder/'exe.json'
    if stamp.exists():
        data=read(stamp)
        require(sha(data['exe'])==data['hash'] and data['source']==spec['source'],'fixed simulator')
        return data
    r=Run(folder/('build%d'%len(list(folder.glob('build*')))))
    obj=r.d/'obj'
    (r.d/'sim.cpp').write_text(monitor('d'))
    r.call('build','verilator','--cc','--exe','--build','--savable','-j','1','-DRISCV_FORMAL',
           '-Wno-fatal','--top-module','system','--Mdir',obj,folder/'system.v',folder/'extension.v',
           'vendor/picorv32.v',r.d/'sim.cpp',timeout=120)
    exe=obj/'Vsystem'
    result=dict(kind='u',proof='PASS',fits=True,routes=spec['routes'],source=spec['source'],exe=str(exe),hash=sha(exe))
    save(stamp,result)
    return result
