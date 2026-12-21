"""Exact conditional risks under iid sensor flips. All arithmetic is integer until reporting."""
from collections import Counter
from functools import lru_cache
from .data import digits,require,sha
from .audit import ROOT,Bundle,Path,frozen,struct
from .report import save,table,sys

P=9;Q=41;DEN=P+Q
def weight(d,x,y):
    z=(x^y).bit_count()
    return P**z*Q**(d-z)

def risk_formula(a,c,n):
    # Difference from identity is (1-2p) [ c - p(1-p)(2a+2c-1) ] for proportions a,c.
    return n*P*DEN**2+(Q-P)*(c*DEN**2-P*Q*(2*a+2*c-n))

def decide(counts,d):
    result=0
    for noisy in range(1<<d):
        s=sum(n*weight(d,x,noisy)*(1 if x&1 else -1) for x,n in counts.items())
        result|=int(s>0 or (s==0 and noisy&1))<<noisy
    return result

@lru_cache(None)
def loss(rule,x,d):
    return sum(weight(d,x,j) for j in range(1<<d) if (rule>>j)&1!=x&1)

def verify_formula():
    rule=sum((v.bit_count()>=2)<<v for v in range(8))
    for x in range(8):
        t=sum((x>>j&1)!=(x&1) for j in [1,2])
        require(loss(rule,x,3)==risk_formula(int(t==0),int(t==2),1),'risk identity')

def triple_stats(words,r):
    a=c=0
    for w in words:
        u=(w^((w>>r)|(w<<(32-r))))&0xffffffff
        v=(w^((w<<r)|(w>>(32-r))))&0xffffffff
        a+=32-(u|v).bit_count()
        c+=(u&v).bit_count()
    n=32*len(words)
    risk=risk_formula(a,c,n)
    return dict(radius=r,unanimous=a,isolated=c,n=n,expected=risk/(DEN**3*n),
                can_improve=(2*a+2*c-n)>4*c)

def layout_risk():
    z=Bundle(ROOT/'trials.zip')
    records=[]
    for key in frozen()['tasks']:
        words=[y for x,y in struct.iter_unpack('<II',z.raw(key+'/held.bin'))]
        winner=z.get(key+'/outcome.json')['choice']
        for r in range(1,16,2):
            records.append(dict(batch=key,chosen=(2*winner+1==r),**triple_stats(words,r)))
    z.close()
    return records

def context(x,idx):
    return sum((x>>i&1)<<j for j,i in enumerate(idx))

def neighbors(i,shape):
    y,x=divmod(i,8)
    if shape=='prior':return [i]
    if shape=='cross':
        return [i]+[a*8+b for a,b in [(y-1,x),(y+1,x),(y,x-1),(y,x+1)] if 0<=a<8 and 0<=b<8]
    block=32*(i//32)
    return [i,block+(i-shape)%32,block+(i+shape)%32]

def train(data,shape):
    ids=[neighbors(i,shape) for i in range(64)]
    counts=[Counter(context(x,j) for x in data) for j in ids]
    if isinstance(shape,int):
        rule=decide(sum(counts,Counter()),3)
        rules=[rule]*64
    else:rules=[decide(c,len(j)) for c,j in zip(counts,ids)]
    totals=sum(n*loss(r,x,len(j))*DEN**(5-len(j)) for r,j,c in zip(rules,ids,counts) for x,n in c.items())
    return totals,ids,rules

def score(image,learner):
    _,ids,rules=learner
    return sum(loss(r,context(image,j),len(j))*DEN**(5-len(j)) for r,j in zip(rules,ids))

def make(path,out):
    # Only the previously unused index ranges enter this supplementary diagnostic.
    doc={k:[a+(b<<32) for a,b in digits(path,k)[n:]] for k,n in [('tra',2880),('tes',1728)]}
    require(len(doc['tra'])==943 and len(doc['tes'])==69,'split')
    # 64-bit thresholded rows only, with no classification labels.
    save(out,dict(attribution='Alpaydin and Kaynak (1998), UCI Optical Recognition of Handwritten Digits. CC BY 4.0. Thresholded at 8. See drift/sources.md.',**doc))

def compute(doc):
    verify_formula()
    prior=train(doc['tra'],'prior')
    cross=train(doc['tra'],'cross')
    allrules={r:train(doc['tra'],r) for r in range(1,16,2)}
    opt=min(allrules,key=lambda r:allrules[r][0])
    held=doc['tes']
    per=[]
    for j,x in enumerate(held):
        per.append(dict(index=j+1728,raw=P*DEN**4*64,prior=score(x,prior),cross=score(x,cross),lookup=score(x,allrules[opt])))
    denom=64*DEN**5
    risks={k:sum(v[k] for v in per)/len(per)/denom for k in ('raw','prior','cross','lookup')}
    words=[w for x in held for w in [x&0xffffffff,x>>32]]
    estimates=[triple_stats(words,r) for r in range(1,16,2)]
    measured=layout_risk()
    stats={}
    for label,prefix in [('uci','uci'),('synthetic','s')]:
        rows=[r for r in measured if r['batch'].startswith(prefix)]
        chosen=[r for r in rows if r['chosen']]
        aggregate=[]
        for rad in range(1,16,2):
            xs=[x for x in rows if x['radius']==rad]
            aggregate.append(dict(radius=rad,**{k:sum(x[k] for x in xs) for k in ['n','unanimous','isolated']},
                                  expected=sum(x['expected'] for x in xs)/len(xs)))
        stats[label]=dict(selected=sum(t['expected'] for t in chosen)/len(chosen),
            any_improves=len({t['batch'] for t in rows if t['expected']<P/DEN}),
            selected_improves=sum(t['expected']<P/DEN for t in chosen),fixed=aggregate)
    result=dict(expected=risks,denominator=denom,learned_radius=opt,learned_rule=allrules[opt][2][0],
         images=len(held),better_than_raw=sum(r['cross']<r['raw'] for r in per),better_than_prior=sum(r['cross']<r['prior'] for r in per),
         radii=estimates,main=stats)
    table(Path('drift/tables/diagnostic.csv'),per)
    table(Path('drift/tables/contexts.csv'),measured)
    save(Path('drift/tables/risk.json'),result)
    return result

if __name__=='__main__':
    import json
    data=ROOT/'diagnostic.json'
    if len(sys.argv)>1:
        require(not data.exists(),'preserve split')
        make(sys.argv[1],data)
    out=compute(json.loads(data.read_text()))
    print(out['expected'],out['better_than_prior'],min(t['expected'] for t in out['radii']))
