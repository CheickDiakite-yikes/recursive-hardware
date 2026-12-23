"""Rebuild the reader's two-delay experiment from the tables behind page 28."""
import json
from pathlib import Path
import sys
from journal.windows import joint as j
from tools.record import require

OUT=Path('flagship/pause.html')


def build():
    data=[]
    for label,p,_ in j.samples(True):
        data.append([label,p.b[1],p.r[1,'P'],p.r[1,'1'],p.a])
    text=OUT.with_suffix('.html.in').read_text()
    require(len(data)==120 and text.count('@TABLES@')==1,'missing data')
    return text.replace('@TABLES@',json.dumps(data,separators=(',',':')))


def references():
    tables=list(j.samples(True))
    for t in range(900,1001):
        yield [t,min(j.guarantee(p,j.X,p.b[1]*t//1000,0) for _,p,_ in tables)]


if __name__=='__main__':
    if sys.argv[1:]==['--write']:
        OUT.write_text(build())
    elif sys.argv[1:]==['--cases']:
        print(json.dumps(list(references())))
    else:
        require(len(sys.argv)==1 and OUT.read_text()==build(),'stale pause figure')
        exact=dict(references())
        for row in json.loads(j.OUT.read_bytes())['new']['rows']:
            require(exact[10*row['percent']]==row['margin_ns'],'wrong joint example')
        print('Verified the page 28 figure and all 101 positions of the reading control.')
