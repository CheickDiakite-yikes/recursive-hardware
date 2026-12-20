// Combinational contract, independently written using an iterative accumulation.
module contract #(parameter MASK=0)(input rst_n,v,input [31:0] ins,x,y,output bad);
wire done,write,wait_req;
wire [31:0] actual;
extension e(rst_n,v,ins,x,y,done,write,wait_req,actual);
reg [31:0] selected;
reg legal;
integer j;
reg [31:0] total;
always @* begin
  legal=0; selected=0;
  case (ins & 32'hfe00707f)
    32'h102b: begin legal=MASK[0]; selected=x; end
    32'h202b: begin legal=MASK[1]; selected=(x|y)&~(x&y); end
    32'h402b: begin legal=MASK[2]; selected=~(~x|~y); end
  endcase
  total=0;
  for(j=0;j<32;j=j+1) total=total+selected[j];
end
wire accept=legal && v && rst_n;
assign bad=(done!=accept)||(write!=accept)||wait_req||(actual!=(accept?total:0));
endmodule
