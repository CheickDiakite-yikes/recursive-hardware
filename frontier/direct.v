// Independent of both expression emission and the instruction decoder.
// Compare the actual reachable opcode pairs and the six-word composition.
module direct(input [31:0] x,y,z, output bad);
wire [31:0] a0,a1,a2,b0,b1,b2,u,v,w;
wire [8:0] done,wr,hold;
staged s0(1'b1,1'b1,@S0@,x,y,done[0],wr[0],hold[0],a0);
staged s1(1'b1,1'b1,@S1@,x,y,done[1],wr[1],hold[1],a1);
staged s2(1'b1,1'b1,@S2@,x,y,done[2],wr[2],hold[2],a2);
flat f0(1'b1,1'b1,@F0@,x,y,done[3],wr[3],hold[3],b0);
flat f1(1'b1,1'b1,@F1@,x,y,done[4],wr[4],hold[4],b1);
flat f2(1'b1,1'b1,@F2@,x,y,done[5],wr[5],hold[5],b2);
first e0(1'b1,1'b1,@E0@,x,y,done[6],wr[6],hold[6],u);
first e1(1'b1,1'b1,@E1@,u,z,done[7],wr[7],hold[7],v);
center c0(1'b1,1'b1,@C0@,x,y,done[8],wr[8],hold[8],w);
wire [31:0] reference = (((((x+32'd1)<<3)^y)>>2)&z)-32'd2;
assign bad = !(&done) || !(&wr) || (|hold) ||
             a0!=b0 || a1!=b1 || a2!=b2 ||
             a0!={27'b0,x[11:7]} || a1!=(y<<x[24:20]) ||
             a2!=((x==32'd19)?32'd0:y) ||
             v!=reference || ((w&z)-32'd2)!=reference;
endmodule
