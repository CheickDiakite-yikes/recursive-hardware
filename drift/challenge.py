"""Fixed challenger. Complementary odd strides s and 16-s share a neighbor pair."""
from .units import unit,rot,Run,Path,route,system,sha,fits,save,tree
from .compact import compressor

def challenger(k):
    # Every odd radius is a member of one of four complementary pairs.
    # For the upper member, the same shifted neighbors exchange 16-bit halves.
    require_fold = k[0]=='f'
    text=unit('s1')
    body=text.split('reg [2:0] count;')[0].replace('id==8 || id<8','id<8')
    tail='wire [31:0] v='+text.split('wire [31:0] v=')[1]
    body+="""
wire upper=id[2];
wire [1:0] pairnum=id[1:0]^{2{upper}};
wire [31:0] other={x[15:0],x[31:16]};
"""
    def select(word,sign):
        return ' : '.join([f'pairnum=={i} ? '+rot(word,sign*(2*i+1)) for i in range(3)]+[rot(word,sign*7)])
    if require_fold:
        body+="""
reg shifted;
reg [31:0] regx;
wire ready=!upper || shifted;
always @(posedge clk) begin
 shifted<=hold;
 regx<=other;
end
wire [31:0] a=shifted?regx:x;
"""
    else:
        body+='wire ready=1; wire [31:0] a=upper?other:x;\n'
    body+='wire [31:0] L='+select('a',1)+', R='+select('a',-1)+';\n'
    body+='wire [31:0] filtered=(L&R)|(x&(L|R));\n'
    if k[1]=='c':
        tail=tail.replace('wire [5:0] cost='+tree(list(range(32)))+';',compressor())
    return body+tail

if __name__=='__main__':
    import sys
    for k in ['fc','ft','uc','ut']:
        r=Run(Path(sys.argv[1])/k)
        (r.d/'extension.v').write_text(challenger(k))
        (r.d/'system.v').write_text(system())
        rows=route(r,[7])
        save(r.d/'report.json',dict(kind=k,routes=rows,fits=fits(rows),source=sha(r.d/'extension.v')))
        print(k,rows[0],fits(rows),flush=True)
