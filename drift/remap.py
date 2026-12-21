"""Architecture-preserving changes of neighbor wiring. Keep the original majority and count tree."""
from .layout import offsets,slot,rot
from .units import Path,sys,unit,require,Run,route,fits,system,save,sha
def delayed(k):
    return offsets(('q' if k[0]=='n' else 'p')+k[1:])

def mapped(k):
    a=int(k[1:])
    require(k[0] in 'mn' and a in range(1,16,2),'remap')
    w=4 if k[0]=='n' else 2
    txt=unit(f's{w}')
    if a!=1:
        # Reuse the physical start select and shift count by translating the opcode.
        code="".join(f"raw=={i}? 7'd{slot(a,i)} : " for i in range(8))
        txt=txt.replace("wire [6:0] id=op[31:25];",f"wire [6:0] raw=op[31:25];\nwire [6:0] id={code}raw;")
        import re
        changes={rot(x,s):rot(x,a*s) for x,s in [('L',2),('R',-2)] +
                 [('x',sign*(1+2*j*(8//w))) for j in range(w) for sign in (1,-1)]}
        txt=re.sub('|'.join(map(re.escape,changes)),lambda m:changes[m.group(0)],txt)
    return txt

if __name__=='__main__':
    for tag in sys.argv[2:]:
        r=Run(Path(sys.argv[1])/tag)
        src=mapped(tag)
        (r.d/'extension.v').write_text(src)
        (r.d/'system.v').write_text(system())
        rows=route(r,[7])
        print(tag,rows[0]['TRELLIS_COMB'],fits(rows),delayed(tag),flush=True)
        save(r.d/'report.json',dict(kind=tag,routes=rows,fits=fits(rows),source=sha(r.d/'extension.v')))
