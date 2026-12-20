"""Boundary observations and the exact reachable neighborhood criterion."""
import json,sys,subprocess,tempfile
from collections import Counter
from pathlib import Path
from ring.measure import require,save
from ring.rules.oracle import teacher,TEACHERS,byte_table,neighbors

def compute():
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'paths'
        subprocess.run(['c++','-std=c++17','-O3','ring/theory/paths.cpp','-o',path],check=True,timeout=30)
        records=subprocess.check_output([path],text=True,timeout=90)
    data={}
    for l in records.splitlines():
        f,g,*m=map(int,l.split())
        require(len(m)==6 and all((x|y)==y for x,y in zip(m[:4],m[1:5])),'invalid coverage')
        data[f,g]=m
    require(len(data)==65536,'missing pair')
    # Every assignment on never-visited entries has the exact same trajectory.
    for (f,g),m in data.items():
        for t in range(5):
            unseen=255-m[t]
            bits=unseen
            while bits:
                require(data[f,g^bits][t]==m[t],'bad equivalence')
                bits=(bits-1)&unseen
    dev=json.loads(Path('ring/protocol/dry.json').read_text())
    study=set(TEACHERS)-{teacher(s,1)[0] for s in dev['lineages']}
    def summary(pairs):
        hist=Counter(data[p][5] for p in pairs if data[p][4]==255)
        groups=[Counter((f,g&data[f,g][j],data[f,g][j]) for f,g in pairs) for j in range(5)]
        return dict(total=len(pairs),singletons=[sum(data[p][i]==255 for p in pairs) for i in range(5)],
              restricted_classes=[len(counts) for counts in groups],
              full_coverage_at=dict(hist),incomplete_parents=dict(Counter(f for f,g in pairs if data[f,g][4]!=255)))
    return dict(all_rules=summary(list(data)),
                teachers=summary([(f,g) for f in TEACHERS for g in TEACHERS if f!=g]),
                study=summary([(f,g) for f in study for g in TEACHERS if f!=g]),
                gaps={str(f):[m[4] for (i,g),m in data.items() if i==f] for f in range(256)
                      if any(data[f,g][4]!=255 for g in range(256))})
if __name__=='__main__':
    doc=compute()
    for k in ('all_rules','teachers','study'):
        print(k,json.dumps(doc[k])[:850])
    save(Path(sys.argv[1]),doc)
