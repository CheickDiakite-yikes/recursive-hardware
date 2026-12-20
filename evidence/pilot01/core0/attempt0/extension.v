module extension(input resetn,valid,input [31:0] op,a,b,
 output done,wr,hold,output [31:0] z);
assign done=resetn && valid && op[6:0]==7'h2b && op[31:25]==0 && (1'b0);
assign wr=done;
assign hold=0;
wire [31:0] v=32'b0;
wire [5:0] count=((((({5'b0,v[0]}+{5'b0,v[1]})+({5'b0,v[2]}+{5'b0,v[3]}))+(({5'b0,v[4]}+{5'b0,v[5]})+({5'b0,v[6]}+{5'b0,v[7]})))+((({5'b0,v[8]}+{5'b0,v[9]})+({5'b0,v[10]}+{5'b0,v[11]}))+(({5'b0,v[12]}+{5'b0,v[13]})+({5'b0,v[14]}+{5'b0,v[15]}))))+(((({5'b0,v[16]}+{5'b0,v[17]})+({5'b0,v[18]}+{5'b0,v[19]}))+(({5'b0,v[20]}+{5'b0,v[21]})+({5'b0,v[22]}+{5'b0,v[23]})))+((({5'b0,v[24]}+{5'b0,v[25]})+({5'b0,v[26]}+{5'b0,v[27]}))+(({5'b0,v[28]}+{5'b0,v[29]})+({5'b0,v[30]}+{5'b0,v[31]})))));
assign z=done ? {26'b0,count} : 32'b0;
endmodule
