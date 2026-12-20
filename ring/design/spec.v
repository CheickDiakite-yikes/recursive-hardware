// Independent cell-wise reference. No word rotation or logic factoring.
module contract(input resetn,valid,input [31:0] opcode,cur,old,output mismatch);
wire ack,write,hold;
wire [31:0] result;
extension dut(resetn,valid,opcode,cur,old,ack,write,hold,result);
wire [7:0] rule={opcode[12],opcode[31:25]};
wire accept=resetn && valid && (opcode & 32'h607f)==32'h2b && legal[rule];
parameter [255:0] legal=0;
wire [31:0] expected;
genvar i;
generate for(i=0;i<32;i=i+1) begin: cells
 localparam base=(i/8)*8;
 wire [2:0] address={cur[base+(i+7)%8],cur[i],cur[base+(i+1)%8]};
 assign expected[i]=old[i]^rule[address];
end endgenerate
assign mismatch=(ack!=accept)||(write!=accept)||hold||
                (result!=(accept?expected:0));
endmodule
