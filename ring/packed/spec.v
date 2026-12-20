// Independent, lane-wise definition. Position 4*i+lane holds cell i of lane.
module contract(input resetn,valid,input [31:0] opcode,cur,old,output mismatch);
parameter [255:0] legal=0;
wire ack,write,hold;
wire [31:0] result;
extension dut(resetn,valid,opcode,cur,old,ack,write,hold,result);
wire [7:0] rule={opcode[12],opcode[31:25]};
wire accept=resetn && valid && (opcode & 32'h607f)==32'h2b && legal[rule];
wire [31:0] expected;
genvar lane,i;
generate for(lane=0;lane<4;lane=lane+1) begin: lanes
 for(i=0;i<8;i=i+1) begin: cells
  localparam pos=4*i+lane;
  wire [2:0] idx={cur[4*((i+7)%8)+lane],cur[pos],cur[4*((i+1)%8)+lane]};
  assign expected[pos]=old[pos]^rule[idx];
 end
end endgenerate
assign mismatch=(ack!=accept)||(write!=accept)||hold||
                (result!=(accept?expected:0));
endmodule
