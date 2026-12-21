// The permanent unit has no knowledge of any test transition. The low 24
// bits represent eight three-bit destinations. RAM is undefined until filled.
module extension(input clk,resetn,valid,input [31:0] op,a,b,
 output done,wr,hold,output [31:0] z);
wire [1:0] kind=op[26:25];
assign done=resetn && valid && op[6:0]==7'h2b && op[14:12]==0 && op[31:27]==0;
assign wr=done;
assign hold=0;
reg [23:0] slots [0:15];
always @(posedge clk) if (done && kind==3) slots[b[3:0]]<=a[23:0];
wire [23:0] map=kind==2?slots[b[3:0]]:b[23:0];
wire [23:0] packed_result;
genvar i;
generate for (i=0;i<8;i=i+1) begin: lanes
    wire [2:0] index=a[3*i+:3];
    wire [23:0] source=i==0?map:b[23:0];
    assign packed_result[3*i+:3]=source[index*3+:3];
end endgenerate
assign z=!done||kind==3 ? 0 : kind==0 ? {8'b0,packed_result} : {29'b0,packed_result[2:0]};
endmodule
