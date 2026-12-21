// Two transactions, symbolic request and 64 operand bits, idle on each completion.
// Protocol assumes instructions and operands remain stable until acknowledged.
module contract(input clk);
reg [4:0] t=0;
always @(posedge clk) t<=t+1;
(* anyconst *) reg [31:0] op,x,y;
wire [6:0] id=op[31:25];
localparam [8:0] legal=9'd@MASK@;
wire ok=(op[6:0]==43) && op[14:12]==0 && id<=8 && legal[id];
wire [3:0] wait_for=id==8?0:(id & @DELAY@);
wire [3:0] phase=t%8;
wire request=phase>0 && phase<=wait_for+1;
wire ack,wr,hold;
wire [31:0] z;
extension dut(clk,t!=0,request,op,x,y,ack,wr,hold,z);
wire [31:0] different;
genvar j;
generate for(j=0;j<32;j=j+1) begin
 wire [4:0] offset=2*id+1;
 wire [4:0] plus=j+offset;
 wire [4:0] minus=j-offset;
 wire center=x[j];
 wire prediction=id==8 ? center :
   (center ? (x[minus]|x[plus]) : (x[minus]&x[plus]));
 assign different[j]=prediction!=y[j];
end endgenerate
// Count subtrees have equal widths and unsigned inputs.
wire [5:0] expected=@SUM@;
always @(posedge clk) begin
 assert(ack==(ok && phase==wait_for+1));
 assert(wr==ack);
 assert(hold==(ok && request && phase<=wait_for));
 assert(z==(ack ? expected : 0));
end
endmodule
