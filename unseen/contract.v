// Reference uses explicit lanes and a shadow for an arbitrary slot.
module contract(input clk,resetn,valid,input [31:0] op,a,b,output bad);
wire done,wr,hold;
wire [31:0] z;
wire [23:0] seen;
extension dut(clk,resetn,valid,op,a,b,done,wr,hold,z,seen);
wire legal=resetn && valid && (op & 32'h0000707f)==43 && op[31:25]<=5;
wire [6:0] k=op[31:25];
function [2:0] step;
 input [2:0] x;
 input [23:0] t;
 begin
 case(x)
 0:step=t[2:0]; 1:step=t[5:3]; 2:step=t[8:6]; 3:step=t[11:9];
 4:step=t[14:12]; 5:step=t[17:15]; 6:step=t[20:18]; 7:step=t[23:21];
 endcase
 end
endfunction
reg [3:0] spot;
reg [23:0] shadow;
reg have=0;
always @(posedge clk) if(legal&&k==3 && (!have || spot==b[3:0]))begin
    spot<=b[3:0];
    shadow<=a[23:0];
    have<=1;
end
wire [23:0] out;
genvar n;
generate for(n=0;n<8;n=n+1)begin: ref_lane
 assign out[n*3+:3]=step(k==5?seen[n*3+:3]:a[n*3+:3],k==4?seen:(k==5?a[23:0]:b[23:0]));
end endgenerate
wire [31:0] value=!legal||k==3 ? 0 : (k==0||k==4||k==5) ? out :
              k==1 ? step(a[2:0],b[23:0]) : step(a[2:0],seen);
wire stale=have && spot==b[3:0] && seen!=shadow;
assign bad=(legal!=done)||(legal!=wr)||hold||(z!=value)||stale;
endmodule
