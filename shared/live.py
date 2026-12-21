"""Build a real simulated fork from archived guest images. No route or network needed."""
import json,sys,zipfile,struct
from tools.record import Run,require,sha
from bootstrap.experiment import build
from .export import ARCHIVE
from .loop import verify_choice


def witness(r,z,p):
    signals=json.loads(z.read(p+'witness.json'))['signal']
    bits={s['name']:int(s['data'][0],2) for s in signals if 'data'in s}
    require(set(bits)=={'a','b','op'} and all(s['wave'][0]=='1' for s in signals if 'data' not in s),'witness')
    tb=r.d/'tb.v'
    tb.write_text("""module tb;
wire bad;
contract check(1'b1,1'b1,32'h%08x,32'h%08x,32'h%08x,bad);
initial begin #1; $display("bad=%%b",bad); $finish; end
endmodule
"""%(bits['op'],bits['a'],bits['b']))
    for name,b in [('extension',0),('fault',1)]:
        r.call(name+'-cc','iverilog','-g2012','-s','tb','-o',r.d/name,tb,r.d/'spec.v',r.d/(name+'.v'))
        out=r.call(name+'-run','vvp',r.d/name)
        require(out.splitlines()[0]==f'bad={b}','witness did not discriminate')
    print('SAT witness',bits,'Icarus replay     correct 0  |  low bit flipped 1')


def live(path):
    require(sha(ARCHIVE)==ARCHIVE.with_suffix('.sha256').read_text().split()[0],'archive')
    with zipfile.ZipFile(ARCHIVE) as z:
        r=Run(path)
        p='closed/parent/try0/'
        parent=json.loads(z.read('closed/parent/complete.json'))
        info=parent['next']
        units=parent['units']
        print('Installed operation',units[0]['expr'],flush=True)
        exe=build(r,units)
        for file in ['extension.v','fault.v','spec.v']:
            require((r.d/file).read_bytes()==z.read(p+file),'RTL drift')
        witness(r,z,p)
        im=r.d/'image.bin'
        im.write_bytes(z.read(p+'search/image.bin'))
        state=r.d/'state'
        r.call('boot',exe,state,-1,0,im)
        h=sha(state)
        print('One new checkpoint',h)
        choices=[]
        for i in [1,0]:
            ops=r.d/f'ops{i}.bin'
            raw=r.call(f'arm{i}',exe,state,i,5000000,ops)
            require(h==sha(state),'changed checkpoint')
            require(raw.encode()==z.read(p+f'search/arm{i}.out') and
                    ops.read_bytes()==z.read(p+f'search/ops{i}.bin'),'full trace mismatch')
            es=[list(map(int,l.split()[1:])) for l in raw.splitlines() if l.startswith('E ')]
            arm=dict(events=[x[:2] for x in es])
            choices.append(verify_choice(arm,{tuple(w):n for w,n in info['words']}))
            print(['Software','Enabled '][i],len(es)-8,'plans,',es[-1][2],'cycles,',
                  es[-8][-1],'custom retirements by last score,',es[-1][-1],'total')
        require(choices[0]==choices[1],'different decisions')
        print('Agreed portfolio',choices[0])
        child=json.loads(z.read('closed/child/complete.json'))
        print('Archived successor',child['units'][-1]['expr'])
        ok=True
        for label,v in child['tests'].items():
            a,b=[t['cycles'] for t in v['arms']]
            print(label,a,'to',b,'cycles, %.3f%% improvement'%(100*(a-b)/a))
            ok &= 100*b<=99*a
        print('One percent gate', 'PASS' if ok else 'FAIL')
        print('Fixed plan already contains this successor',json.loads(z.read('closed/loop.json'))['same_plan'])


if __name__=='__main__':live(sys.argv[1])
