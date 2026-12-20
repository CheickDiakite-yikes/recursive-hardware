// One reset, a stable transaction for its full service period and an idle cycle.
module proof(input clk);
localparam integer D=@PERIOD@;
reg [6:0] t=0;
always @(posedge clk)t<=t+1;
(* anyconst *)reg [31:0] insn,a,b;
wire req=t<=D && t>0;
wire ok=(insn&32'h607f)==32'h2b;
wire ack,wr,busy;
wire [31:0] result;
extension dut(clk,t!=0,req,insn,a,b,ack,wr,busy,result);
wire [7:0] f={insn[12],insn[31:25]};
wire [31:0] expected;
genvar i,j;
generate for(i=0;i<8;i=i+1)begin
 for(j=0;j<4;j=j+1)begin
  wire [2:0] sel={a[4*((i+7)%8)+j],a[4*i+j],a[4*((i+1)%8)+j]};
  assign expected[4*i+j]=b[4*i+j]^f[sel];
 end
end endgenerate
always @(posedge clk) begin
 assert(ack==(ok && t==D));
 assert(wr==ack);
 assert(busy==(ok && req && t<D));
 assert(result==(ack?expected:0));
end
endmodule
