// The permanent unit has no knowledge of any test transition. The low 24
// bits represent eight three-bit destinations. RAM is undefined until filled.
module extension(input clk,resetn,valid,input [31:0] op,a,b,
 output done,wr,hold,output [31:0] z);
wire [6:0] kind=op[31:25];
assign done=resetn && valid && op[6:0]==7'h2b && op[14:12]==0 && kind<6;
assign wr=done;
assign hold=0;
reg [23:0] slots [0:15];
always @(posedge clk) if (done && kind==3) slots[b[3:0]]<=a[23:0];
wire [23:0] stored=slots[b[3:0]];
wire [23:0] domain=kind==5?stored:a[23:0];
wire [23:0] codomain=(kind==4||kind==2)?stored:(kind==5?a[23:0]:b[23:0]);
wire [23:0] packed_result;
genvar i;
generate for (i=0;i<8;i=i+1) begin: lanes
    wire [2:0] index=domain[3*i+:3];
    wire [11:0] half=index[2]?codomain[23:12]:codomain[11:0];
    wire [5:0] pair=index[1]?half[11:6]:half[5:0];
    assign packed_result[3*i+:3]=index[0]?pair[5:3]:pair[2:0];
end endgenerate
assign z=!done||kind==3 ? 0 : (kind==0||kind>=4) ? {8'b0,packed_result} : {29'b0,packed_result[2:0]};
endmodule
