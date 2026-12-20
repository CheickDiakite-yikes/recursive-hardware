import sys,json,subprocess,tempfile
from pathlib import Path
from ring.measure import require
from ring.theory.cover import census

def audit(path):
    doc=json.loads(Path(path).read_text())
    require(json.loads(json.dumps(census()))==doc,'census drift')
    with tempfile.TemporaryDirectory() as d:
        out=Path(d)/'check'
        subprocess.run(['c++','-std=c++17','-O3','ring/theory/check.cpp','-o',out],check=True,timeout=30)
        lines=subprocess.check_output([out],text=True,timeout=60).splitlines()
    require(len(lines)==16,'incomplete')
    for d,line in enumerate(lines,1):
        x=doc['single'][str(d)]
        expected=[d,x['unique']]
        if d in (4,13):
            y=x['minimum']
            expected.extend([y['k'],y['count'],*y['first']])
        require(expected==list(map(int,line.split())),'cross-check failed')
    print('Verified all 16 class counts and the two complete minimum input-set enumerations.')
if __name__=='__main__':audit(sys.argv[1])
