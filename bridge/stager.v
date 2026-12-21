// An external reset pulse marks each independent block. One accepted bit per tick.
// EXTEND permits 11 before the first length to announce five following records.
module stager #(parameter EXTEND=1)(
    input clk, input resetn, input enable, input data,
    output reg valid, output reg error, output reg [31:0] payload
);
    localparam [2:0] MODE=0, PREFIX=1, TABLE=2, CODE=3, RAW=4;
    reg [2:0] state;
    reg [5:0] pos;
    reg [1:0] used;
    reg [2:0] slot;
    reg extra;
    reg [32:0] window;
    reg [33:0] dict [0:3+EXTEND];
    reg [31:0] partial;
    wire [33:0] field = {window,data};
    wire [33:0] stamp;
    generate
        if (EXTEND!=0) assign stamp = dict[field[2:0]];
        else assign stamp = dict[field[1:0]];
    endgenerate
    wire [2:0] size = field[8] ? 3'd2 + {1'b0,stamp[33:32]} : 3'd1;
    wire [3:0] finish = {2'd0,used}+{1'b0,size};
    wire [31:0] source = state==RAW ? field[31:0] :
                         field[8] ? stamp[31:0] : {field[7:0],24'b0};
    wire [31:0] little = {source[7:0],source[15:8],source[23:16],source[31:24]};
    wire [31:0] result = state==RAW ? little : partial | (little << {used,3'b000});
    wire [8:0] highest = extra ? 9'd260 : 9'd259;
    always @(posedge clk) begin
        valid <= 0;
        if (!resetn) begin
            state <= MODE;
            error <= 0;
            extra <= 0;
            pos <= 0;
            used <= 0;
            slot <= 0;
            partial <= 0;
            window <= 0;
            payload <= 0;
        end else if (enable && !error) begin
            window <= field[32:0];
            case (state)
                MODE: state <= data ? PREFIX : RAW;
                PREFIX: if (pos==1) begin
                    state <= TABLE;
                    if (field[1:0]==3) begin
                        if (EXTEND==0) error <= 1;
                        else extra <= 1;
                        pos <= 0;
                    end else pos <= 2;
                end else pos <= 1;
                TABLE: if (pos==33) begin
                    if (field[33:32]==3 ||
                        (field[33:32]==0 && field[15:0]!=0) ||
                        (field[33:32]==1 && field[7:0]!=0)) error <= 1;
                    dict[slot[1+EXTEND:0]] <= field;
                    if (slot==(extra ? 4 : 3)) state <= CODE;
                    slot <= slot+1'b1;
                    pos <= 0;
                end else pos <= pos+1'b1;
                CODE,RAW: if (pos==(state==CODE ? 8 : 31)) begin
                    pos <= 0;
                    if (state==CODE && (field[8:0]>highest || finish>4)) error <= 1;
                    else if (state==RAW || finish==4) begin
                        payload <= result;
                        valid <= 1;
                        used <= 0;
                        partial <= 0;
                    end else begin
                        partial <= result;
                        used <= finish[1:0];
                    end
                end else pos <= pos+1'b1;
                default: error <= 1;
            endcase
        end
    end
endmodule
