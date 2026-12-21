"""Pilot alternate synthesis that removes unused CSRs on both sides."""
from pathlib import Path
import sys
from tools.record import sha
from .fabric import route,BASE,table
from shared.stage import stage


def wrapper():
    return Path('rtl/system.v').read_text().replace('unit0(resetn,','unit0(clk,resetn,').replace(
        '.ENABLE_COUNTERS64(0)', '.ENABLE_COUNTERS(0),.ENABLE_COUNTERS64(0)')


def probe(r,seq):
    source=table()
    if seq:
        source=source.replace('assign done=','wire req=').replace('assign wr=done; assign hold=0;',"""
reg active;
reg [31:0] saved;
wire [31:0] value;
wire [31:0] x=active?saved:a;
assign done=req && (write || active);
assign wr=done; assign hold=req && !done;
always @(posedge clk) begin
  active<=hold;
  if(hold) saved<=value & b;
end
assign z=done && !write ? value : 0;
""").replace('assign z=done && !write ? (','assign value=(').replace(') : 0;',');').replace('[a[','[x[')
    return route(r,source,[7],wrapper())


if __name__=='__main__':
    for seq in [False,True]:
        stage(Path(sys.argv[1]),'seq'+str(int(seq)),lambda r:probe(r,seq),
              {p:sha(p) for p in BASE+['rewire/probes.py']})
