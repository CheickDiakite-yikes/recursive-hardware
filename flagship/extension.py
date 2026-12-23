"""New sections of the full synthesis. Coordinates measured from the top of the page."""
import json
from pathlib import Path
from statistics import median

from .layout import (L, X, W, T, H, F, M, INK, PAPER, BLUE, TEAL, RED, MUTED,
                     LIGHT, SEA, ROSE, RULE, DEEP, GOLD, SKY, COOL, REPO)

REV = REPO + '/blob/6913ed631c85df82825accab3b6f693279d98490/'
J = REV + 'journal/'


def read(name):
    return json.loads(Path(name).read_bytes())


def loop(p):
    from math import cos, sin, pi
    p.start('I    /    The experiment', 'What did the machine actually design?')
    p.body(134,'We supplied a puzzle, a way to score answers and a limited set of possible rules. The processor had to find a rule. Could a circuit for that rule help it find a different one?',202,z=15)
    p.box(L,214,W,177,INK,3)
    p.label(60,240,'The simulated processor',SKY)
    p.label(332,240,'The Mac',GOLD)
    for x,lab,desc,col in [(60,'Choose a rule','Try every candidate.',SKY),(332,'Build and check','Turn the rule into wiring.',GOLD)]:
        p.text(x,275,lab,T,19,PAPER)
        p.text(x,298,desc,H,12.3,col)
    p.arrow(231,269,306,GOLD)
    p.rule(61,320,548,320,DEEP)
    p.text(60,347,'Try the next puzzle',F,12.6,SKY)
    p.text(332,347,'Run a new simulation',F,12.6,GOLD)
    p.rule(308,343,232,343,SKY,1.2)
    p.line([(237,339),(232,343),(237,347)],SKY,1.2)
    p.text(60,372,'The saved search lets us switch the shortcut off and run the same test again.',H,11.5,PAPER)
    p.h(434,'A puzzle small enough to check by hand')
    for i in range(8):
        a=i*pi/4-pi/2
        point=lambda t:(125+58*cos(t),538+58*sin(t))
        p.rule(*point(a),*point(a+pi/4),RULE,1.4)
    for i in range(8):
        a=i*pi/4-pi/2
        x,y=point(a)
        p.dot(x,y,12,BLUE if i in (7,0,1) else MUTED)
        p.dot(x,y,9,SKY if i in (0,1,3,6) else PAPER)
        p.text(x,y+3.5,str(int(i in (0,1,3,6))),F,10,INK,'center')
    p.text(125,536,'Eight lights',F,11.2,INK,'center')
    p.text(125,552,'in a ring',H,10.6,MUTED,'center')
    p.body(466,'A light can be off (0) or on (1). Look at the three outlined in blue, from left to right. They read 0, 1, 1. A rule uses this pattern to decide whether to flip the middle light’s state from the previous picture.',558,x=222,w=348,z=13.2)
    p.body(568,'At the very start that previous picture is all zeros. Rule 216 says to flip for 0, 1, 1. The middle light in the next picture will be on.',630,x=222,w=348,z=13.2)
    p.body(654,'Three lights can make eight patterns. Each pattern needs a yes or a no. That gives 2 × 2 × 2 × 2 × 2 × 2 × 2 × 2, or 256 possible rules. A rule number simply records those eight answers.',714,z=13.4,face=T)
    p.refs(('Check the light patterns',REV+'ring/rules/oracle.py'),('What counted as a useful rule',30))


def whole_job(p):
    p.start('III    /    A new experiment', 'Who finishes the whole job first?')
    p.body(130,'The earlier contest required a finished circuit. A person using a scanner might only want the work done. We changed the finish line. Each machine had to read the same forms and choose four rules. It could stop there.',210,z=14.4)
    p.sub(224,'What changed between the two experiments')
    p.table(247,[L,292,X],['Question','Earlier comparison','New comparison'],[
        ['Plans allowed','8','34'],
        ['Last obligation','Build the final circuit','Choose the fourth rule'],
        ['Can it stay programmable?','No','Yes'],
        ['Programming','Original routines','One program, tuned for each chip']],h=26,z=11.35,head=10.4)
    p.h(412,'We gave both machines a fresh stack of drawings')
    p.body(440,'The earlier Optical and Semeion lessons still determined which rules the processor chose. Between lessons, it read a different collection, Pen Digits. We drew 128 pen paths on grids and left out the answers. This tests speed alone. The rules still failed the accuracy test on page 10.',533,z=13.1)
    p.body(546,'Each of four rounds began with 32 drawings. The processor then scored every remaining rule on 128 labeled examples. At each break it could keep its machine, build in all the rules chosen so far, or load the programmable version. Software covered any missing rules. We priced 34 different schedules.',630,z=13.1)
    p.box(L,645,W,64,SEA,3)
    p.body(669,'We timed builds on a Mac. We allowed 25 million ticks per second and charged for each file transfer at 10 megabytes per second.',703,x=56,w=498,z=13.1,face=T,col=TEAL)
    p.refs(('Plan before timing',J+'PLAN.md'),('Inputs',J+'inputs/README.md'),('How we priced all 34',J+'compare.py'),('Short paper',REV+'output/pdf/when.pdf'))


def cost(p):
    p.start('III    /    A new experiment','Which machine is ready to use?')
    p.body(132,'If both machines had to be built, the simplest one won. If both were ready, the programmable one won. The same short job gave us both answers.',195,z=15.1)
    cases=read('journal/comparison.json')['cases']
    cost=cases['pen_optical']['scenarios']
    p.sub(215,'Projected seconds    /    Optical lessons, Pen Digits between lessons')
    for i,(lab,mode) in enumerate([('Build from scratch','cold'),('Both machines ready','ready')]):
        x=L+272*i
        p.text(x,246,lab,T,17,INK)
        for j,(path,name,col) in enumerate([('0000','Simple',BLUE),('PPPP','Programmable',TEAL),('0123','Rebuild each time',RED)]):
            y=276+j*48
            time=median(b['costs'][path]['total_s'] for b in cost[mode])
            p.text(x,y,name,F,11.6,col)
            p.text(x+253,y,f'{time:.3f} s',F,11.6,col,'right')
            p.box(x,y+7,253,7,'#E5ECEB')
            p.box(x,y+7,253*time/50,7,col)
    p.caption(424,'Each bar shows the whole job on a scale of 0 to 50 seconds. We show the middle of five estimates. The same plans won with Semeion lessons.',460)
    p.h(494,'The search saving was real and small')
    p.body(522,'Giving the machine its newest circuit saved 66,662 ticks on the next search compared with keeping the previous wiring. We saw that saving three times in a row, even on blank drawings. At 25 million ticks per second, that is 2.67 milliseconds each time.',595,z=13.1)
    p.body(607,'The programmable machine could score several rules together. Its full Optical job took 1,099,651 ticks. Rebuilding each time took 4,239,642 ticks even before adding the wait for the files.',665,z=13.1)
    p.caption(685,'These 390 simulation runs used a revised program and a separate timer for preparation. The earlier 76,800-tick saving on page 10 belongs to the original program.',715)
    p.refs(('Measured builds',J+'prices/README.md'),('Simulation traces',J+'device/README.md'),('All costs',J+'comparison.json'))


def volume(p):
    p.start('III    /    Work between searches','The same work, one lesson later')
    p.body(132,'Suppose a school needs another 100,000 batches of forms read before the next lesson can begin. Each batch holds 32 drawings. Could shifting that work by just one lesson change which machine to buy?',204,z=14.5)
    p.sub(226,'When reading stops during a build    /    Both machines start from scratch')
    bill=read('journal/comparison.json')['cases']['pen_optical']['scenarios']['cold'][0]['costs']
    paths=['0022','PPPP','0003']
    rows=[]
    for i,label in enumerate(['Build after lesson 2','Stay programmable','Build after lesson 3']):
        b=bill[paths[i]]
        rows.append([label]+[f"{b['total_s']+0.1*b['extra_us'][g]:.2f} s" for g in (1,2)])
    p.table(253,[L,402,X],['Three of the 34 plans','Work after 2','Work after 3'],rows,h=29,z=12.1,head=10.6)
    p.caption(387,'Projected seconds for the first set of Optical build times. The two build plans start with simple wiring. The fastest plan in each column beat all 33 alternatives in every timing group for both readers.',437)
    p.h(467,'What makes the third lesson different?')
    p.body(495,'After lesson two the new circuit needs 17,358 ticks per batch. The programmable machine needs 18,539. The saving pays for the build. After lesson three, the new circuit also reads faster, but its file took much longer to make. That extra wait cost it the race. Later circuits need not cost more.',569,z=13.3)
    p.body(587,'In this model the same total can favor opposite decisions about building early from 84,832 through 603,744 extra batches. We found those limits by comparing every plan. A second program moved both ends by three batches.',655,z=13.1)
    p.caption(677,'We split repeated batches across three breaks, requiring both readers and all five sets of prices to agree. The result is sensitive. In one set, saving the programmable machine 180 ticks per batch would reverse the first column’s winner.',720)
    p.refs(('Exact limits',J+'intervals.py'),('Second program',J+'longer/README.md'),('What changes the winner',J+'layout.md'))


def forecast(p):
    p.start('III    /    The next delivery','Should we build today?',dark=True)
    p.body(134,'The programmable machine is running. It has chosen its first rule. We have 50,000 extra batches now and 100,000 coming. Assume we can read through the entire build. We have yet to test this on a real device.',204,z=14.7)
    p.sub(222,'Only the delivery date changes    /    One switch allowed between lessons')
    for j,title in enumerate(['After lesson 1','After lesson 2','After lesson 3']):
        p.text(222+j*133,253,title,F,11.4,COOL,'center')
    rows=read('journal/lookahead/results.json')['tests']
    for i,(k,tag,action) in enumerate([('PP2P','Sooner',['Keep it','Build first two','Reload']),('P1P3','Later',['Build first','Reload','Build all three'])]):
        y=276+123*i
        p.text(56,y+27,tag,T,16,PAPER)
        for j,n in enumerate(rows[k]['q']):
            x=222+j*133
            for t in range(10):
                p.box(x-49+10*t,y+14,8,21,GOLD if n>t*10000 else DEEP,1)
            p.text(x,y+55,f'{n:,}',H,11,COOL,'center')
            p.text(x,y+78,action[j],F,12.1,SKY if j==0 else PAPER,'center')
        if i==0:
            p.rule(L,y+99,X,y+99,DEEP)
    p.caption(502,'Each gold mark stands for 10,000 extra batches. The labels show the fastest plan. A build includes all rules chosen so far. “Reload” brings back the programmable machine.',544)
    p.h(574,'The next rule is the one that matters')
    p.body(601,'A circuit for the first rule is quick today. Tomorrow it must handle the second rule in software while the Mac prepares a replacement. The programmable machine can use that second rule at once. When the next stack comes soon, it pays to keep that flexibility.',670,z=13.1)
    p.caption(682,'If the stack comes later, we have time to use the first circuit and switch back. Choosing wrongly now costs at least 1.68 seconds for the earlier delivery or 1.19 seconds for the later one at the recorded prices and full overlap.',720)
    p.refs(('All continuations',J+'lookahead/README.md'),('Try different prices',J+'MECHANISM.md'))


def challenge(p):
    p.start('III    /    Testing the explanation','What if we could switch twice?')
    p.body(131,'Our rule allowed only one change between lessons. Suppose we could bring the programmable machine back just while the Mac builds. Would we still need to know when the next stack was coming?',201,z=14.6)
    p.sub(224,'Cheapest action now    /    50,000 extra batches waiting')
    p.table(249,[L,397,X],['Conditions','Sooner delivery','Later delivery'],[
        ['Reading stops during a build','Keep it','Keep it'],
        ['Keep reading, one switch','Keep it','Build now'],
        ['Keep reading, allow a return','Build now','Build now']],h=31,z=11.9,head=10.4)
    p.caption(393,'“Keep it” means stay programmable for now. At the measured prices, the extra switch removes the conflict even after a file transfer and 8,193 loading ticks. Other costs of moving between machines remain unknown.',440)
    p.h(476,'Could one expensive build explain it all?')
    p.body(505,'Yes, in an earlier test. Both machines were ready. We put 17,000 extra batches after lesson two or after three. With reading during builds, only the second lesson paid for an upgrade. At the lower price both upgrades paid. At the higher price neither did.',578,z=13.1)
    p.body(594,'The two deliveries on page 20 still call for opposite actions even at equal prices. The proof allows each build to take 5 to 32 seconds, provided reading continues for 99.5% to 100% of the build. We chose that range after seeing the times.',665,z=13.1)
    p.caption(682,'No physical controller demonstrated that overlap. Before paying for a demand forecast, measure how long it takes to switch back. Next we ask what happens when even the programmable machine runs out of room.',717)
    p.refs(('Price test and proof',J+'MECHANISM.md'),('Switching model',J+'lookahead/check.py'),('Cost records',J+'prices/results.json'))

def barrier(p):
    p.start('IV    /    A concrete proof','A saving of one can cost at least 391')
    p.body(130,'Starting empty and buying the stamp that saves the most each time avoids the starting box on page 23. We changed the copy counts. Now that strategy fills all 1,440 places with whole words, however it breaks ties.',204,z=13.6)
    p.sub(226,'One order of 2,080 different words    /    Presses to print all copies')
    p.box(L,244,W,132,INK,3)
    for j,(label,value,col,caption) in enumerate([
        ('Starting box','1,791,999',PAPER,'Chosen by immediate savings'),
        ('Forced along the way','≥ 1,792,390',GOLD,'A lower bound on the peak'),
        ('Only cheaper box','1,791,998',SKY,'Every entry has changed')]):
        x=132+j*174
        p.text(x,273,label,F,11.1,col,'center')
        p.text(x,314,value,T,21.4,col,'center')
        p.text(x,347,caption,H,10.25,COOL,'center')
    p.h(409,'Where does the saving come from?')
    p.body(435,'We joined 320 points with 480 lines, three per point. Each has its own letter. A line J from A to B gives AAJJ, BBJJ and JJJJ. That makes 1,440 words. There are also 640 other words with fresh letters, each ordered 400 times.',503,z=13.05)
    p.body(516,'Replace the first 1,440 stamps with 800 pairs like AA and JJ. Each of the 767,999 copies now takes one extra press. The 640 places freed hold the other words. They save three presses per copy, or 768,000 in all. We come out one ahead.',584,z=13.05)
    p.body(599,'With one trade at a time we must pass through 160 point pairs. At that step, at least 14 connections have just one of their two stamps in the box. Each mismatch costs at least 28 presses. The loss is at least 14 × 28 − 1 = 391.',662,z=13.05,face=T)
    p.caption(680,'The network forces at least 12.8 mismatches by the bound in the proof. The 160 points touch 480 line ends. Each chosen line changes the mismatch count by zero or two in either direction, so it must be even. The exact peak is unknown. We allow no spare place.',719)
    p.refs(('Proof and weights',REV+'bridge/HARD.md'),('Network and certificate',REV+'bridge/hardened.json'),('Independent check',REPO+'/blob/082c3383175535d3e95d4baf9a1fdefc89941edd/flagship/certificate.py'))


def scope(p):
    p.start('V    /    Discussion','How far can we trust each result?')
    p.body(130,'We found three ways to draw too large a conclusion from a real saving. Each came to light when we changed what the experiment allowed.',191,z=15.0)
    rows=[
        ('The search','96 pairs of runs','In a separate handwriting test we stopped at 300,000 ticks. The leading rule got 89 practice answers right with the circuit on and 87 with it off. The programmable rival had finished at 286,470 ticks. We did not test the early choices on new drawings.'),
        ('The schedule','40 timed builds','We timed eight circuits five times each on one Mac. We counted program preparation, proof, building, transfers and restarts. We projected long jobs by repeating batches in memory. The bill omits queues, incoming data, energy and labor. A real machine might pause more often.'),
        ('The proof','One trade at a time','On page 24 we cut the order by one copy on a single line. Cut one on each of the 480 lines instead and the best box saves 480 presses. Every path to any saving still loses at least 145 first. Neither bound applies to chips in general.')]
    for j,(title,note,copy) in enumerate(rows):
        y=213+j*130
        p.rule(L,y,X,y,RULE)
        p.text(L,y+34,title,T,17.7,BLUE)
        p.text(L,y+55,note,F,10.5,MUTED)
        p.body(y+26,copy,y+119,x=202,w=368,z=12.6,lead=16.25)
    p.rule(L,602,X,602,RULE)
    p.body(633,'One extra place can help a small printer. In the larger family of examples, avoiding any temporary loss can require more space as the box grows. Test that cost against the price of changing several entries at once.',707,z=14,face=T)
    p.refs(('Deadline comparison',J+'deadline/README.md'),('What changed during review',J+'REVIEW.md'),('Proof of both bounds',REV+'bridge/HARD.md'))
