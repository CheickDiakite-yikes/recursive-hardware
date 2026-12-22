"""Illustrated study of Pulse II. All figures are vector drawings of archived data."""
import json
from pathlib import Path
from tools.record import require, sha
from pulse import data_model
from .run import dataset
from . import oracle
from .press import (Press, R,T,I,H,F,M, L,W,X,ink,dim,jade,rust,paper,white,line,
                    pale,peach,mint,gold,soft,darkline,blue,gray,width)
from .probes import WORDS, table

ROOT = Path('edgepulse')
OUT = Path('output/pdf/pulse-ii.pdf')
OUT.parent.mkdir(exist_ok=True, parents=True)
repo = 'https://github.com/CheickDiakite-yikes/recursive-hardware'
src = repo+'/blob/main/edgepulse/'
demo = repo+'/raw/refs/heads/main/edgepulse/lab.html'
wilson = 'https://ufdcimages.uflib.ufl.edu/UF/E0/05/59/87/00001/Wilson_D.pdf#page=67'


def read(k):
    return json.loads((ROOT/(k+'.json')).read_bytes())


base,comp,rep,ticks,terminal,horizon = map(read,(
    'results','comparison','repeat','ticks','terminal','horizon'))
for sources in [comp['digests'],ticks['inputs'],horizon['inputs'],{'terminal.zip':terminal['archive']}]:
    require(all(sha(ROOT/k)==v for k,v in sources.items()),'evidence changed')
a,b,z = cases = ('optical','semeion','zero')
labels = ('Optical Digits','Semeion','Empty grids')
dats,fees = base['data'],comp['data']
prices = {k:v['schedules'][0] for k,v in terminal['data'].items()}
quality = {k:dats[k]['quality']['stages'] for k in (a,b)}
times = ticks['programs']
drawing,answer = dataset(a)[1][0][0]
eight = data_model.model()[8]
miss = drawing^eight
require(answer == 8 and miss.bit_count()==7 and oracle.layer(miss,2)==5,'first drawing')
p=Press(OUT)
text,para,box,dot,rule,tag,link = p.text,p.para,p.box,p.dot,p.rule,p.label,p.link


def num(n):
    return f'{n:,}'


def hdr(y,s):
    text(L,y,s,T,19,ink,limit=W)


def note(y,s,end=732):
    para(y,s,end,z=11.3,f=H,col=dim,lead=15.1)


def arrow(x,y,u,col=dim):
    rule(x,y,u,y,col,1.3)
    for k in (-1,1):
        rule(u-5,y+k*4,u,y,col,1.3)


def slug(i):
    return ['G'+str(i)]


def layers(k):
    return [(x^y).bit_length()-1 for x,y in zip(dats[k]['history'],dats[k]['history'][1:])]


scores=sorted(((drawing^ref).bit_count()+oracle.layer(drawing^ref,2),digit)
              for digit,ref in enumerate(data_model.model()))
require(scores[:2]==[(12,8),(16,5)],'closest digits after pattern 2')

# 01. The first design drawing from each collection, with the cost of the full run.
p.page('Research report    /    Computer hardware','Building only the final circuit saved time',cover=True)
text(L,117,'Building only the final',T,46,paper,limit=W)
text(L,173,'circuit saved time',I,50,mint,limit=W)
tag(L,216,'Seconds saved by building once instead of after each of four choices',soft)
rule(L,228,X,228,darkline)
for j,k in enumerate((a,b)):
    x=44+272*j
    bits,truth=dataset(k)[1][0][0]
    color=mint if not j else gold
    p.grid(x,251,88,bits,color,darkline,.12,.10)
    tag(x+102,265,labels[j],color)
    text(x+102,303,f"{prices[k]['lead_s']:.2f} s",T,31,paper)
    text(x+102,332,f'Handwritten {truth}',H,10.5,soft)
rule(306,251,306,339,darkline)
para(406,'The first drawing Pulse used to test a new rule was an eight. Pulse is a simulated processor. We asked it to find better ways to read handwriting. After each choice, we built a computer model of the circuit it chose.',483,z=15.7,lead=21)
para(511,'Each of the first three circuits saved about three milliseconds on the next search. Building it took seconds. Could we wait until the final choice to build a circuit?',563,z=14.4,lead=19.5)
rule(L,581,X,581,ink)
tag(L,603,'What happened when we waited')
para(628,'On each collection, a programmable processor chose the same four rules in the same order. It changed a setting after each choice. By building only its final design, we got to the same circuit sooner. Both approaches made exactly the same mistakes.',689,z=13.3,lead=17.5)
text(L,710,'Estimates after startup combine build times on a Mac with simulated processor time.',H,10.8,dim)
link(L,732,'How Pulse works',2)
link(172,732,'Try the experiment',demo)
link(326,732,'Inspect the methods',9)
link(480,732,'Sources',15)

# 02. A real worked example. Paired dots below are the actual row-one/five mismatch bits.
p.page('01    /    A decision','How Pulse reads an eight')
para(132,'Picture a sheet of squared paper, eight squares across and eight down. Pulse keeps ten reference pictures, one for each digit. It compares the drawing with each picture and counts the squares where they differ. The closest match wins.',197,z=14.7)
for j,(bits,col,label) in enumerate([(drawing,ink,'The drawing'),(eight,jade,'The reference 8'),(miss,rust,'Seven differences')]):
    x=53+181*j
    p.grid(x,218,139,bits,col,gray,.085)
    text(x+69.5,381,label,F,11.2,col,'center')
    if j<2:
        arrow(x+147,287,x+173)
hdr(431,'One more way to tell two digits apart')
para(458,'A missing stroke can change several squares at once. Could looking at pairs help? We gave Pulse eight rules for pairing squares. Each pattern adds one point for every pair in which exactly one square differs from the reference.',514)
box(L,525,W,118,pale)
for i in range(8):
    x=68+31*i
    dst=68+31*(i^2)
    p.curve(x,557,dst,612,jade if i!=5 else rust,1.3 if i!=5 else 2.7)
for i in range(8):
    x=68+31*i
    for y,index in ((557,i),(612,i+32)):
        bit=(miss>>index)&1
        dot(x,y,9.5,rust if bit else white)
        text(x,y+3.5,str(bit),F,10.5,white if bit else ink,'center')
tag(317,549,'Rows 1 and 5 in pattern 2')
para(570,'A 1 marks a difference. The orange line joins a 1 to a 0, so that pair adds one point. Two matching ends add nothing.',628,x=317,w=236,z=11.9,lead=15.4)
para(677,'Across all 32 pairs, pattern 2 adds five points to the seven differences. That gives the eight a score of 12. Its closest rival, the five, scores 16. The lowest score wins, so Pulse still reads this drawing as an eight.',729,z=13)

# 03. Keep the same scale in both halves. Every mark is one correct design answer.
p.page('02    /    The search','One correct answer separated the top two')
para(133,'In the first round, Pulse tried all eight patterns on 128 examples from Optical Digits. Pattern 2 got 91 right. Pattern 3 got 90. What if none of the patterns could help? We replaced every drawing and reference picture with an empty grid.',194,z=14)
box(L,205,W,250,ink)
for j,k in enumerate((a,z)):
    left=65+263*j
    tag(left,232,['Optical Digits','Empty grids'][j],mint if j==0 else gold)
    for idx,hits in dats[k]['stages'][0]['scores']:
        y=255+22*idx
        text(left,y+3.5,'P'+str(idx),F,10.5,paper)
        box(left+26,y-4.5,154,9,darkline)
        col=gold if j==1 else (mint if idx==2 else '#9EBCBD')
        box(left+26,y-4.5,154*hits/128,9,col)
        text(left+211,y+3.5,hits,F,10.8,col,'right')
    text(left,437,['Pattern 2 wins, 91 to 90.','Eight perfect scores.'][j],F,11,paper)
rule(305,225,305,437,darkline)
para(489,'We set every correct answer to zero. With all ten digits tied, Pulse always guessed the lowest digit, zero. All eight patterns got perfect scores. Pulse broke the tie by choosing the lowest unused pattern number.',545)
tag(L,579,'The four choices, in order')
for j,case in enumerate(cases):
    y=606+30*j
    text(L,y,labels[j],F,11.6)
    for i,k in enumerate(layers(case)):
        u=232+i*100
        if i<3:
            arrow(u+24,y-4,u+76,dim)
        dot(u,y-4,12,jade if j<2 else rust)
        text(u,y,k,F,11.7,white,'center')
note(699,'P2 means pattern 2. Semeion is a second handwriting collection. In each new round Pulse kept the patterns it had chosen and tried adding one more.',732)

# 04. At each boundary the time difference is known from both instruction streams.
p.page('03    /    The timing test','Why the search got faster')
para(131,'After each of the first three choices we asked how long the next search took. We ran it twice. The new circuit scored the latest pattern directly. The previous circuit needed extra instructions to do that work.',191,z=14.4)
tag(L,222,'Clock ticks saved during one search')
def xcmp(n):
    return 98+353*n/1280
def ycmp(n):
    return 448-n*189/80000
for mark in [0,20000,40000,60000,80000]:
    y=ycmp(mark)
    rule(98,y,451,y)
    text(87,y+3.4,num(mark),H,10,dim,'right')
for i in [0,320,640,960,1280]:
    text(xcmp(i),466,num(i),H,10.2,dim,'center')
for name,color in [('original',jade),('paired',rust)]:
    info=times[name]
    diff=info['saving']
    require(info['step']*1280==diff==info['last_gap']+info['tail'] and not info['first_gap'],'alignment')
    end=ycmp(diff)
    rule(98,448,451,end,color,2.8)
    for n in [320,640,960,1280]:
        y=ycmp(n*info['step'])
        if name=='original':
            dot(xcmp(n),y,4.1,color)
        else:
            box(xcmp(n)-3.6,y-3.6,7.2,7.2,color)
    text(465,end-3,num(diff),T,18,color)
    text(465,end+13,'Original program' if name=='original' else 'Revised program',H,10.4,color)
text(274,487,'Drawing and reference comparisons completed',H,10.6,dim,'center')
hdr(530,'What a tick tells us')
para(556,'A tick is one beat of the simulated clock. Pulse compared 128 drawings with ten reference pictures each. In the original program, the latest circuit saved exactly 60 ticks at every comparison. That adds up to 76,800 ticks, just over three milliseconds.',620)
para(651,'Rewriting a few lines of the program cut the saving to 39 ticks each time. Both results held even when we erased every digit. Skipping a calculation made the search faster whether or not Pulse chose a useful pattern.',714)
link(L,732,'How we checked the timing',9)

# 05. Identical destinations and relative prices. Time bars start at zero.
p.page('04    /    The comparison','Two routes to the same circuit')
para(132,'Pulse chose the patterns inside a simulation. A Mac built and checked each new circuit. Could we leave the wiring alone while Pulse was still choosing?',187,z=14.5)
box(L,197,W,169,pale)
tag(60,220,'Optical Digits    /    Pattern chosen in each round')
for row,(desc,color) in enumerate([('Build each time',rust),('Build at the end',jade)]):
    y=254+53*row
    text(60,y+4,desc,F,11.4,color)
    rule(190,y,464,y,color,1.1)
    for j,k in enumerate(layers(a)):
        x=200+j*72
        if not row or j==3:
            for t in [-9,0,9]:
                rule(x+t,y-17,x+t,y+17,color,1.7)
            box(x-13,y-13,26,26,color,2)
            text(x,y+4,k,F,12,white,'center')
        else:
            dot(x,y,12,white)
            text(x,y+4,k,F,12,color,'center')
    p.curve(464,y,490,280,color,1.5,True)
box(490,252,61,56,ink,3)
text(520.5,275,'Same',F,11,white,'center')
text(520.5,290,'circuit',F,11,white,'center')
text(60,348,'Square = build a processor       Circle = change a setting on the existing processor',H,10.6,dim)
para(399,'The programmable processor had room for all eight patterns. It chose the same four in the same order and switched them on as needed. When the Mac built that final design, the two files for configuring the chip matched byte for byte.',462)
tag(L,494,'Time to reach the final circuit    /    seconds after startup')
for j,k in enumerate((a,b)):
    y=530+67*j
    text(L,y,labels[j],F,11.4)
    for index,(key,title,color) in enumerate([('repeated_s','Four builds',rust),('once_s','One build',jade)]):
        val=prices[k][key]
        yy=y-5+21*index
        text(151,yy+4,title,H,10.7,dim)
        box(218,yy-5,277*val/90,10,color)
        text(X,yy+4,f'{val:.2f} s',F,11.5,color,'right')
para(661,'Suppose another million drawings arrive. Both machines now have the same circuit and program. That work takes the same time on each. On Optical, the machine we rebuilt four times stays 36.34 seconds behind.',716,z=14.2,f=T)
link(L,733,'What we counted',11)

# 06. Exhaustive change categories and the first example of each in original file order.
p.page('05    /    Accuracy','Pulse fixed 44 mistakes and made 42 new ones')
q0,q4=[quality[a][i]['test'] for i in (0,4)]
sets=[[],[],[]]
for idx,((bits,truth),first,last) in enumerate(zip(data_model.test(),map(int,q0['predictions']),
                                               map(int,q4['predictions']),strict=True),1):
    if first!=last:
        sets[0 if truth==last else 1 if truth==first else 2].append((idx,bits,truth,first,last))
require(list(map(len,sets))==[44,42,40],'Optical prediction changes')
para(132,'Pulse read 1,395 of the 1,797 Optical test drawings correctly at the start. At the end it read 1,397 correctly. That small gain hides 126 changed answers.',191,z=14.7)
tag(L,211,'Every changed answer    /    One mark per drawing')
for j,(items,col,meaning) in enumerate(zip(sets,[jade,rust,blue],['Mistakes fixed','New mistakes','Still wrong'],strict=True)):
    x=42+181*j
    text(x,258,len(items),T,31,col)
    text(x,278,meaning,F,11.4,col)
    for i in range(len(items)):
        dot(x+5+13.7*(i%11),300+14*(i//11),4.4,col)
    ix,bits,truth,first,last=items[0]
    p.grid(x,374,74,bits,ink,gray,.075)
    text(x+84,389,f'Digit {truth}',F,11.3)
    text(x+84,410,f'First    {first}',H,10.7)
    text(x+84,428,f'Last    {last}',F,10.7,col)
    text(x,470,'Test drawing '+num(ix),H,10.4,dim)
note(500,'We show the first drawing in each group, in the order they appear in the test file. In the third group, Pulse traded one wrong guess for another.',542)
rule(L,551,X,551)
hdr(584,'Would we use the new rules?')
para(611,'We would keep the original rule. In a separate set of 152 Optical drawings, Pulse went from 128 correct to 127. On Semeion it fell from 230 correct to 216 out of 312. We had required improvement on all three tests.',676)
para(697,'Both ways of building the circuit gave the same answers, including the same mistakes.',730,z=12.9,f=T)

# 07. Show the advantage over staying programmable on a signed scale.
p.page('06    /    Payback','Would we ever need a custom circuit?')
para(131,'What if we kept the programmable processor? It finished all four Optical rounds in 44.33 milliseconds. The custom circuit took longer to build, but it saved 0.186 milliseconds per 128 drawings with the fastest programs we tried.',192,z=14.2)
h=horizon['data'][a]
def batch_x(v):
    return 95+343*v/700000
def batch_y(v):
    return 363-v*1.22

tag(L,224,'Optical Digits    /    Seconds saved against staying programmable')
for mark in (-80,-40,0,40,80):
    y=batch_y(mark)
    rule(95,y,438,y,ink if mark==0 else line,1.2 if mark==0 else .65)
    text(84,y+3,f'{mark:+d}' if mark else '0',F if not mark else H,10,dim,'right')
for count in (0,200000,400000,600000):
    x=batch_x(count)
    rule(x,483,x,488,dim)
    text(x,503,f'{count//1000}k' if count else '0',H,10.4,dim,'center')
for key,col,nm in [('once',jade,'Build once'),('repeated',rust,'Build four times')]:
    v=h['vs_fixed'][key]
    start=-v['extra_setup_s']
    end=start+700000*h['savings_s']
    rule(95,batch_y(start),438,batch_y(end),col,2.5)
    dot(438,batch_y(end),3.5,col)
    text(448,batch_y(end)+4,nm,F,10.9,col)
    x=batch_x(v['batches'])
    dot(x,363,5.1,col)
    text(x+(-8 if key=='once' else 8),349 if key=='once' else 383,
         num(v['batches']),F,11,col,'right' if key=='once' else 'left')
text(448,367,'Stay programmable',F,10.7,ink)
text(267,524,'Extra batches of 128 drawings',H,10.7,dim,'center')
para(563,'Below zero, building has cost more time than it has saved. Above zero, it has paid for itself. The lines stay parallel because both finish with the same circuit.',624)
para(638,'We timed one batch and projected the rest. Building once would pay off after 273,700 batches. Four builds would take 469,412. With a different way of storing the answers, the programmable processor was faster per batch. In that case neither build schedule would ever catch up.',712)
link(L,733,'See the program that reversed the result',11)

# 08. Finish the main argument before introducing the audit and separate proof.
p.page('07    /    Implications','When is it worth rebuilding?',dark=True)
para(137,'Suppose an AI system designs a faster chip. Its designers show that the new chip helped it design the next one. There is still a question to ask.',206,z=16.5,col=paper,lead=22.5)
rule(L,228,X,228,darkline)
text(L,257,'Would they have finished sooner',I,27,mint,limit=W)
text(L,290,'by waiting to build?',I,27,mint,limit=W)
for j,(lead,s) in enumerate([
    ('Compare the actual choices.',
     'Record which design each machine finds, when it finds it and whether it works. Here the programmable processor made the very same choices sooner once both processors were ready.'),
    ('Remove the clues.',
     'When we erased the handwriting, Pulse had no way to tell which pattern would help it read. The search still sped up. We traced the saving to work the program could skip on every drawing.'),
    ('Measure the work between changes.',
     'An early circuit has a chance to pay for itself while it is in use. We gave ours just 32 drawings and one more search before replacing it. That was too little work to recover the cost.')]):
    y=359+110*j
    text(L,y+3,'0'+str(j+1),T,22,gold)
    text(96,y,lead,T,16.6,paper)
    para(y+22,s,y+86,x=96,w=469,z=12.65,f=R,col=soft,lead=16.6)
rule(L,675,X,675,darkline)
para(698,'Pulse chose from eight patterns we supplied. We have yet to test a large AI workload or a task with more choices than one programmable chip can hold.',738,z=11.8,f=H,col=paper,lead=15.5)

# 09. Full numerical controls remain available without cluttering the story.
p.page('Methods    /    Search and prediction','Which comparison answers which question?')
para(126,'Pulse uses a simulated RISC-V processor. Each round starts with 32 drawing requests without labels. The program then tries each unused pattern on 128 labeled drawings. G0 is the start. G2 means two patterns have been added.',184,z=12.9)
tag(L,209,'Optical search    /    Simulated clock ticks, lower is faster')
od=dats[a]
rows=[]
for i in range(4):
    rows.append([f'G{i} to G{i+1}',num(od['rebuilt']['software'][i]),num(od['fixed']['wired']['search'][i]),
                 num(od['marginals'][i-1]['previous']) if i else 'n/a',num(od['rebuilt']['search'][i])])
p.table(232,[L,226,346,460,X],['Search','Software','Basic counter','Previous circuit','Newest circuit'],rows,h=22)
para(355,'Read across. We restored the same saved state to run software, the basic counting instruction and the newest circuit. We ran the previous circuit separately with the same past choices. Reading down also counts the shrinking list of candidates.',408,z=12.25,lead=16)
para(439,'We matched instruction times in nine searches per program. Each pair started its first comparison at the same tick. The new circuit gained 60 ticks per comparison, or 39 after the rewrite, before scoring the first unused pattern. We checked all 69,120 candidate calls per program.',496,z=12.25,lead=16)
tag(L,527,'Correct predictions    /    Pooled means all design examples seen in advance')
rows=[]
for i,(o,s) in enumerate(zip(quality[a],quality[b],strict=True)):
    rows.append(['G'+str(i),o['validation']['correct'],num(o['test']['correct']),num(o['test']['fixed_correct']),
                 s['test']['correct'],s['test']['fixed_correct']])
p.table(548,[L,188,294,361,493,X],['Step','Optical check / 152','Test / 1,797','Pooled','Semeion / 312','Pooled'],rows,h=20,hot=4,z=10.4)
note(680,'The pooled rival tried all subsets of the same size on 512 design drawings, including 70 four-pattern sets. Five Optical test drawings repeated a design bitmap and one repeated a validation bitmap. Semeion had no design overlap. We cannot infer performance on new writers.')
link(L,733,'Timing evidence',src+'ticks.py')
link(177,733,'Saved scores and all predictions',src+'results.json')

# 10. Resource use and cold-start controls.
p.page('Methods    /    The hardware','Could one processor hold every choice?')
para(129,'A programmable chip has limited space. We allowed 2,400 logic cells. The first design that could return the whole score and four candidate counts in one clock tick needed 2,729. A second tick let the circuit reuse the counting hardware.',187,z=13.4)
tag(L,213,'Six whole processors    /    The vertical line marks the cell limit')
devices=[('Basic counter','wired-00'),('Optical G4','wired-27'),('Semeion G4','wired-69'),
         ('Full score, one tick','parallel-00'),('Two partial scores','split-00'),('Full score, two ticks',None)]
text(407,238,'Cells',F,9.5,dim,'right')
text(477,238,'Registers',F,9.5,dim,'right')
text(X,238,'Slowest estimate',F,9.5,dim,'right')
for j,(desc,key) in enumerate(devices):
    runs=base['boards'][key]['routes'] if key else comp['serial_board']
    cells=max(r['TRELLIS_COMB'] for r in runs)
    regs=max(r['TRELLIS_FF'] for r in runs)
    y=262+j*28
    col=rust if cells>2400 else (jade if not key else blue)
    text(L,y,desc,F,10.7,col)
    box(169,y-9,188*cells/2800,9,col)
    text(407,y,num(cells),F,10.8,col,'right')
    text(477,y,regs,H,10.8,ink,'right')
    text(X,y,'%.1f MHz'%min(r['mhz'] for r in runs),H,10.8,ink,'right')
u=169+188*2400/2800
rule(u,239,u,413,ink,1,[3,2])
text(u,233,'2,400',F,9.3,ink,'center')
note(435,'We show the lowest clock estimate across three layouts. We ran all comparisons at 25 million ticks per second. Each ECP5-25F design included 32 KiB in 16 memory blocks, used at most 650 registers and used no DSP blocks. Pin locations were hypothetical.',487)
hdr(522,'How we made the programmable processor faster')
para(548,'The first programmable design that fit returned two partial scores. It finished the Optical rounds in 179 milliseconds. A program that compared four patterns at once took 48 milliseconds. The two-tick design took 44. We also changed its program and safety checks, so the hardware alone cannot explain the difference.',628,z=12.8)
para(645,'We tested each circuit against a separate description of its job and required a deliberately faulty version to fail. We simulated the complete processor. We have no physical board timings or proof of the entire chip.',710,z=12.8)
link(L,733,'Circuit tests',src+'hardware.py')
link(169,733,'Two-tick design',src+'serial.py')
link(324,733,'Original test rules',src+'PROTOCOL.md')

# 11. The first two schedules share an endpoint.
p.page('Methods    /    Time and cost','What did we count as time?')
para(128,'The first two rows end with the same custom circuit. The third stops with a programmable processor that can keep changing its settings. The right half adds the time to build each starting processor and its program.',182,z=13.2)
tag(L,208,'Seconds for four rounds    /    Lower is faster')
for x,what in [(296,'Already running'),(488,'Including startup')]:
    text(x,239,what,F,11,jade,'center')
    rule(x-80,246,x+80,246)
rows=[]
for label,one,two in [('Build four times','repeated_s','cold_repeated_s'),('Build once','once_s','cold_once_s'),('Stay programmable','serial_live_s','serial_cold_s')]:
    data=fees if one=='serial_live_s' else prices
    rows.append([label]+[f'{data[k][key]:.5f}' for key in (one,two) for k in (a,b)])
p.table(264,[L,279,375,469,X],['Schedule','Optical','Semeion','Optical','Semeion'],rows,h=21,hot=1)
para(366,'We added simulated time at 25 million ticks per second to Mac time for generating, checking, mapping and connecting circuits and packing the files. We counted program builds and memory loads. We assumed no overlap and free board transfer. We excluded simulator time, energy and labor.',425,z=12.1,lead=15.7)
para(450,'We used the same recorded time for identical jobs, with placement seed 7. Timing the one-build route again gave 50.23 and 14.92 seconds after startup. Across three placements, even the smallest lead with startup at the original prices was 28.69 seconds.',502,z=12.1,lead=15.7)
tag(L,536,'After round four    /    Ticks to read 128 drawings already in memory')
rows=[]
for lab,met in [('Save digit in 4 bits','pack4'),('Save digit in 24 bits','pack24'),('Save digit separately','direct')]:
    rows.append([lab]+[num(horizon['data'][k]['cycles'][met][d]) for k in (a,b) for d in ('wired','serial')])
p.table(559,[L,267,361,478,X],['Program','Optical custom','Programmable','Semeion custom','Programmable'],rows,h=20,z=10.4)
note(655,'For each processor we chose its fastest row after seeing the results. That saves the custom circuit 4,642 ticks per Optical batch. Using the 24-bit row for both reverses the result. We counted setup once. The projection excludes new input costs.',711)
link(L,732,'Timing model and exclusions',src+'TERMINAL.md')
link(240,732,'Service program',src+'service.c')
link(389,732,'All three placements',src+'terminal.json')

# 12. The verification question is about a known order.
example=table((1<<32)+65281)
require((example[1],example[2])==(18,20),'switch example')
p.page('Technical appendix    /    Verification','Did the right switch turn on?')
para(131,'Each of the eight patterns has an on or off switch. Our first check counted how many were on. Look at these two settings. They pass the same count test, but the processor would use different rules.',191,z=14)
box(L,210,W,138,pale)
for i in range(8):
    x=206+38*i
    text(x,233,i,F,10,dim,'center')
    for r in range(2):
        y=261+48*r
        color=[jade,rust][r] if i==r else white
        box(x-13,y-13,26,26,color,3)
        text(x,y+4,'on' if i==r else 'off',F,10,white if i==r else dim,'center')
for i,lab in enumerate(['Requested','Installed']):
    text(60,265+48*i,lab,T,15,ink)
    text(550,265+48*i,'1 on',F,11,dim,'right')
hdr(388,'A check that can tell the difference')
para(415,'For this example, we send the numbers 65,281 and 1. Switch 0 alone gives a score of 18. Switch 1 alone gives 20. If one reply can be wrong, we ask three times and accept the setting only if at least two replies equal 18.',469,z=13)
for i,(label,values,out) in enumerate([('One false reply',[20,18,20],'Correctly rejected'),('Two false replies',[18,18,20],'Wrongly accepted')]):
    y=505+36*i
    text(L,y,label,F,11.3)
    for j,value in enumerate(values):
        x=202+j*45
        box(x-16,y-17,32,24,peach if value==18 else pale,3)
        text(x,y,value,T,15,rust if value==18 else ink,'center')
    text(346,y,out,F,11.3,rust if i else jade)
para(587,'We tried all 65,536 requested and installed pairs in the arithmetic check. In a separate simulation, we changed replies in software after the processor returned them. It made the right decision in all 1,536 trials with one false reply. With two, we forced both kinds of error.',650,z=12.9)
note(685,'The switches must stay fixed during the check. Here we knew which switches should be on. What if we have lost that information?',720)
link(L,732,'Check for a known setting',src+'known.h')
link(221,732,'How to construct the inputs',src+'PROBES.md')
link(408,732,'Fault experiment',src+'fault.py')

# 13. Constrained queries. The bound holds even when reads are adaptive.
p.page('Technical appendix    /    Recovery','Which switches are on?')
para(130,'Suppose we lose the record of the last setting. There are 256 ways to set eight switches. We can only send test inputs and read the last eight bits of the total score, a number from 0 to 255. Two reliable replies identify the setting. If one reply can be wrong, we need four.',196,z=13.5)
tag(L,225,'The four test inputs    /    One per read')
rows=[]
for i,word in enumerate(WORDS,1):
    values=table(word)
    rows.append([i,f'{word:016x}',values[0],'   '.join(str(values[1<<j]-values[0]) for j in range(8))])
p.table(247,[42,238,302,X],['Read','Input in hexadecimal','Base','Points for switches 0 through 7'],rows,h=22,z=11.1)
para(377,'Start with the base and add the points for each switch that is on. For example, the first reply is 54 if only switch 0 is on. Across all 256 settings, any two rows together give a different pair of answers for every setting.',432,z=12.9)
para(454,'Our Python program looks for a setting that agrees with at least three replies. Two such settings would have to agree on at least two rows. We just ruled that out. We checked all 1,024 circuit replies in simulation and tested all 261,120 ways to replace a single answer with a wrong one.',523,z=12.9)
hdr(559,'Why three questions cannot always work')
para(586,'Consider the 70 ways to turn on four switches. Each pattern counts pairs that differ. Its count has the same parity as the base, since every pair of ones removes two. Four counts together can only sum to an even number from 0 to 128. That gives at most 65 replies once we add the same base.',645,z=12.45,lead=16.2)
para(670,'Two settings must give the same first reply. Answer the second question as if the first setting were true and the third as if the other were true. Either setting fits with one false reply, even if each question depends on the earlier answers.',719,z=12.45,lead=16.2)
link(L,733,'Full proof and limits',src+'PROBES.md')
link(195,733,'Verify all six pairs',src+'probes.py')
link(371,733,'Circuit simulation',repo+'/blob/main/tests/test_edge_signature_rtl.py')

# 14. Retain the original stopping rule. Later controls do not redefine the test.
p.page('Evidence    /    Original test and follow-up','Did the improvements add up?')
para(131,'We wanted a circuit to make the next discovery cheaper, twice in a row, after paying for each change. We chose that test before running these two sequences. Both failed at the first change.',189,z=14)
tag(L,207,'Extra seconds spent on a circuit after credit for the next search')
rows=[[labels[i]]+[f"{-m['net_s']:.2f}" for m in dats[k]['marginals']] for i,k in enumerate((a,b))]
p.table(232,[L,284,422,X],['Collection','First change','Second change','Third change'],rows,h=24,z=11.4)
para(321,'Each search saved 0.003072 seconds. Even the cheapest change left us 7.32 seconds behind. The fourth circuit had no further search to speed up. Its cost still counts in the four-round total.',376,z=12.9)
para(400,'We also required a total time at least 5% below the fastest fixed design and better accuracy than the original rule on every check, within two percentage points of the best set chosen on all 512 design drawings. The fastest fixed design in the original comparison took about 0.179 seconds on each collection. Both requirements failed.',475,z=12.65)
hdr(505,'What the later experiments added')
para(531,'We then improved the programmable processor and tried building only its last choice. On each collection, it returned all 128 predictions, 26 scores and four choices earlier, even if we ignored the time for intermediate builds. This comparison starts with both processors ready. It can change during startup.',597,z=12.6)
para(623,'In a separate test, the Mac itself made the four choices in about six microseconds with the drawings already in memory. For a task this small, we have no practical reason to replace the Mac.',673,z=12.6)
note(700,'We compared one fixed sequence per collection. We have yet to test which processor would find a better rule by a shared deadline, or how often it would win on new tasks.',727)
link(L,733,'Original rules',src+'PROTOCOL.md')
link(177,733,'Order of all 158 results',src+'terminal.json')
link(372,733,'Mac timing records',src+'host.json')

# 15. Pointers are embedded links with readable names in print.
p.page('Sources    /    Reproduction','How to check this result')
hdr(135,'What others had already shown')
para(160,'Engineers have long weighed faster circuits against the time it takes to prepare them. David Wilson’s Seiba let developers try changes on programmable hardware and remove the extra logic for the final design. We asked how much time this approach could save in our experiment.',216,z=12.65)
link(L,233,'Wilson, University of Florida (2019), ch. 5',wilson)
link(306,233,'Davidson, Bruneel & Stroobandt, FPL (2012)','https://fp7-faster.eu/_docs/UGENT-SRCS-FPL2012.pdf')
para(265,'We tested whether using each new circuit to choose its successor justified building it. Our records let another lab trace every saved clock tick, compare choices and check that both routes produced identical files for the final circuit.',316,z=12.55)
link(L,340,'Related work and alternatives',repo+'/blob/main/research/prior_art.md')
link(262,340,'Prior work on unreliable answers',src+'PROBES.md#how-we-found-the-four-queries')
rule(L,357,X,357)
hdr(389,'Replaying Pulse II')
para(412,'Start in the repository with Python 3.10 or newer. The first command checks archived runs offline. The second rebuilds this report with ReportLab and checks its text with Poppler. Fresh circuit runs need the hardware tools listed in the repository.',460,z=12.3)
box(L,470,W,54,ink)
text(54,491,'make edgepulse',M,11.2,mint)
text(54,510,'make edgepulse-paper REPORT_PY=python3',M,11.2,paper)
para(549,'An earlier clean rebuild on the same M4 Pro matched 99 checkpoints, 99 traces, 9 programs and 48 chip configuration files byte for byte. Build times varied. We still need independent replication.',596,z=12.25)
link(L,615,'Code and build instructions',src+'README.md#reproduction')
link(244,615,'Rebuild evidence',src+'repeat.json')
link(395,615,'Study review',src+'REFEREE.md')
rule(L,630,X,630)
note(652,'We converted both UCI collections to 8 by 8 grids and fitted a reference for each digit. Figures use transformed data. Optical Digits is by E. Alpaydin and C. Kaynak. Tactile Srl created Semeion.',676)
link(L,688,'Optical Digits (1998)','https://doi.org/10.24432/C50P49')
link(196,688,'Semeion (1998)','https://doi.org/10.24432/C5SC8V')
link(330,688,'CC BY 4.0','https://creativecommons.org/licenses/by/4.0/')
link(444,688,'Data processing',src+'README.md#sources-and-assistance')
para(712,'Codex and its subagents designed, ran and checked experiments and wrote this report. Gemini Neon Extra High reviewed earlier drafts and challenged the tests. This study has not been peer reviewed.',735,z=10.6,f=H,col=dim,lead=14)
p.save()
print(OUT)
