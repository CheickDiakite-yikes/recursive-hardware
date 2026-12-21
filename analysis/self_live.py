"""Fresh proof, Verilated fork and fault replay for the learned circuits."""
import json
from pathlib import Path
import sys

from .self_audit import Evidence
from bootstrap.experiment import Run, require, build, fork
from bootstrap.units import evaluate


def witness(r, units):
    signal = json.loads((r.d/'witness.json').read_text())['signal']
    values = {s['name']:int(s['data'][0],2) if 'data' in s else int(s['wave'][0])
              for s in signal}
    op,x,y = [values[k] for k in ('op','a','b')]
    require(values['valid']==values['resetn']==1, 'invalid counterexample')
    z = evaluate(units[op>>25]['expr'], x,y,units)
    tb = r.d/'fault_tb.v'
    tb.write_text(f"""module test;
wire done,wr,hold;
wire [31:0] z;
extension dut(1'b1,1'b1,32'd{op},32'd{x},32'd{y},done,wr,hold,z);
initial begin
 #1;
 if (z !== 32'd{z^1} || done !== 1 || wr !== 1 || hold !== 0) $fatal;
 $display("fault reproduced, expected {z} got %0d",z);
end
endmodule
""")
    r.call('iverilog','iverilog','-g2012','-o',r.d/'fault-sim',r.d/'fault.v',tb)
    print(r.call('vvp','vvp',r.d/'fault-sim').strip())


def live(root, gen):
    require(gen in (1,2,3),'generation')
    e = Evidence()
    stages = e.data('self-01/done.json')['stages']
    a = stages[gen]
    r = Run(root)
    exe = build(r, a['units'])
    witness(r, a['units'])
    record = fork(Run(r.d/'search'), exe, a['units'], [stages[0]['code'],a['code']],
                  a['code'],a['counts'])
    require(record['arms']==a['search']['arms'] and record['candidates']==a['search']['candidates'],
            'live run differs')
    for mode in ('0','1'):
        path = f'self-01/g{gen}/try0/search/'
        for filename in (f'arm{mode}.out', f'ops{mode}.bin'):
            require((r.d/'search'/filename).read_bytes()==e.z.read(path+filename), 'raw trace drift')
    print('Shared machine state',record['checkpoint'])
    print('Enabled instructions', [u['expr'] for u in a['units']])
    print('Identical decisions',len(record['candidates']),'next expression',a['choice']['expr'])
    print('New RTL traces and operations match the archive exactly.')
    e.z.close()


if __name__ == '__main__':
    live(sys.argv[1], int(sys.argv[2]) if len(sys.argv)>2 else 1)
