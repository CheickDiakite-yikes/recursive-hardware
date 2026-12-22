"""Exploratory area test for the standalone compiler output. No RISC-V wrapper."""
from pathlib import Path
import json
import re
import sys
from tools.record import require, sha
from shared.stage import stage
from .build import LOCK
from .compiler import network
from .data_model import model, test
from .oracle import predict
from .support import certificate
from .split import FULL

BENCH = """module bench;
reg clk = 0;
reg [63:0] pixels;
wire [3:0] digit;
classifier dut(clk, pixels, digit);
reg [67:0] data [0:N-1];
integer j;
string file;
initial begin
    if (!$value$plusargs("file=%s", file)) $fatal(1,"file");
    $readmemh(file,data);
    for (j = 0; j <= N; j = j+1) begin
        pixels = data[j%N][63:0];
        #1 clk = 1;
        #1;
        if (j && digit !== data[j-1][67:64]) $fatal(1,"bad result at %d",j-1);
        clk = 0;
    end
    $display("PASS %d",N);
    $finish;
end
endmodule
"""


def validate(r, source, samples):
    bench = r.d/'bench.v'
    bench.write_text(BENCH.replace('module bench;',f'module bench; localparam N={len(samples)};'))
    vectors = r.d/'rows.hex'
    vectors.write_text(''.join(f'{digit:x}{word:016x}\n' for word,digit in samples))
    r.call('compile','iverilog','-g2012','-s','bench','-o',r.d/'bench.vvp',source,bench)
    output=r.call('vectors','vvp',r.d/'bench.vvp',f'+file={vectors}')
    require(re.search(r'PASS\s+'+str(len(samples))+r'\b',output),'readback')


def pins():
    sites = re.findall(r'SITE "([^"]+)"', Path('rewire/shared.lpf').read_text())
    ports = ['clk']+[f'pixels[{i}]' for i in range(64)]+[f'digit[{i}]' for i in range(4)]
    require(len(sites)>=len(ports),'pins')
    return ''.join(f'LOCATE COMP "{name}" SITE "{site}";\nIOBUF PORT "{name}" IO_TYPE=LVCMOS33;\n'
                   for name,site in zip(ports,sites))


def build(r,keep,seeds):
    return build_model(r,keep,seeds,model(),test())


def build_model(r,keep,seeds,centers,examples):
    source = r.d/'classifier.v'
    source.write_text(network(centers,keep))
    rows = [(x,predict(x,centers,FULL)) for x,_ in examples]
    for rec in certificate(centers)['witnesses']:
        rows.extend([(rec['x'],rec['class_x']),(rec['y'],rec['class_y'])])
    validate(r,source,rows)
    lpf = r.d/'pins.lpf'
    lpf.write_text(pins())
    net = r.d/'net.json'
    r.call('synth','yosys','-p',f'read_verilog {source}; synth_ecp5 -nowidelut -top classifier -json {net}',timeout=120)
    result = []
    for seed in seeds:
        report = r.d/f'route{seed}.json'
        config = r.d/f'route{seed}.config'
        r.call(f'pnr{seed}','nextpnr-ecp5','--25k','--package','CABGA381','--speed','6','--freq','25',
               '--seed',seed,'--threads','1','--json',net,'--report',report,'--textcfg',config,
               '--timing-allow-fail','--lpf',lpf,timeout=150)
        rep = json.loads(report.read_text())
        clk, = rep['fmax'].values()
        counts = {k:val['used'] for k,val in rep['utilization'].items()}
        result.append(dict(seed=seed,mhz=clk['achieved'],**counts))
    return dict(keep=keep,routes=result,checks=len(rows),net=sha(net),rtl=sha(source))


def run(root):
    files=['pulse/standalone.py','pulse/compiler.py','pulse/support.py',
           'pulse/data_model.py','pulse/oracle.py','rewire/shared.lpf','pulse/lock.json']
    for label,mask in [('direct',FULL),('reduced',certificate(model())['mask'])]:
        seeds=LOCK['route_seeds']
        rec=stage(root,label,lambda r:build(r,mask,seeds),dict(
            mask=mask,seeds=seeds,files={f:sha(f) for f in files}))
        print(label,rec['checks'],[(row['TRELLIS_COMB'],row['TRELLIS_FF'],round(row['mhz'],2))
                                   for row in rec['routes']],flush=True)


if __name__=='__main__':
    run(Path(sys.argv[1]))
