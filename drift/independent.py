"""Verify the supplementary geometry experiment using tuple contexts and explicit noise masks."""
import itertools,csv,json
from functools import lru_cache
from .units import Path,require

@lru_cache(None)
def outcomes(clean):
    cases=[]
    for flips in itertools.product([0,1],repeat=len(clean)):
        weight=1
        for b in flips:weight*=9 if b else 41
        cases.append((tuple(x^m for x,m in zip(clean,flips)),weight))
    require(sum(t[1] for t in cases)==50**len(clean),'noise distribution')
    return cases

def verify():
    doc=json.loads(Path('drift/evidence/diagnostic.json').read_text())
    expected=list(csv.DictReader(Path('drift/tables/diagnostic.csv').read_text().splitlines()))
    for family in ['prior','cross']:
        errors=[0]*69
        for i in range(64):
            adjacent=[j for j in range(64) if abs(i//8-j//8)+abs(i%8-j%8)==1] if family=='cross' else []
            def bits(image):return tuple((image>>n)&1 for n in [i]+adjacent)
            freq={}
            for image in doc['tra']:
                for corrupted,w in outcomes(bits(image)):
                    freq.setdefault(corrupted,[0,0])[(image>>i)&1]+=w
            for index,image in enumerate(doc['tes']):
                for word,w in outcomes(bits(image)):
                    zero,one=freq[word]
                    answer=int(one>zero) if zero!=one else word[0]
                    errors[index]+=w*(50**(4-len(adjacent)))*(answer!=((image>>i)&1))
        require(errors==[int(r[family]) for r in expected],'independent '+family)
    # Polynomial identity tested at every percentage from 0 through 50.
    n=0
    for p in range(51):
        for x in itertools.product([0,1],repeat=3):
            a=int(x[1]==x[2]==x[0]);c=int(x[1]==x[2]!=x[0])
            wrong=0
            for flips in itertools.product([0,1],repeat=3):
                t=sum(flips)
                pred=int(sum(v^w for v,w in zip(x,flips))>=2)
                wrong+=(pred!=x[0])*p**t*(100-p)**(3-t)
            require(wrong-p*10000==(100-2*p)*(10000*c-p*(100-p)*(2*(a+c)-1)),'formula')
            n+=1
    print('Independently verified both models on 69 images and',n,'triplet/noise cases.')

if __name__=='__main__':verify()
