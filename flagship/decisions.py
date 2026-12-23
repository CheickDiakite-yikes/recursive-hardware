"""The new scheduling argument and the separate finite proof, as vector figures."""
from math import cos, pi, sin
import json
from pathlib import Path

from .layout import (L, X, W, T, F, H, INK, PAPER, BLUE, TEAL, RED, MUTED,
                     RULE, REPO, SKY, GOLD, DEEP, COOL)
from bridge.cut_bound import verify

SNAP = REPO + '/blob/0877438648dbefd0870f9adc26f41d68447df4ab/'
PROOF = SNAP+'journal/RETURN.md'
DATA = SNAP+'journal/returns.json'
CUT = SNAP+'bridge/CUT_BOUND.md'
FIGURES = json.loads(Path('journal/returns.json').read_bytes())['summary']


def exits(p):
    p.start('III    /    A fixed allowance','What if we can go back only once?')
    p.body(131,'There is a catch in the previous answer. We allowed the machine to borrow its old wiring during every build. A controller that can do that only once has to decide when to use its one chance.',204,z=14.7)
    p.sub(224,'One temporary return for the whole job    /    Each block is 25,000 batches')
    for j,title in enumerate(['Now','After lesson 2','After lesson 3']):
        p.text(206+j*142,257,title,F,11.4,INK,'center')
    for i,(name,blocks,act) in enumerate([('One stack',[2,8,0],'Build now'),('Two stacks',[2,4,4],'Wait')]):
        y=286+i*88
        p.text(L,y+11,name,T,16,INK)
        p.text(L,y+34,act,F,12.3,TEAL if i==0 else BLUE)
        for j,m in enumerate(blocks):
            x=206+j*142
            for k in range(8):
                p.box(x-55+14*k,y-5,11,19,(BLUE if not j else TEAL) if k<m else '#E0E8E9',1)
            p.text(x,y+34,f'{25000*m:,}',H,11,MUTED,'center')
        p.rule(L,y+54,X,y+54,RULE)
    p.caption(454,'Both jobs begin on the programmable processor. We let each side see every remaining delivery as soon as it made its first choice. Both could then finish in the best way still open to them.',495)
    p.h(535,'Why split the same stack in two?')
    p.body(565,'When all the extra work comes after lesson two, the first circuit can earn its keep now and use the return during the second build. Split the work and the third build gets busy too. Waiting saves the return for that last stretch.',631,z=13.35)
    a,b=(FIGURES[k]/1e9 for k in ('burst_build_ns','split_wait_ns'))
    p.body(659,'The wrong first choice cost over %.3f seconds for one stack and over %.3f for two. We used 20 cost tables from two readers, two programs and five sets of build times.' % (int(a*1000)/1000,int(b*1000)/1000),712,z=13.3,face=T,col=TEAL)
    p.refs(('Check every schedule',PROOF),('Individual results',DATA),('Second calculation',SNAP+'journal/return_check.py'))


def thresholds(p):
    p.start('III    /    A decision rule','How much work makes it safe to build?')
    p.body(132,'Start on the programmable machine. How much work must be waiting now for building to win in all 20 cost tables, however much arrives at either later break? We let both sides see the future after their first choice.',204,z=14.7)
    p.sub(226,'First queue that makes building strictly faster for every later delivery')
    values=FIGURES['guaranteed_build_from']
    for i,(name,key,col) in enumerate([('No temporary return','without',BLUE),('One temporary return for the whole job','shared',BLUE),('A return available at every break','each_gap',TEAL)]):
        y=253+i*53
        p.text(L,y,name,F,12.2,col)
        p.text(X,y,f'{values[key]:,} batches',T,16,col,'right')
        p.box(L,y+9,W,12,'#E0E8E9',2)
        p.box(L,y+9,W*values[key]/140000,12,col,2)
    p.caption(409,'All bars run from zero to 140,000 batches of 32 drawings. These projections assume uninterrupted reading and charge for each transfer and memory load. The processor repeats drawings already in memory.',451)
    p.h(483,'Why the first two bars are equal')
    p.body(511,'Take a plan that waits. Match it with one that builds now and chooses the same machines later. During the second build the plan that waited can read faster. Its flexible processor can use the latest rule.',582,z=13.2)
    p.body(593,'That lead stops growing when the second build ends. The builder can pay to get its flexible processor back. But with only one return, both plans may save it for the third build. The earlier lead then stands.',659,z=13.2)
    p.caption(665,'We bounded all 13 plans. Here the third build gives a return at least as much value as the second. Swap the last two build times and the three thresholds become 339,061, 129,574 and 24,562 batches. A single return now helps.',719)
    p.refs(('Endpoint proof',PROOF),('All 20 tables',DATA),('Try to break it',SNAP+'tests/test_returns.py'),('Price swap',REPO+'/blob/792e13895e8db686ba9ebb9b4629ec3c281eca5f/journal/windows/pressure.json'))


def limits(p):
    p.start('III    /    A measurement that matters','What should we measure on a real chip?',dark=True)
    p.body(134,'Time the return to the programmable processor. Start when the old circuit stops reading. Stop when the new machine can read the next drawing correctly. Count any work we had to repeat.',204,z=14.6)
    p.label(L,228,'With 50,000 batches now and a return at every break',SKY)
    for i,(v,name,tail) in enumerate([
        ('17.54 ms','Already charged','Transfer the file and load memory.'),
        ('1.199 s','Extra per temporary return','The first tie if only these returns cost more.')]):
        y=280+i*85
        p.rule(L,y-30,X,y-30,DEEP)
        p.text(L,y+9,v,T,27,GOLD)
        p.text(221,y,name,F,13.2,PAPER)
        p.text(221,y+21,tail,H,11.5,COOL)
    p.caption(420,'We do not know the actual delay. Below the first tie, building now wins for every later queue at the recorded prices. Above it, at least one comparison needs to know when the work will arrive.',454)
    p.h(493,'When a few millionths of a second matter')
    p.body(522,'In one test with 24,561 batches waiting, a later delivery changed the answer. The lead for building was just 4.58 millionths of a second in one case. We then charged 33.4 millionths, based on the start of an ordinary run. Both jobs now favored waiting.',602,z=13.15)
    p.body(617,'That extra charge happened to remove the conflict at every whole batch count in each table. Tiny changes in the price of a build brought it back. A prediction that delicate needs a measurement before anyone relies on it.',680,z=13.1)
    p.caption(698,'What if every change carries the extra charge? The answer on page 28 is about half as much.',718)
    p.refs(('Timing assumptions',PROOF),('Ordinary launches',SNAP+'journal/device/results.json'),('Sensitivity check',SNAP+'journal/returns.py'))


def cuts(p):
    info=verify()
    p.start('IV    /    A tighter proof','How do we rule out every detour?')
    p.body(132,'We do not have to follow every possible trade. We can study a moment every successful path must pass through. Look at the instant when the printer holds pairs for exactly half the points.',206,z=14.55)
    p.sub(224,'A small illustration    /    A blue point means its pair is in the box')
    pos=[(153+76*cos(i*pi/5-pi/2),337+76*sin(i*pi/5-pi/2)) for i in range(10)]
    selected={0,1,2,8,9}
    edges=[(j,(j+1)%10) for j in range(10)]+[(0,4),(1,7),(2,6),(3,9),(5,8)]
    for a,b in edges:
        cross=(a in selected)!=(b in selected)
        p.rule(*pos[a],*pos[b],RED if cross else MUTED,1.7 if cross else 1)
    for i,(x,y) in enumerate(pos):
        p.dot(x,y,7,BLUE if i in selected else MUTED)
        if i not in selected:
            p.dot(x,y,5,PAPER)
    p.text(280,278,'Follow a red line',T,19,INK)
    p.body(303,'Its two ends disagree. A line has its own pair too. Whether we keep that pair or give it up, it must disagree with one end. That mismatch costs presses.',410,x=280,w=282,z=13.25)
    p.caption(444,'With 160 of 320 points selected, counting five-step walks forces at least 30 lines across the divide. If fewer than six cross on the outer ring, the total must be at least 62.',486)
    p.h(519,'A stronger guarantee for the very same order')
    p.body(546,f'Follow the ring in one direction. Each exit costs at least 28 and each entry at least 56. Equal counts give 42 on average, six above the 36 elsewhere. So we pay 30 × 36 + 6 × 6 = 1,116 or more. One press saved leaves at least {info["single_loss_min"]:,}.',614,z=13.2)
    p.body(632,f'Reduce the order by one copy on every line. Now the best box saves 480 presses. Counting at 136 selected points shows that every path to any saving loses at least {info["proportional_loss_min"]:,} presses on the way. The exact smallest loss remains open.',713,z=13.2,face=T)
    p.refs(('Full argument',CUT),('Check the counts',SNAP+'bridge/cut_bound.py'),('Small cases',SNAP+'tests/test_cut_bound.py'))
