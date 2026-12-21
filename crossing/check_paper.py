"""Catch sign flips, count errors and stale numeric cells in the print edition."""
from pathlib import Path
from fractions import Fraction as F
import json,sys
from tools.record import require
from .odds import line


def read(key):return json.loads(Path('crossing',key+'.json').read_text())


def check(text):
    pages=[' '.join(p.split()) for p in text.split('\f') if p.strip()]
    require(len(pages)==5,'five pages')
    data=read('all_paths')
    rows=data['graph']['choices']
    q=F(605,1000)
    loss=min(line(t,q) for t in data['restricted'])-min(line(t,q) for t in rows)
    require(f'{float(loss):.3f}' in pages[0],'penalty')
    for row in rows:
        if row['distance'] not in [4,13,14]:continue
        a,b=row['cost']
        *_,u,v=row['endings'][0]
        require(f"{row['distance']} originals out {a:,} {b:,} {u} to {v}" in pages[1],'pair')
    risk=next(r for r in data['risk'] if r['n']==16)
    for x in [data[k] for k in ('blind','informed','future')]+[risk[k] for k in ('matched','reversal','null')]:
        require(f'{float(F(x)):,.2f} {float(F(x)-F(data["blind"])):+,.2f}' in pages[2],'risk row')
    for x in read('odds')['fixed']:require(f'{float(F(x)):,.1f}' in pages[2],'fixed')
    c=read('cycles')
    for arm in ['fixed','rom','learned']:
        values=[]
        for key in ('live','fast'):
            values.append(sum(min(r[key]['private'],r[key]['shared']) if arm=='fixed' else r[key][arm] for r in c['rows']))
        require(' '.join(f'{x:,}' for x in values) in pages[3],'cycle total')
    for v in (c['training'],c['fast']['comparisons']['endpoints']['aggregate'],c['fast']['comparisons']['follow']['aggregate']):
        require(f'{v:,}' in pages[3],'cost')
    for v in (data['second_solver'][0],data['graph']['orbits'],read('forks')['pairs'][-1]['prefix_ops']):
        require(f'{v:,}' in pages[4],'verification')
    print('Five pages. Printed costs, trade counts, conditional risks and cycles agree.')


if __name__=='__main__':check(sys.stdin.read())
