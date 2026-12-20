// Simulation and routing use the identical sequential extension. Stable PCPI operands
// allow us to reuse a group of lookup functions rather than store an input copy.
module extension(input clk,resetn,valid,input [31:0] op,C,B,
 output done,wr,hold,output [31:0] z);
localparam integer W=@WIDTH@, PERIOD=32/W;
wire [7:0] id={op[12],op[31:25]};
reg [$clog2(PERIOD)-1:0] count;
reg [31-W:0] partial;
wire request=resetn && valid && op[6:0]==7'h2b && op[14:13]==0;
wire [31:0] left={C[27:0],C[31:28]},right={C[3:0],C[31:4]};
wire [31:0] l=left>>(count*W),c=C>>(count*W),r=right>>(count*W);
wire [W-1:0] piece;
genvar j;
generate for(j=0;j<W;j=j+1)begin
 assign piece[j]=id[{l[j],c[j],r[j]}];
end endgenerate
wire [31:0] combined={piece,partial};
assign done=request && count==PERIOD-1;
assign wr=done;
assign hold=request && !done;
assign z=done?(B^combined):0;
always @(posedge clk) begin
 if(!request || done)count<=0;
 else count<=count+1;
 if(hold)partial<=combined[31:W];
end
endmodule
