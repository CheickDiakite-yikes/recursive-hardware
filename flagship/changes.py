"""A model prediction, a fixed-input test and two ways to break the prediction."""
from pathlib import Path
import json

from .layout import (L, X, W, H, T, F, BLUE, TEAL, RED, INK, PAPER, GOLD, SKY,
                     RULE, DEEP, SEA, ROSE, MUTED, REPO)

SNAP = REPO+'/blob/792e13895e8db686ba9ebb9b4629ec3c281eca5f/'
J = SNAP+'journal/windows/'
RUNS = json.loads(Path('journal/windows/decision.json').read_bytes())['new']


def example(p):
    p.start('III    /    The same job three ways','Build now, wait, or build now after all?',dark=True)
    p.body(134,'A scanner has 50,000 batches to read now and 100,000 after each of the next two lessons. We know when all the work arrives. We change one thing. How often may the scanner borrow the programmable circuit while a new one is being built?',218,z=14.2)
    p.sub(246,'Best projected finish from each first choice    /    Seconds for the whole job')
    costs=RUNS['rows']['A3-1']['temporary']
    for x,t in [(L,'Temporary returns'),(296,'Wait now'),(426,'Build now'),(X,'Best first choice')]:
        p.text(x,278,t,F,11.8,SKY,'left' if x==L else 'right')
    for i,r in enumerate(costs):
        y=321+48*i
        p.rule(L,y-28,X,y-28,DEEP)
        p.text(L,y,('None','One','Two')[i],F,14,PAPER)
        best=int(r['margin']>0)
        for j,t in enumerate(r['ns']):
            p.text(296+130*j,y,f'{t/1e9:.3f}',T,18,GOLD if j==best else PAPER,'right')
        p.text(X,y,('Wait','Build')[best],F,14,GOLD,'right')
    p.h(470,'Why does the answer change twice?')
    p.body(500,'Without a return, the early builder skips the second build. One return makes that build worthwhile and saves 0.52 seconds. The side that waited uses its return during the third build and saves 3.61 seconds.',559,z=13.2)
    p.body(579,'The side that waited still has the programmable circuit at the second lesson. One return covers its only later need. The other side can use both returns. The second one saves it another 3.61 seconds. It finishes first again.',655,z=13.15)
    p.caption(677,'Each column gets its best legal plan. Neither column gets slower as the allowance grows. The figures use the first new set of drawings, the Optical lessons and the third set of build times.',716)
    p.refs(('Try all three choices',SNAP+'flagship/delivery.html'),('Schedules and proof',J+'README.md'),('All times',J+'decision.json'))


def measurements(p):
    p.start('III    /    A prediction on new drawings','Would different handwriting change it?')
    p.body(132,'Would the rules still take the same time on unfamiliar drawings? We saw the pattern on earlier drawings. Before timing any new ones, we wrote down a prediction. All 120 comparisons would favor building, waiting and building, in that order.',213,z=14.1)
    p.sub(240,'Where the 120 comparisons come from')
    for i,(v,t,u) in enumerate([('12','Sets of drawings','96 per set'),('2','Sets of lessons','Optical or Semeion'),('5','Lists of build times','Reused across sets')]):
        x=113+i*190
        p.text(x,298,v,T,36,BLUE,'center')
        p.text(x,326,t,F,12.1,INK,'center')
        p.text(x,345,u,H,11.3,MUTED,'center')
        if i<2:
            p.text(x+95,299,'×',T,27,TEAL,'center')
    p.rule(L,369,X,369,RULE)
    p.h(403,'What we measured')
    p.body(432,'We took the next 1,152 eligible Pen Digits drawings in file order. We ran 216 whole-processor simulations with the original program. Each machine read a batch of 32 drawings three times from memory. We checked its answers and timing. Both intervals matched in every run.',518,z=13.1)
    p.h(547,'What we calculated')
    p.body(575,'We used those times to price long jobs. In all 120 comparisons, the first decision changed twice. With the later stacks fixed, the pattern held across all comparisons from 43,757 through 69,256 batches now.',641,z=13.3)
    p.caption(663,'We reused prices and lessons. These comparisons share evidence. No scanner read the long queues. The drawings had no labels, so this test tells us nothing about accuracy. The rules still fail the earlier accuracy test.',717)
    p.refs(('Plan before timing',J+'PLAN.md'),('Input selection',J+'results.json'),('Replay the runs',J+'study.py'),('Two calculations',J+'decision.py'))


def challenge(p):
    p.start('III    /    Trying to break the result','Which changes count?')
    p.body(132,'A machine can load the programmable circuit and keep it for the next lesson. It can also borrow it just during a build. We paid for both kinds of changes. So far, only the second kind used up the allowance.',210,z=14.1)
    p.sub(228,'Now limit every change    /    Same work and recorded prices as on page 25')
    for i in range(5):
        x=L+107*i
        c=TEAL if i==4 else BLUE
        p.text(x+49,268,str(i+1),T,22,c,'center')
        p.box(x,282,98,42,SEA if i==4 else '#E7EEFB',3)
        p.text(x+49,309,'Build' if i==4 else 'Wait',F,15,c,'center')
    p.caption(352,'Each number caps the total changes for the job. Across all 20 earlier and 120 new comparisons, the best first action changed only once. The double reversal depends on which resource is scarce.',396)
    p.h(432,'We also found a drawing set that broke the pattern')
    p.body(462,'We went back to limiting temporary returns. We gave all three builds the same price, from 5 to 32 seconds, and let reading continue for 99.5% to 100% of that time. The pattern held throughout for 23 of 24 combinations of drawings and lessons.',546,z=13.2)
    p.box(L,552,W,93,ROSE,3)
    p.text(L+14,582,'Set 8, Optical lessons',T,17,RED)
    p.body(606,'At 5 seconds and 99.5% overlap, waiting won by 24.36 milliseconds even with no temporary return. The three decisions became wait, wait, build.',640,z=12.6,x=L+14,w=W-28)
    p.caption(662,'With Semeion lessons the same set kept the pattern by as little as 71.76 millionths of a second. We checked each change of slope. A separate test varied each price and shifted the deliveries. Only 22 of 24 kept the pattern. Both tests were exploratory.',719)
    p.refs(('Earlier work on limits','https://proceedings.mlr.press/v75/altschuler18a/altschuler18a.pdf#page=3'),('All changes',J+'decision.json'),('Price ranges',J+'BOX.md'),('Exact checks',J+'pressure.py'),('Failures',J+'pressure.json'))


def overlap(p):
    p.start('III    /    A prediction to test on a device','Two delays use up the same saving')
    p.body(131,'A scanner may have to pause while the computer builds its next circuit. It also takes time to change circuits. Can a machine afford both delays? We tried a pause and a charge that each looked safe on its own.',205,z=14.2)
    p.sub(228,'50,000 batches now    /    Both returns allowed    /    New drawings')
    p.caption(251,'We looked for the later deliveries and reading times least favorable to building now. We added the same charge to every change, on top of transfer and memory costs. All times below are projections.',299)
    result=json.loads(Path('journal/windows/joint.json').read_bytes())['new']['rows']
    p.table(316,[L,314,439,X],['Reading during first build','Extra per change','Best first choice','Lead in ms'],[
        [str(result[i]['percent'])+'%',str(fee)+' ms','Build' if m>0 else 'Wait',f'{abs(m)/1e6:,.2f}']
        for i,fee in [(0,0),(0,200),(3,0),(3,200)]
        for m in [result[i]['with_200ms_ns' if fee else 'margin_ns']]],h=27,z=11.8,head=10.2,hot=3)
    p.h(471,'Where did the lead go?')
    p.body(501,'Take set 10, Optical lessons and the third set of prices. Send no extra work after lesson two, then 850,000 batches after lesson three. Let reading continue through the last build. Losing 5% of the first build leaves a lead of 368.96 milliseconds.',577,z=13.1)
    p.body(588,'The early builder must make two extra circuit changes. Two charges of 200 milliseconds use up that lead and put waiting ahead by 31.04 milliseconds. A board test has to measure both delays together.',650,z=13.15,face=T,col=TEAL)
    p.caption(670,'With uninterrupted reading, the first tie is at 599.33 milliseconds per change on the earlier tables and 586.44 milliseconds on the new inputs. With no extra charge, the earlier tables require about 92.535% of the first build for reading. Each limit assumes the other delay is zero.',721)
    p.refs(('Joint proof',J+'JOINT.md'),('All four cases',J+'joint.json'),('Partial overlap',J+'PARTIAL.md'),('Price checks',J+'pressure.json'))
