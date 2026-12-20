// Delay every legal PCPI response by exactly 'extra' clocks. Simulation only.
module adapter(input clk,resetn,valid,input [6:0] extra,input [31:0] op,a,b,
 output done,wr,hold,output [31:0] z);
wire ack,write,unused;
wire [31:0] result;
reg [6:0] count;
extension unit0(resetn,valid,op,a,b,ack,write,unused,result);
always @(posedge clk) begin
 if(!resetn || !valid || done)count<=0;
 else if(ack)count<=count+1;
end
assign hold=ack && count<extra;
assign done=ack && !hold;
assign wr=write && done;
assign z=done ? result : 0;
endmodule
