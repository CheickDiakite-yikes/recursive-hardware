"""Build one installed circuit, boot the deployed firmware and fork its checkpoint."""
import argparse,struct,tempfile
from .audit import Bundle,ROOT,frozen
from .build import generate,prove,monitor
from .units import Path,Run,system,require,sha
from .execute import ram_image,check,digest,oracle

def example(z,change,seed):
    for i in range(1,12):
        here=f's{seed}-{i:02}/'
        prev=f's{seed}-{i-1:02}/'
        a=z.get(prev+'outcome.json')['choice']
        b=z.get(here+'outcome.json')['choice']
        if (a!=b)==change:return here,'d'+str(a)
    raise ValueError('no example of that transition')

def demo(tmp,change,seed):
    z=Bundle(ROOT/'trials.zip')
    h=Bundle(ROOT/'hardware.zip')
    lock=frozen()
    prefix,k=example(z,change,seed)
    body=z.raw(prefix+'pairs.bin')
    require(digest(body)==lock['tasks'][prefix[:-1]][0],'task hash')
    obs=list(struct.iter_unpack('<II',body))
    ref=oracle(obs)
    mask=1<<int(k[1])
    hw=Run(Path(tmp)/'build')
    for name,source in [('extension.v',generate(k)),('system.v',system()),('sim.cpp',monitor(k))]:
        (hw.d/name).write_text(source)
    prove(hw,k)
    obj=hw.d/'obj'
    hw.call('verilate','verilator','--cc','--exe','--build','--savable','-j','1','-DRISCV_FORMAL',
           '-Wno-fatal','--top-module','system','--Mdir',obj,hw.d/'system.v',hw.d/'extension.v',
           'vendor/picorv32.v',hw.d/'sim.cpp',timeout=120)
    exe=obj/'Vsystem'
    r=Run(Path(tmp)/'replay')
    image=r.d/'image.bin'
    image.write_bytes(ram_image(h.raw('fw/u8/try0/guest.bin'),obs,mask))
    receipt=z.get(prefix+'outcome.json')['runs'][k]
    require(sha(image)==receipt['image'],'RAM mismatch')
    snap=r.d/'checkpoint'
    r.call('boot',exe,snap,-1,0,image)
    require(sha(snap)==receipt['checkpoint'],'checkpoint mismatch')
    print('Batch',prefix[:-1],'inherited radius',2*int(k[1])+1,'next radius',2*ref['choice']+1)
    print('Bounded proof passed. Shared checkpoint',sha(snap))
    for mode in (1,2):
        label=f'm{mode}'
        ops=r.d/(label+'.ops')
        trace=r.call(label,exe,snap,mode,5000000,ops)
        info=check(trace,ops.read_bytes(),obs,ref,k,mode,mask)
        require(info==receipt[str(mode)] and trace.encode()==z.raw(prefix+k+'/'+label+'.out'),'replay mismatch')
        print(['','Hamming fallback','Inherited filter'][mode],info['cycles'],'cycles',info['hits'],'resident operations')
    print('Eight proposals and both finalist scores matched.')
    z.close();h.close()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--repeat',action='store_true')
    p.add_argument('--seed',type=int,default=52001)
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:demo(tmp,not args.repeat,args.seed)
