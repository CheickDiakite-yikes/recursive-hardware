// One serial bit per accepted tick. Each complete block produces 32 LUT INITs.
// SELECT=0 hardwires the suite-wide best order 23401. SELECT=1 reads a flag
// for identity or reversal. A malformed frame latches error until reset.
module decoder #(parameter SELECT = 1)(
    input clk, input resetn, input enable, input data,
    output reg valid, output reg error, output reg [31:0] payload
);
    localparam [2:0] PIN=0, MODE=1, TABLE=2, CODE=3, RAW=4;
    localparam [2:0] HEAD = SELECT != 0 ? PIN : MODE;
    reg [2:0] state;
    reg revpin;
    reg [4:0] entry;
    reg [5:0] pos;
    reg [1:0] used, slot;
    reg [32:0] window;
    reg [33:0] dict [0:3];
    reg [31:0] partial;
    wire [33:0] field = {window, data};
    wire [33:0] stamp = dict[field[1:0]];
    wire [2:0] size = field[8] ? 3'd2 + {1'b0,stamp[33:32]} : 3'd1;
    wire [3:0] next_used = {2'd0,used} + {1'b0,size};
    wire [31:0] source = state == RAW ? field[31:0] :
                        field[8] ? stamp[31:0] : {field[7:0],24'b0};
    wire [31:0] little = {source[7:0],source[15:8],source[23:16],source[31:24]};
    wire [31:0] assembled = state == RAW ? little : partial | (little << {used,3'b000});
    wire [31:0] result;
    genvar i;
    generate for(i=0;i<32;i=i+1) begin: unmap
        localparam integer BACK = (i%2)*16 + ((i/2)%2)*8 + ((i/4)%2)*4 + ((i/8)%2)*2 + i/16;
        localparam integer FIXED = (i/4) + (i%4)*8;
        assign result[i] = SELECT == 0 ? assembled[FIXED] :
                           revpin ? assembled[BACK] : assembled[i];
    end endgenerate
    always @(posedge clk) begin
        valid <= 0;
        if (!resetn) begin
            state <= HEAD;
            revpin <= 0;
            error <= 0;
            entry <= 0;
            pos <= 0;
            slot <= 0;
            used <= 0;
            partial <= 0;
            window <= 0;
            payload <= 0;
        end else if (enable && !error) begin
            window <= field[32:0];
            case (state)
                PIN: begin revpin <= data; state <= MODE; end
                MODE: state <= data ? TABLE : RAW;
                TABLE: if (pos == 33) begin
                    if (field[33:32]==3 ||
                        (field[33:32]==0 && field[15:0]!=0) ||
                        (field[33:32]==1 && field[7:0]!=0)) error <= 1;
                    dict[slot] <= field;
                    slot <= slot + 1'b1;
                    if (slot==3) state <= CODE;
                    pos <= 0;
                end else pos <= pos + 1'b1;
                CODE, RAW: if (pos == (state==CODE ? 8 : 31)) begin
                    pos <= 0;
                    if (state == CODE && (field[8:0]>259 || next_used>4)) error <= 1;
                    else if (state == RAW || next_used==4) begin
                        payload <= result;
                        valid <= 1;
                        partial <= 0;
                        used <= 0;
                        entry <= entry + 1'b1;
                        if (entry==31) state <= HEAD;
                    end else begin
                        partial <= assembled;
                        used <= next_used[1:0];
                    end
                end else pos <= pos + 1'b1;
                default: error <= 1;
            endcase
        end
    end
endmodule
