// A short instruction ROM, symbolic load data and the same ready latency.
// Retire two loads, AND-count, POP and an ordinary XOR that consumes both.
module trace(input clk);
reg [6:0] step=0;
always @(posedge clk) step<=step+1;
wire rst=step!=0;
(* anyconst *) reg [31:0] x,y;
wire valid, trap, req,done,wr,hold,rv;
wire [31:0] addr,op,a,b,z,ins,d,pc;
wire [4:0] dest;
reg ready=0;
reg [31:0] q=0;
always @(posedge clk) begin
 ready<=rst && valid && !ready;
 case (addr)
  0:q<=32'h10002083; // lw x1,256(x0)
  4:q<=32'h10402103; // lw x2,260(x0)
  8:q<=32'h0020c1ab; // and-count x3,x1,x2
  12:q<=32'h0000922b; // pop x4,x1
  16:q<=32'h0041c2b3; // xor x5,x3,x4
  256:q<=x;
  260:q<=y;
  default:q<=32'h0000006f;
 endcase
end
extension ext(rst,req,op,a,b,done,wr,hold,z);
picorv32 #(.ENABLE_PCPI(1),.BARREL_SHIFTER(1),.ENABLE_COUNTERS64(0),.REGS_INIT_ZERO(1)) cpu(
.clk(clk),.resetn(rst),.trap(trap),.irq(0),.mem_valid(valid),.mem_addr(addr),
.mem_ready(ready),.mem_rdata(q),.pcpi_valid(req),.pcpi_insn(op),
.pcpi_rs1(a),.pcpi_rs2(b),.pcpi_wr(wr),.pcpi_rd(z),.pcpi_wait(hold),.pcpi_ready(done),
.rvfi_valid(rv),.rvfi_pc_rdata(pc),.rvfi_insn(ins),.rvfi_rd_addr(dest),.rvfi_rd_wdata(d));
reg [2:0] accepts=0,retires=0;
reg [31:0] u,v;
reg used=0;
always @(posedge clk) if(rst)begin
 assert(!trap);
 assert(!hold);
 if(req)begin
   assert(done && wr && accepts<2);
   assert(a==x);
   if(accepts==0)begin assert(b==y && op==32'h0020c1ab); u<=z;end
   else begin assert(op==32'h0000922b);v<=z;end
   accepts<=accepts+1;
 end
 if(rv && ins[6:0]==7'h2b)begin
   assert(retires<accepts);
   if(retires==0)begin assert(pc==8 && dest==3 && d==u);end
   else begin assert(pc==12 && dest==4 && d==v);end
   retires<=retires+1;
 end
 if(rv && pc==16)begin
   assert(dest==5 && d==(u^v) && retires==2);
   used<=1;
 end
 if(step>=40)assert(used && accepts==2 && retires==2);
end
endmodule
