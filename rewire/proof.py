"""Independent specification expands the set of *sources*, not destination equations."""
from pathlib import Path
from tools.record import require


def spec(rows):
    lines=['module contract(input clk,resetn,valid,input [31:0] op,a,b,output bad);',
           'wire done,wr,hold; wire [31:0] z;',
           'extension dut(clk,resetn,valid,op,a,b,done,wr,hold,z);',
           "wire match=resetn && valid && (op & 32'hfe00707f)==43;",
           "wire base=resetn && valid && (op & 32'hfe00707f)==32'h0400002b;",
           'wire [31:0] gated;']
    for src,dst in [('a','mid'),('gated','endp')]:
        terms=[f"({src}[{j}] ? 32'h{v:08x} : 0)" for j,v in enumerate(rows)]
        lines.append(f'wire [31:0] {dst}='+' | '.join(terms)+';')
    return '\n'.join(lines+['assign gated=mid & b;','wire [31:0] want=match ? endp : base ? mid : 0;',
            'assign bad=(z!=want)||(done!=(match||base))||(wr!=done)||hold;','endmodule',''])


def prove(r,rows):
    if rows is None:return programmable(r)
    contract=r.d/'spec.v'
    contract.write_text(spec(rows))
    rtl=r.d/'extension.v'
    for bad in (False,True):
        name='mutant' if bad else 'proof'
        source=rtl
        if bad:
            source=r.d/'fault.v'
            source.write_text(rtl.read_text().replace('second:first','second:(first ^ 1)'))
        flag='-falsify' if bad else '-verify'
        log=r.call(name,'yosys','-p',f'read_verilog {source} {contract}; prep -top contract -flatten; opt; sat {flag} -prove bad 0 -show-inputs -dump_json {r.d}/witness.json',timeout=40)
        require(('FAIL!' if bad else 'SUCCESS!') in log and (r.d/'witness.json').exists()==bad,'miter')


def programmable(r):
    # Embed a monitor for one universally selected row. Check protocol, read mux
    # and stage registers over unconstrained input streams, including out-of-range ops.
    checks=['''(* anyconst *) reg [6:0] address;
reg [31:0] expected;
reg known=0;
reg past=0;
wire legal=resetn && valid && (op & 32'h0000707f)==43 && (op>>25)<=2;
wire [31:0] t=pending ? stage:a;
wire [31:0] combined='''+' | '.join(f'tab{j}[(t>>{4*j})&15]' for j in range(8))+''';
always @(posedge clk) begin
 past<=1;
 if(legal && (op>>25)==1 && b[6:0]==address) begin expected<=a; known<=1; end
 if(past) begin
   assert(pending==$past(hold));
   if(pending) assert(stage==($past(combined) & $past(b)));
 end
 assert(done==(legal && ((op>>25)!=0 || pending)));
 assert(wr==done);
 assert(hold==(legal && (op>>25)==0 && !pending));
 assert(z==((done && (op>>25)!=1) ? combined : 0));
''']
    for i in range(8):
        checks.append(f' if(known && address[6:4]=={i}) assert(tab{i}[address[3:0]]==expected);')
    monitor=r.d/'monitor.v'
    monitor.write_text((r.d/'extension.v').read_text().replace('endmodule','\n'.join(checks+['end','endmodule'])))
    smt=r.d/'contract.smt2'
    r.call('monitor','yosys','-p',f'read_verilog -formal {monitor}; prep -top extension; async2sync; chformal -lower; write_smt2 -wires {smt}')
    for label,extra in [('base',[]),('induct',['-i'])]:
        text=r.call(label,'yosys-smtbmc','-s','boolector','-t','4','--noprogress',*extra,smt,timeout=60)
        require('Status: PASSED' in text,'table proof')
