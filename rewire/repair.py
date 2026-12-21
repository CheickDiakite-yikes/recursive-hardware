"""Post hoc diagnostic. Hold all 2,000 draws fixed, change only the probes."""
from collections import Counter
from .model import rand,job,initial,reference,pack
from .capacity import rectangles
from .audit import csvfile
from .study import BASE,read
from tools.record import require
import csv,sys


def alternatives(seed,i,g):
    a=initial(seed,i)
    for k in range(1,g):
        t=job(seed,i,k,a,True)
        a=[v for tag,v in reference(t)[0] if tag==6]
    r=rand(seed,i,g)
    for _ in range(256):r.getrandbits(32)
    probes=r.sample(range(32),12)
    parts=rectangles(a,range(32))
    draws=[]
    for _ in range(2000):
        selected=r.sample(range(32),r.randint(16,23))
        graph=0
        for j in selected:graph|=parts[j]
        draws.append(graph)
    graphs=set(draws)
    def signature(rows):
        return sum(0xffffffff<<(32*j) for j in rows)
    def count(m):
        return len({x&m for x in graphs})
    observed=count(signature(probes))
    require(observed<24,'old generator passed')
    chosen=[];v=0
    while len(chosen)<12:
        size,neg=max((count(v|signature([j])),-j) for j in range(32) if j not in chosen)
        chosen.append(-neg)
        v=signature(chosen)
        if size>=24:break
    seen=set()
    for pos,z in enumerate(draws,1):
        seen.add(z&v)
        if len(seen)>=24:break
    return dict(original=observed,possible=len(graphs),greedy=size,count=len(chosen),
                attempts=pos,probes=' '.join(map(str,chosen)),rescued=int(size>=24))


def run():
    rows=[]
    for sample in ('screen','dual'):
        seed=read(BASE/(sample+'-seed.json'))['root']
        for z in csv.DictReader((BASE/(sample+'.csv')).read_text().splitlines()):
            if z['cause']=='ready':continue
            i=int(z['index']);g=1+int(z['answered'])
            a=alternatives(seed,i,g)
            require(a['original']<=int(z['observed']) and a['possible']<=int(z['full']),'bounds')
            rows.append(dict(sample=sample,index=i,task=g,cause=z['cause'],**a))
    print(Counter((x['task'],x['cause'],x['rescued']) for x in rows))
    print(Counter(x['count'] for x in rows if x['rescued']))
    return rows


if __name__=='__main__':
    text=csvfile(run())
    dest=BASE/'repair.csv'
    if '--write' in sys.argv:dest.write_text(text)
    else:require(text==dest.read_text(),'replay')
