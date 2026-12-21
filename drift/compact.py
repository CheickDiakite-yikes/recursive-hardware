"""Count mismatch bits with column compressors, minimizing wide additions."""
from .units import unit, tree, rot

def compressor():
    out=[]
    level=[f'v[{i}]' for i in range(32)]
    bits=[]
    while level:
        carry=[]
        while len(level)>1:
            i=len(out)
            n=min(3,len(level))
            pair=' + '.join("{1'b0,"+x+"}" for x in level[:n])
            out.append(f"wire [1:0] u{i}={pair};")
            level=level[n:]+[f'u{i}[0]']
            carry.append(f'u{i}[1]')
        bits.append(level[0])
        level=carry
    return '\n'.join(out)+'\nwire [5:0] cost={'+','.join(bits[::-1])+'};'

def compact(kind):
    txt=unit(kind)
    if kind.startswith('s'):
        txt=txt.replace('id==8 || id<8','id<8').replace('id==8?x: ','')
    return txt.replace('wire [5:0] cost='+tree(list(range(32)))+';',compressor())

def pilot(root,kinds):
    from .units import Run,Path,system,route,save,sha,fits
    for kind in kinds:
        r=Run(Path(root)/kind)
        (r.d/'extension.v').write_text(compact(kind))
        (r.d/'system.v').write_text(system())
        rows=route(r,[7])
        save(r.d/'report.json',dict(kind=kind,routes=rows,fits=fits(rows),source=sha(r.d/'extension.v')))
        print(kind,rows[0],fits(rows),flush=True)
if __name__=='__main__':
    import sys
    pilot(sys.argv[1],sys.argv[2:])
