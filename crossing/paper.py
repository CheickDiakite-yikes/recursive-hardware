"""Illustrated companion note. Built from saved observations, with live links to proofs."""
from pathlib import Path
import json
from fractions import Fraction as F
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from .demo import payload
from .odds import line

P='Times-Roman'
I='Times-Italic'
H='Helvetica'
B='Helvetica-Bold'
INK='#173332'
G='#006357'
R='#A23C1C'
PALE='#E3EDE4'
LINE='#B8C7BC'
BASE='#FCFAF3'
M='#405D56'
URL='https://github.com/CheickDiakite-yikes/recursive-hardware'
ROOT=URL+'/tree/main/crossing'
out=Path('output/pdf/sixteen.pdf')
out.parent.mkdir(exist_ok=True,parents=True)
c=Canvas(str(out),pagesize=(612,792),invariant=1)
c.setTitle('One stamp comes home | The sixteenth batch')
c.setAuthor('Recursive hardware research project')
read=lambda name:json.loads(Path('crossing',name+'.json').read_text())
D=payload()
A=read('all_paths')
C=read('cycles')
T=read('presses')['panels']
rows=A['graph']['choices']
risk=next(r for r in A['risk'] if r['n']==16)

def text(x,y,s,size=11,font=H,col=INK,align='left',link=None):
    s=str(s)
    w=c.stringWidth(s,font,size)
    if align=='right':x-=w
    if align=='center':x-=w/2
    if x<30 or x+w>582 or y<24 or y>768:raise ValueError((x,y,s))
    c.setFont(font,size);c.setFillColor(HexColor(col));c.drawString(x,y,s)
    if link:c.linkURL(link,(x,y-2,x+w,y+size),relative=0,thickness=0)

def box(x,y,w,h,col):
    c.setFillColor(HexColor(col));c.rect(x,y,w,h,fill=1,stroke=0)

def para(y,s,size=14,width=510,x=51,leading=None,font=P,col=INK):
    lead=leading or size*1.28
    for ln in simpleSplit(s,font,size,width):
        text(x,y,ln,size,font,col)
        y-=lead
    return y

def heading(y,s):text(51,y,s,11,B,G)

def page(no,slug,title,size=35):
    box(0,0,612,792,BASE)
    text(51,747,'THE SIXTEENTH BATCH     /     '+slug,9.3,B,G)
    text(561,747,'21 DEC 2026',9.3,H,M,'right')
    box(51,735,510,.7,LINE)
    text(51,685,title,size,P)
    box(51,53,510,.7,LINE)
    text(51,35,'Exploratory research     /     Independent review pending',9,H,M)
    text(486,35,'Evidence and code',9,B,G,'right',ROOT)
    text(561,35,f'{no}    /    5',9,B,INK,'right')

def table(y,titles,lines,cols,step=25):
    for i,row in enumerate([titles]+lines):
        if not i:box(51,y-7,510,step,PALE)
        else:box(51,y-8,510,.5,LINE)
        for j,(x,t) in enumerate(zip(cols,row,strict=True)):
            text(x,y,t,10.2 if not i else 11.2,B if not i or j==0 else H,
                 G if not i else INK,'right' if j>0 else 'left')
        y-=step
    return y

def end(y):
    if y<57:raise ValueError(('bottom',y))
    c.showPage()

page(1,'A DECISION','One stamp comes home.',43)
y=para(647,'On the sixteenth batch the machine put back a stamp it had taken out. The order had not changed. The printer had learned nothing new. The next stack of cards would take three more presses.',18,leading=22)
y=para(y-10,'Over many orders, that trade saves work.',17,font=I,col=G)
heading(523,'HOW MANY OF THE ORIGINAL SIXTEEN STAMPS ARE MISSING?')
for k,(idx,left) in enumerate([(4,51),(16,318)]):
    v=D['rows'][idx]['path']
    text(left,492,['60.3% chance of a long order','60.5% chance of a long order'][k],12,B)
    box(left,365,242,.7,LINE)
    for i,(d,g,t,cost) in enumerate(v):
        x=left+15.2*i
        height=max(1,d*6.5)
        box(x,365,12.3,height,R if i and d<v[i-1][0] else G)
        if i in (0,7,11,14,15):text(x+6,371+height,d,9,B,INK,'center')
        if i in (0,3,7,11,15):text(x+6,349,i+1,9,H,M,'center')
    text(left,327,'Batch number',9.5,H,M)
    text(left+242,327,str(v[-1][0])+' missing',11,B,G,'right')
y=para(290,'The printer has room for sixteen stamps and can trade one before each batch. An order will last sixteen batches or eighty-eight. Only on batch seventeen will the printer know which. After it ends, the old work returns. The original box must be ready by the end of that work.',15)
y=para(y-11,'Two solvers agree. A tiny change in the forecast changes the best plan by nine places. The price of ignoring that change is small. At 60.5%, forbidding a turn back adds just 0.605 expected presses.',15)
y=para(y-11,'On a simulated processor the program learned when to trade. A permanent circuit that could do every job still ran faster on all 32 test streams.',15,font=I,col=G)
end(y)

page(2,'THE COUNT','The price of the last trade')
y=para(648,'Every batch has 136 cards. A card bears four letters. A basic press prints one letter. A stamp can print a whole word or any consecutive piece of it. A trade costs one extra press. The machine may change how it prints any card after every trade.')
y=para(y-6,'Sixteen words join one of AB, CD, EF, GH to one of IJ, KL, MN, OP. Eight more use fresh letters. The old work needs seven copies of each joined word and three of each extra. The new work needs six and five. The box starts with all sixteen joined words.')
heading(486,'A CHOICE BEFORE THE ORDER REVEALS ITS LENGTH')
table(454,['Plan at batch 16','Short order','Long order','Last two batches'],[
    [str(r['distance'])+' originals out',f"{r['cost'][0]:,}",f"{r['cost'][1]:,}",
     ' to '.join(str(v) for v in r['endings'][0][2:])] for r in [rows[i] for i in (4,16,17)]],[59,312,418,552])
y=para(341,'Totals start with the new work and include 24 batches of old work at the end. The last column gives printing alone at batches 15 and 16.',11.7,font=I,col=M)
y=para(y-10,'Compare the first two rows. Leaving thirteen originals out costs 363 more if the order is short and saves 238 if it is long. If p is the chance of a long order, the extra cost is 363 - 601p. The rows tie at p = 363/601, about 60.399%.')
y=para(y-7,'Other arrangements could have beaten both. We checked the entire choice set. Just below the tie, four is best. Just above it, thirteen is best. At the tie both are optimal. Between 363/601 and 38/55, every optimal plan restores an original on batch sixteen and makes that batch more expensive to print.')
y=para(y-7,'We let the printer finish with any box. The same twenty trade-offs survived. We then took away the 24 batches of returning work. The need to turn back disappeared. The printer was preparing for the work ahead.',14,font=I,col=G)
end(y)

page(3,'LEARNING','What the old order told us')
y=para(648,'A shop has seen a pattern. After 28 batches of old work the next order usually runs long. After 36 it usually ends early. Across town the rule runs the other way. Both shops see long orders equally often.')
y=para(y-7,'We put that pattern there. The two old orders are equally likely. The chance of a long new order is 90% in one case and 10% in the other. The machine counts long orders in sixteen examples of each kind, adds one example of each outcome and uses that estimate to choose a plan. The rule stays fixed during each test.')
heading(474,'EXPECTED PRESSES FOR AN ENTIRE CYCLE OF ORDERS')
def amount(v):return f'{float(F(v)):,.2f}'
table(442,['Information available','Cost','Difference from blind'],[
    [label,amount(v),f"{float(F(v)-F(A['blind'])):+,.2f}"] for label,v in [
    ('Knows the exact future',A['future']),('Knows the true odds',A['informed']),
    ('Learns from earlier orders',risk['matched']),('Best rule blind to the old order',A['blind']),
    ('Trains with an uninformative clue',risk['null']),('Clue reverses after training',risk['reversal'])]],
    [59,393,552],24)
y=para(260,'The blind rule knows both possible durations, their true overall odds and the current job. It may use any legal plan. The averages include every possible training count, weighted by its exact probability. The uninformative case uses even odds in training and testing.',12.5,font=I,col=M)
y=para(y-7,'The clue was worth about 133 presses when the clue held. A reversal cost about 236. Each figure compares with the best blind rule. Even a fixed box chosen with hindsight for each cycle costs more here, averaging 24,945.6 or 24,958.4 presses across the two shops.')
y=para(y-7,'This is an example of learning when to act. We supplied the clue to watch, the possible durations and the library of plans. The simulated guest counted observations, selected a plan and carried out the trades.',14,font=I,col=G)
end(y)

page(4,'HARDWARE','A faster way to decide')
y=para(648,'In a separate experiment we gave a simulated processor 32 streams of changing work. The processor learned how likely the work was to change from 32 earlier streams. It could move either way on one supplied route, or wait. Only the current job and the length of the present run, capped at eight, informed the forecast.')
y=para(y-7,'By the printer’s measure, learning saved 1.89% on average against the best unchanged sixteen-stamp box chosen after seeing each whole stream. The learner won 30 times. Shuffle the same work and it lost 1.59% on average. Reading a table, making a decision and writing a new stamp also take time.')
heading(466,'SIMULATED PROCESSOR CYCLES ACROSS ALL 32 STREAMS')
def hardware(key):
    d=C[key]
    v=d['totals']
    endpoint=sum(min(r[key]['private'],r[key]['shared']) for r in C['rows'])
    if endpoint-v['learned']!=d['comparisons']['endpoints']['aggregate']:raise ValueError('wrong sign')
    return [f'{x:,}' for x in [endpoint,v['learned'],v['rom']]]
slow,fast=hardware('live'),hardware('fast')
table(433,['Method','First implementation','Hand-tuned dispatch'],[
    [s,x,y] for s,x,y in zip(['Better fixed endpoint per stream','Learned controller','Permanent 24-job circuit'],slow,fast)],
    [59,388,552])
y=para(315,'The first version lost to the better fixed endpoint all 32 times. We compiled the same decisions into a small machine with two exits at each state. The fixed programs also got tuned assembly. The learner now won 27 times. The average paired saving was 0.38% before training. Both versions did the same sequence of custom operations.')
y=para(y-6,'The tuned learner saved 558,021 cycles in total against those endpoints. Training took 21,617,437. Following the current job immediately, with no learning, finished just 2,024 cycles behind the learner in aggregate. We saw no convincing advantage for prediction on these streams.')
y=para(y-6,'The decisive comparison was a circuit built once for all 24 jobs. It fit in fewer logic cells and won every stream. The tuned learner used 14.10% more cycles on average. This test has yet to show an advantage over the strongest one-shot design we tried.',14,font=I,col=G)
end(y)

page(5,'METHODS AND LIMITS','What another reader can check',32)
heading(648,'THE TWO POSSIBLE FUTURES')
y=para(626,'Before batch 17, either duration demands the same observations. For each possible box at batch 16 we priced the cheapest way to reach it and the cheapest way to finish each future. Choosing the least expensive probability-weighted total gives the best rule. Randomly mixing rules cannot improve on the cheapest one.',13.5)
y=para(y-5,'Two solvers agreed on 20 cost pairs where improving one future hurts the other. One used 21,149 classes of boxes. The other kept 41,630 classes and checked for shared sets of fifteen stamps. Both agreed on all final trade costs and distances. One solver also ran the two controls on page 2.',13.5)
heading(478,'WHAT RAN WHERE')
y=para(456,'A Mac computed the full plan library. In six paired trials the simulated PicoRV32 read constructed histories and carried out the chosen plan. At 60.5%, both futures shared 9,978 identical custom operations through batch 16. We used 604 long orders in 998 examples to demonstrate that precise forecast. The probability study on page 3 used sixteen examples per clue.',13.5)
y=para(y-6,'In the speed test, each of 384 decisions covered four batches. Both cores met 25 MHz in three FPGA placement estimates. The jobs are synthetic. We have yet to time a physical chip or demonstrate successive gains in hardware discovery.',13.5)
heading(300,'WHAT WAS ALREADY KNOWN')
y=para(278,'Finite-horizon decision theory explains the straight-line comparisons. Learning to accept temporary losses and changing processor instructions at runtime both have precedents. The claim for review is narrower. In this printing problem, a range of forecasts forces a costly return before the first new observation.',13.5)
refs=[
('Smallwood and Sondik (1973)     Finite-horizon decisions under partial observation','https://doi.org/10.1287/opre.21.5.1071'),
('Arik, Toga and Atalay (2025)     Learning when to accept a proposed move','https://doi.org/10.1007/s44196-025-00924-2'),
('Huynh and Mitra (2009)     Runtime reconfiguration of custom instructions','https://www.comp.nus.edu.sg/~tulika/date09.pdf'),
('Lim et al. (2025)     Partition cover and optimal printing of strings','https://arxiv.org/abs/2501.06246')]
for i,(s,link) in enumerate(refs):text(51,201-16*i,s,10,H,G,link=link)
text(51,124,'Reproduce with make crossing-audit. The repository includes the evidence and technical appendix.',10,B,INK,link=ROOT)
y=para(101,'Codex assisted with the design, proofs, experiments, analysis and writing. The implementations share a project and assumptions. External replication, review and evidence on real workloads remain open.',11.7,font=I,col=M)
end(y)
c.save()
