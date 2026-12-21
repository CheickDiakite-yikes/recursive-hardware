"""Direct all-operand cross-implementation checks for the measured programs."""
import json
from pathlib import Path
import sys
from tools.record import Run,require
from .witness import words


def render(study,witness):
    full=json.loads((study/'results.json').read_text())
    v=Path('frontier/direct.v').read_text()
    staged,flat=full['steps'][4]['code'],full['flat']['code']
    def normalize(code):
        return [w&0x1ffffff if w&127==43 else w for w in code]
    require(normalize(staged)==normalize(flat),'unmatched operand registers or code')
    require([(i,x>>7&31,x>>15&31,x>>20&31) for i,x in enumerate(staged) if x&127==43]==
            [(89,8,21,0),(98,23,21,5),(99,22,22,23)],'unexpected mapping')
    for kind,prefix,d,code in [('staged','S',study/'g4/try0',staged),
                               ('flat','F',study/'flat/try0',flat),
                               ('first','E',witness/'first',None),
                               ('center','C',witness/'center',None)]:
        if code is None:
            code=json.loads((d/'witness-run.json').read_text())['code']
            expected=[0x6282ab,0x27282ab] if kind=='first' else [0x26282ab,*words()[-2:]]
            require(code==expected,'unrecognized witness operands')
        v=(d/'extension.v').read_text().replace('module extension(',f'module {kind}(')+v
        for i,op in enumerate(w for w in code if w&127==43):
            v=v.replace(f'@{prefix}{i}@',f"32'h{op:08x}")
    require('@' not in v, 'incomplete wiring')
    return v


def run(path,study,witness):
    r=Run(path)
    src=render(study,witness)
    for name,flag,body in [('correct','-verify',src),
                          ('mutant','-falsify',src.replace('x[24:20]','x[23:19]'))]:
        p=r.d/(name+'.v')
        p.write_text(body)
        out=r.call(name,'yosys','-p',f'read_verilog {p}; prep -top direct -flatten; opt; '
                   f'sat {flag} -prove bad 0 -show-inputs -dump_json {r.d}/example.json')
        require(('SUCCESS!' if name=='correct' else 'FAIL!') in out,'no verdict')
        require((r.d/'example.json').exists()==(name=='mutant'),'bad witness')
    ex=json.loads((r.d/'example.json').read_text())
    x,y,z=[next(int(t['data'][0],2) for t in ex['signal'] if t['name']==k) for k in 'xyz']
    tb=r.d/'replay.v'
    tb.write_text(f"""module replay;
wire bad;
direct dut(32'd{x},32'd{y},32'd{z},bad);
initial begin
 #1;
 if(bad!==1'b1) $fatal;
 $display("mutant detected x=%h y=%h",32'd{x},32'd{y});
end
endmodule
""")
    r.call('compile','iverilog','-g2012','-o',r.d/'replay',r.d/'mutant.v',tb)
    print(r.call('simulate','vvp',r.d/'replay'))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
