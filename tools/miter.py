import json,sys
from record import Path, Run, sha, require, save
r=Run(sys.argv[1])
d=r.d
pub,regen=[Path('fixtures/qimeng-bit88/'+n+'.v') for n in ('published','regenerated')]
require(sha(pub)=='c4e9b29d0bc0132e153aff2521519ec7a59a53e48940ecf6cbd81e5734e25e59' and
        sha(regen)=='ceadf6b2674a3de39174c105ebabc9d51a47efae5cc85528ab0688f37c4a4646','fixture hash')
units=''
for mod,p in [('ref88',pub),('second',regen),('fault',regen)]:
    src=p.read_text().replace('module_output_bit_88',mod)
    if mod=='fault': src=src.replace('i[1784]','i[1785]')
    units+=src+'\n'
v=d/'miter.v'
v.write_text(units+'''
module m(input [1893:0] i, output okxor, badxor);
wire a,b,c;
ref88 x(i,a); second y(i,b); fault z(i,c);
assign okxor=a^b;
assign badxor=a^c;
endmodule
''')
for bit,flags,match in [('okxor','-verify','SUCCESS!'),('badxor',f'-falsify -show i -dump_json {d}/witness.json','FAIL!')]:
    log=r.call(bit,'yosys','-p',f'read_verilog {v}; prep -top m -flatten; sat {flags} -prove {bit} 0')
    require(match in log,'unresolved miter')
bits=next(s['data'][0] for s in json.loads((d/'witness.json').read_text())['signal'] if s['name']=='i')
require(len(bits)==1894 and set(bits)<=set('01'),'undefined witness')
tb=d/'tb.v'
tb.write_text(f"""module tb;
reg [1893:0] i; wire x,y; m dut(i,x,y);
initial begin i=1894'b{bits}; #1;
$display("published XOR regenerated = %b, published XOR mutant = %b",x,y);
if (x!==0 || y!==1) $fatal(1); $finish; end endmodule
""")
r.call('compile','iverilog','-g2012','-s','tb','-o',d/'sim',v,tb)
result=r.call('replay','vvp',d/'sim')
require('= 0, published XOR mutant = 1' in result,'simulator mismatch')
save(d/'result.json',dict(ones=[i for i,c in enumerate(bits[::-1]) if c=='1'],replay=result))
print((d/'result.json').read_text())
