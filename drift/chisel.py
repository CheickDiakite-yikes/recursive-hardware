"""Additional fixed control. Unfold the complementary-pair factorization with alternative LUT decompositions."""
from .sweep import Path,sys,read,save,sha,Run,require,system,route_one,fits
from .challenge import challenger
from .compact import compressor
from .units import tree,rot

def realize(k):
    change,expr,pop=map(int,k)
    text=challenger('ut')
    if change:
        text=text.replace('wire upper=id[2];','wire upper=!id[2];').replace("pairnum=id[1:0]^{2{upper}}","pairnum=id[1:0]^{2{!upper}}")
        for s in [1,3,5,7]:
            for sign in [1,-1]:
                text=text.replace(rot('a',sign*s),rot('a',sign*(16-s)))
    if expr:
        text=text.replace('(L&R)|(x&(L|R))','x^((L^x)&(R^x))')
    if pop:
        text=text.replace('wire [5:0] cost='+tree(list(range(32)))+';',compressor())
    return text

def tune(base):
    for i in range(1,8):
        tag=f'{i:03b}'
        root=Path(base)/tag
        stamp=root/'done.json'
        if stamp.exists():
            require(read(stamp)['source']==sha(root/'extension.v'),'control change')
            continue
        r=Run(root)
        (r.d/'extension.v').write_text(realize(tag))
        (r.d/'system.v').write_text(system())
        net=r.d/'net.json'
        r.call('synth','yosys','-p',f'read_verilog vendor/picorv32.v {r.d}/extension.v {r.d}/system.v; synth_ecp5 -nowidelut -top system -json {net}',timeout=90)
        rows=[route_one(r,net,7)]
        if fits(rows) and rows[0]['TRELLIS_COMB']<=2272:
            rows.extend(route_one(r,net,j) for j in (19,41))
        save(stamp,dict(kind=tag,source=sha(r.d/'extension.v'),routes=rows,fits=len(rows)==3 and fits(rows)))
        print(tag,rows[0]['TRELLIS_COMB'],flush=True)

if __name__=='__main__':tune(sys.argv[1])
