import sys,json
from pathlib import Path
from ring.packed.backend import Run,ALL,generate_rtl,require,sha,save

def mutant(r,src):
    rtl=r.d/'extension.v'
    bad=src.replace('{C[27:0],C[31:28]}','{C[27:0],C[27:24]}')
    require(src!=bad,'no mutation')
    rtl.write_text(bad)
    bits='f'*64
    log=r.call('fault','yosys','-p',f"read_verilog {rtl} ring/packed/spec.v; chparam -set legal 256'h{bits} contract; prep -top contract -flatten; sat -falsify -prove mismatch 0 -show-inputs -dump_json {r.d}/fault.json")
    require('FAIL!' in log,'mutation escaped')
    evidence=json.loads((r.d/'fault.json').read_text())
    w={v['name']:int(v['data'][0],2) for v in evidence['signal'] if 'data' in v}
    require(w['opcode']&0x607f==0x2b,'unexpected opcode')
    op=w['opcode']
    rule=op>>25|((op>>5)&128)
    def reference(x,b,mutated):
        for i in range(32):
            left=i-4 if i>=4 else i+24 if mutated else i+28
            k=4*(x>>left&1)+2*(x>>i&1)+(x>>((i+4)%32)&1)
            b^=(rule>>k&1)<<i
        return b
    expected=reference(w['cur'],w['old'],False)
    wrong=reference(w['cur'],w['old'],True)
    require(expected!=wrong,'no concrete fault')
    value=dict(inputs=w,rule=rule,expected=expected,wrong=wrong)
    save(r.d/'witness.json',value)
    return value

def check(root):
    r=Run(root)
    src=generate_rtl(ALL)
    result={'mutation':mutant(Run(r.d/'wrap'),src)}
    print(result,flush=True)
    for kind in ['normal','dead','stalled','wrong_write']:
        case=Run(r.d/kind)
        bad=kind!='normal'
        text=src
        if kind in ('dead','stalled'):
            text=text.replace(next(l for l in text.splitlines() if l.startswith('assign done=')),'assign done=0;')
        if kind=='stalled':text=text.replace('assign hold=0;','assign hold=valid;')
        if kind=='wrong_write':text=text.replace('assign wr=done;','assign wr=0;')
        require((text!=src)==bad,'mutant')
        ext=case.d/'extension.v'
        ext.write_text(text)
        spec=Path('ring/formal/check.sby').read_text().replace('@RTL@',str(ext))
        if bad:spec=spec.replace('mode bmc','mode bmc\nexpect fail')
        job=case.d/'job.sby'
        job.write_text(spec)
        out=case.call('check','sby','-d',case.d/'bmc',job,timeout=100)
        verdict='FAIL' if bad else 'PASS'
        require(f'DONE ({verdict}, rc=0)' in out,'unresolved')
        vcd=list(case.d.glob('bmc/engine_0/*.vcd'))
        require(bool(vcd)==bad,'wrong witness state')
        result[kind]=dict(verdict=verdict,rtl=sha(ext),log=sha(case.d/'check.out'),
                           witness=[sha(v) for v in vcd])
        print(kind,verdict,flush=True)
    save(r.d/'formal.json',result)
if __name__=='__main__':check(sys.argv[1])
