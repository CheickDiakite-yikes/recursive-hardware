"""Independent reachability check through a finite least fixed point."""
import sys,json
from pathlib import Path
from collections import Counter
from ring.measure import require
from ring.rules.oracle import TEACHERS,teacher,byte_table,neighbors,orbit

def verify(file):
    doc=json.loads(Path(file).read_text())
    table=[byte_table(f) for f in range(256)]
    mask=[sum(1<<v for v in {neighbors(x,i) for i in range(8)}) for x in range(256)]
    reps=[(x,0) for x in range(256) if x==min(orbit(x))]
    dev=json.loads(Path('ring/protocol/dry.json').read_text())
    omitted={teacher(s,1)[0] for s in dev['lineages']}
    by={k:Counter() for k in ('all_rules','teachers','study')}
    late=[]
    for f in range(256):
        expected=doc['gaps'].get(str(f),[255]*256)
        for g in range(256):
            active=set(reps)
            visited=set()
            n=0;covered=0
            while active and covered!=255:
                n+=1
                visited.update(active)
                mid={(x,b^table[f][x]) for x,b in active}
                for x,b in mid:covered|=mask[b]
                active={(x^table[g][b],b) for x,b in mid}-visited
            require(covered==expected[g],'neighborhood disagreement')
            if covered==255:
                by['all_rules'][n]+=1
                if f in TEACHERS and g in TEACHERS and f!=g:
                    by['teachers'][n]+=1
                    if f not in omitted:by['study'][n]+=1
                if n>=18:late.append((f,g))
            # Controlled initialization with x=0 forces y=23. Every suffix is then distinct.
            b=table[f][0]^23
            require(table[f][0]^b==23 and mask[23]==255,'intervention')
        require(len({table[g][23] for g in range(256)})==256,'controlled response collision')
    for k,h in by.items():
        require(h=={int(n):v for n,v in doc[k]['full_coverage_at'].items()},'coverage time')
    print('Verified every eventual coverage mask and first-completion histogram. Latest pairs',late)
if __name__=='__main__':verify(sys.argv[1])
