"""Reprice every witness as literal strings. Cross-check the Pareto frontier twice."""
import json,sys
from pathlib import Path
from fractions import Fraction as F
from tools.record import Run,require,save,sha
from turning.boxes import cost_sum
from .route_run import execute
from .model import WORDS,JOBS
from .odds import hull,risks,decide,line

OUT=Path('crossing/all_paths.json')


def literal(n,mask):
    k=n*n
    labels=['AB','CD','EF','GH'][:n]+['IJ','KL','MN','OP'][:n]
    grid=[p+q for p in labels[:n] for q in labels[n:]]
    tokens=grid+labels
    require(0<=mask<1<<len(tokens) and 0<=k-mask.bit_count()<=2*n,'stamp count')
    return {w for j,w in enumerate(tokens) if mask>>j&1}|set(WORDS[16:16+k-mask.bit_count()])


def trace(n,path,types,start):
    grid=literal(n,(1<<(n*n))-1)
    log=[]
    for x,a in zip(path,types,strict=True):
        box=literal(n,x)
        trade=len(start-box)
        require(trade==len(box-start)<=1,'invalid trade')
        h,l=JOBS[a]
        count=cost_sum({w:h for w in grid}|{w:l for w in WORDS[16:16+2*n]},box)
        log.append([next(iter(start-box),''),next(iter(box-start),''),count,trade])
        start=box
    return log,start


def check(n,rows):
    home=literal(n,(1<<(n*n))-1)
    for j,r in enumerate(rows):
        r['position']=j
        pre,mid=trace(n,r['prefix'],[1]*16,home)
        require(sum(p+t for _,_,p,t in pre)==r['first'],'prefix cost')
        require(r['distance_mask']&(1<<len(home-mid)),'witness distance')
        for i,label in enumerate(('short','long')):
            after,end=trace(n,r[label],[1]*(72*i)+[0]*24,mid)
            require(end==home and sum(p+t for _,_,p,t in pre+after)==r['cost'][i],'outcome cost')


def report(data):
    for key,d in data.items():check(int(key[0]),d['choices'])
    g=data['4-1']
    rows=g['choices']
    for r in rows:
        require(r['distance_mask'].bit_count()==1,'distance tie')
        r['distance']=r['distance_mask'].bit_length()-1
    restricted=data['4-restricted']['choices']
    for r in restricted:
        d=[16-(m&65535).bit_count() for m in r['prefix']]
        require(d==sorted(d),'monotonic witness')
    pieces=hull(rows)
    for p in pieces:p['distance']=rows[p['position']]['distance']
    cut=F(363,601)
    values=[line(r,cut) for r in rows]
    require([r['distance'] for r,v in zip(rows,values) if v==min(values)]==[4,13],'switch tie')
    require(rows[16]['endings']==[[14,13,247,250]] and rows[17]['endings']==[[15,14,241,247]],'unexpected predecessor')
    def best(q):return line(rows[decide(rows,q)],q)
    warm=32*208
    return dict(graph=g,active=pieces,restricted=restricted,blind=str(warm+best(F(1,2))),
                informed=str(warm+(best(F(1,10))+best(F(9,10)))/2),
                future=str(warm+(best(F(0))+best(F(1)))/2),
                risk=[risks(rows,n) for n in [0,1,2,4,8,16,32,64]])


def verify(root):
    execute(root/'first')
    data=json.loads((root/'first/routes.json').read_text())['data']
    r=Run(root/'second')
    exe=r.d/'independent'
    r.call('build','c++','-std=c++17','-O3','-Wall','-Wextra','crossing/independent.cpp','-o',exe)
    lines=r.call('independent',exe,timeout=180).splitlines()
    totals=list(map(int,lines[0].split()))
    require([list(map(int,row.split())) for row in lines[1:]]==
            [t['cost']+[t['distance_mask']]+sum(t['endings'],[]) for t in data['4-1']['choices']],'frontiers differ')
    result=report(data)
    result['second_solver']=totals
    result['checks']={k:[v['masks'],v['orbits'],len(v['choices'])] for k,v in data.items()}
    result['sources']={p:sha(p) for p in ['crossing/independent.cpp','crossing/routes.cpp','crossing/frontier.py',
                                             'crossing/route_run.py','crossing/odds.py','turning/boxes.py']}
    if '--write' in sys.argv:
        require(not OUT.exists(),'already saved')
        save(OUT,result)
    else:require(json.loads(OUT.read_text())==result,'result changed')
    print(result['checks'],totals)
    print('thresholds',[(p['after'],p['distance']) for p in result['active']])
    print('blind, informed, future',result['blind'],result['informed'],result['future'])
    for rec in result['risk']:
        print(rec['n'],*[round(float(F(rec[key])),5) for key in ['matched','reversal','null']])


if __name__=='__main__':verify(Path(sys.argv[1]))
