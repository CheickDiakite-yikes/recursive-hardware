module system(input clk, resetn, load, input [12:0] index, input [31:0] data,
  input [2:0] mode, output trap, output [3:0] event_id, output [31:0] payload
`ifdef RISCV_FORMAL
 ,output rv,output [31:0] insn, a,b,rd,pc,cycles, output [4:0] dest,
 output accepted, pending, bus, fetch, store, output [31:0] pa,pb,pz,pi
`endif
);
wire valid,instr;
wire [31:0] addr,wdata,rs1,rs2,result,op;
wire [3:0] strb;
wire request,done,wr,hold;
reg ready;
reg [31:0] ram[0:8191];
reg [31:0] q;
wire io=addr[16];
wire [12:0] pos=load ? index : addr[14:2];
wire [31:0] value=load ? data : wdata;
wire [3:0] we=load ? 4'b1111 : (resetn && valid && !ready && !io ? strb : 0);
always @(posedge clk) begin
  ready<=resetn && valid && !ready;
  q<=ram[pos];
  if(we[0]) ram[pos][7:0]<=value[7:0];
  if(we[1]) ram[pos][15:8]<=value[15:8];
  if(we[2]) ram[pos][23:16]<=value[23:16];
  if(we[3]) ram[pos][31:24]<=value[31:24];
end
assign event_id=ready && valid && io && |strb ? addr[5:2] : 0;
assign payload=wdata;
extension unit0(resetn,request,op,rs1,rs2,done,wr,hold,result);
picorv32 #(.ENABLE_PCPI(1),.BARREL_SHIFTER(1),.ENABLE_COUNTERS64(0),
 .REGS_INIT_ZERO(1)) core(
 .clk(clk),.resetn(resetn),.trap(trap),.irq(0),
 .mem_valid(valid),.mem_instr(instr),.mem_ready(ready),.mem_addr(addr),
 .mem_wdata(wdata),.mem_wstrb(strb),.mem_rdata(io?{29'b0,mode}:q),
 .pcpi_valid(request),.pcpi_insn(op),.pcpi_rs1(rs1),.pcpi_rs2(rs2),
 .pcpi_wr(wr),.pcpi_rd(result),.pcpi_wait(hold),.pcpi_ready(done)
`ifdef RISCV_FORMAL
 ,.rvfi_valid(rv),.rvfi_insn(insn),.rvfi_rs1_rdata(a),.rvfi_rs2_rdata(b),
 .rvfi_rd_addr(dest),.rvfi_rd_wdata(rd),.rvfi_pc_rdata(pc)
`endif
);
`ifdef RISCV_FORMAL
assign cycles=core.count_cycle[31:0];
assign bus=valid && ready;
assign store=|strb;
assign fetch=instr;
assign accepted=request && done && wr;
assign pending=request && !done;
assign pa=rs1; assign pb=rs2; assign pz=result; assign pi=op;
`endif
endmodule
