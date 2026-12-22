"""Rational vertex and slope checks for MARGIN.md. No optimizer required."""
from fractions import Fraction as F
from itertools import combinations, permutations
import json
from .reprice import HERE, need

EDGES = set('AC AD AE BC BD BE CE DE'.split())
JOBS = [
    ('/1 AC/A AD/2 AE/3 CE/C DE/E BC/D BD/B BE/', (7,-2,-3)),
    ('/A AC/C AE/1 CE/E AD/2 DE/D BC/3 BD/B BE/', (3,-2,-1))
]


def trace(moves):
    box = EDGES.copy()
    coefficients = [(0,0,0)]
    for step in moves.split():
        out,entry = step.split('/')
        if out:
            box.remove(out)
        if entry:
            need(entry not in box,'duplicate')
            box.add(entry)
        need(len(box)<=9,'too many stamps')
        u = sum(3-(a in box)-(b in box) for a,b in EDGES-box)
        coefficients.append((u,-len(box & set('ABCDE')),-len(box & set('123'))))
    need(box == set('ABCDE123'),'wrong goal')
    return coefficients


def corners(inequalities):
    """All vertices of closed bounded polygons Ax + By + C >= 0."""
    for (a,b,c),(d,e,f) in combinations(inequalities,2):
        det=a*e-b*d
        if det:
            x,y=F(b*f-c*e,det),F(c*d-a*f,det)
            if all(u*x+v*y+w>=0 for u,v,w in inequalities):
                yield x,y


def uniform():
    checks=0
    for side,(moves,peak) in enumerate(JOBS):
        steps=trace(moves)
        need(steps[-1]==(8,-5,-3),'gain')
        for positive in (False,True):
            region=[(1,0,0),(-1,0,1),(0,1,0),(0,-1,1),(-8,5,3),
                    (2,0,-1) if side else (-2,0,1),
                    peak if positive else tuple(-v for v in peak)]
            vertices=set(corners(region))
            need(vertices,'empty region')
            for w,b in vertices:
                def loss(row):
                    return row[0]*w+row[1]*b+row[2]
                bound=loss(peak) if positive else 0
                need(max(map(loss,steps))<=bound,'missed a larger peak')
                if positive:
                    gain=3+5*b-8*w
                    need(2*gain+5*bound==(1-w if side else 19*w-9),'combination')
                    need(2*gain+5*bound<=min(w,19*w-9),'domination')
                checks+=1
    return checks


def cycle_check():
    pairs=set(combinations(range(5),2))
    count=0
    for absent in combinations(sorted(pairs),2):
        graph=pairs-set(absent)
        for p in permutations(range(5)):
            cycle={tuple(sorted((p[i-1],p[i]))) for i in range(5)}
            if cycle<=graph:
                break
        else:
            raise ValueError('missing cycle')
        need(all(sum(i in e for e in cycle)==2 for i in range(5)),'bonus cancellation')
        for e in graph:
            weight=F(int(e in cycle),2)
            crossing=sum(F(1,2) for t in cycle if len(set(t)&set(e))==1)
            need(crossing==2-2*weight,'crossing charge')
            # Slopes of D/16-U and 5D-8M-48U to either side of M/2.
            for slope in (-3,1):
                a=F(1,16)+(1-weight)*slope
                b=5+48*(1-weight)*slope
                need(a*slope>0 and b*slope>0 and (3+40*(1-weight)*slope)*slope>0,'wrong slope')
        count+=1
    return count


def main():
    checks,graphs=uniform(),cycle_check()
    v=json.loads((HERE/'examples.json').read_bytes())[1]
    gain=v['start']-v['end']
    peak=v['paths'][1]['peak']-v['start']
    need(peak==gain and peak*172==v['start'] and peak*168==v['coverage']['start'],'not sharp')
    repeated=json.loads((HERE/'examples.json').read_bytes())[2]
    delta=repeated['start']-repeated['end']
    need(delta==6 and delta*142==repeated['start'] and
         repeated['paths'][1]['peak']==repeated['start']+delta,'repeated word margin')
    print(checks,'polygon vertices with multiplicity,',graphs,'graphs, margins 1/142, 1/172 and 1/168')


if __name__=='__main__':
    main()
