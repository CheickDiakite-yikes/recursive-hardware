"""The integrated research paper. Rebuild offline from the frozen synthesis record."""
import os
from pathlib import Path
import json
from .evidence import read, REPORTS
from fractions import Fraction
from . import extension, decisions, changes
from .layout import (Book, INK, PAPER, WHITE, BLUE, TEAL, RED, MUTED, LIGHT, SEA, ROSE,
                     RULE, DEEP, COOL, GOLD, SKY, REPO, BASE, TITLE, L, X, W,
                     R, T, I, H, F, M, width, require)

# Make the embedded date repeatable across time zones and clean builds.
os.environ['SOURCE_DATE_EPOCH']='1798027200'  # 23 December 2026 UTC
OUT = Path('output/pdf/successor-full.pdf')
OUT.parent.mkdir(parents=True, exist_ok=True)
d = read()
s = d['search']
r = s['ring']
fork = r['fork']
c = d['circuits']
m = d['moves']
ep = c['edgepulse']
checks = json.loads(Path('flagship/handwriting.json').read_bytes())
timing = json.loads(Path('flagship/matched/results.json').read_bytes())
REVIEW = REPO + '/blob/d2766964493c40daa859f3b48c255ff9e747f9cf/flagship/'
plans = json.loads(Path('flagship/schedules.json').read_bytes())['cases']
OPT, SEM = cases = ('optical','semeion')
names = ('Optical Digits','Semeion')
p = Book(OUT.with_suffix('.tmp'))
page, body, h, sub, cap, refs = p.start, p.body, p.h, p.sub, p.caption, p.refs
text, box, rule, dot, label, link = p.text, p.box, p.rule, p.dot, p.label, p.link


def n(v):
    return f'{v:,}'


def point(x,y,k,col):
    if k==0:
        dot(x,y,4,col)
    elif k==1:
        box(x-3.6,y-3.6,7.2,7.2,col)
    else:
        dot(x,y,4.6,col)
        dot(x,y,3,PAPER)


def doc(name):
    return d['reports'][name]['file']


# 01. Only the lower two traces share a checkpoint. Timings share one scale.
page('Fourteen reports and new experiments',TITLE,dark=True,cover=True)
text(L,122,'Can a processor',T,53,PAPER,limit=W)
text(L,183,'help design its',T,53,PAPER,limit=W)
text(L,245,'own successor?',I,60,GOLD,limit=W)
body(294,'A simulated processor found a shortcut that helped it choose the next one sooner. A programmable rival finished first. What would make rebuilding worth the wait?',360,z=17.6,lead=23)
rule(L,372,X,372,DEEP)
sub(398,'One search    /    Clock ticks to find the same rule    /    Fewer is faster')
# Three strokes are schematic connectors. The horizontal clock scale is common.
def cx(v):
    return 62+479*v/560000
mark=cx(r['budget'])
rule(mark,420,mark,612,COOL,.85,[3,3])
for i,(key,title,co) in enumerate([('bank','Programmable processor',SKY),
                                   ('on','Chosen circuit switched on',GOLD),
                                   ('off','Same processor using software',PAPER)]):
    y=462+i*69
    x=cx(fork[key])
    if i:
        p.curve(58,565.5,121,y,co,1.4,True)
    else:
        rule(58,y,121,y,co,1.45)
        dot(58,y,4,SKY)
    rule(121,y,x,y,co,1.45)
    for j in range(1,4):
        dot(cx(100000*j),y,2.6,co)
    text(126,y-15,title,F,11.2,co)
    text(min(x+1,mark-12),y-15,n(fork[key]),T,16,co,'right')
    dot(x,y,6,co)
    dot(x,y,2.25,INK)
dot(58,565.5,7,PAPER)
dot(58,565.5,3,INK)
text(mark-9,423,'Deadline   500,000',F,10.1,COOL,'right')
text(58,446,'Start',H,10,COOL,'center')
text(58,546,'Start',H,10,COOL,'center')
cap(640,'The bottom two runs began at the same saved point. A separate processor ran the top race. This is the first of two rescued deadlines in 96 trials. Software succeeded 82 times, the shortcut 84 and the programmable rival 88. We let the late copy finish. Building time is excluded.',697)
link(L,725,'Read the findings',2,11.5,SKY)
link(214,725,'See the experiment',3,11.5,SKY)
link(409,725,'Check the evidence',43,11.5,SKY)

# 02. Abstract and navigation.
page('Overview    /    Abstract','When is it worth rebuilding a computer?')
body(134,'A processor carries out the steps in a program. If it keeps repeating a step, a circuit can do that work faster. What if the step it speeds up is part of designing its next circuit?',201,z=15.3,lead=20.3)
body(227,'In 96 paired searches, using an earlier circuit saved an average of 9.64% of the time allowed, counting a miss as the full wait. It met the deadline 84 times against 82 for software, a gain of 2.08 percentage points. A programmable rival succeeded 88 times.',310)
body(335,'The second circuit helped with the third, too. The programmable rival still won all 264 searches in the sequences that passed three rounds of checks. With handwriting, the search sped up but the rules failed our accuracy test. We found no advantage that grew across generations and paid for rebuilding.',417)
body(444,'A choice can change twice as a machine gains flexibility. Given the same work, our model favored building now, then waiting, then building now again. The pattern vanished when we limited every circuit change. Pages 25 to 28 explain why.',528,z=13.8,face=T)
rule(L,549,X,549,RULE)
sub(573,'Choose a starting point    /    Page links are live')
for j,(num,title,detail) in enumerate([
    (3,'The experiment','How we tested whether one invention helped with the next'),
    (9,'The handwriting','What the processor gained and what it stopped seeing'),
    (12,'The cost of a build','When does a faster search save time overall?'),
    (29,'A separate proof','Can a shortage of space force a temporary setback?'),
    (36,'The implications','What would change our conclusion')]):
    y=602+j*28
    text(L,y,f'{num:02}',F,10.5,BLUE)
    link(71,y,title,num,11.1,TEAL)
    text(220,y,detail,H,10.9,INK,limit=350)
cap(736,'The studies share data and methods. We do not count the reports as independent trials.',737)

extension.loop(p)

# 04. Anchor in the real saved state and one specific rule.
page('I    /    The experiment','Two copies at the starting line')
body(130,'We hid the rule that came after rule 216. The processor saw how the lights started and how they ended. Its job was to test all 256 possible partners for 216. We wanted to know whether turning that first rule into a circuit would help it find the missing one.',203,z=13.6)
box(L,219,W,221,INK,3)
label(61,245,'One saved state    /    Run 10012',SKY)
text(61,278,'Rule 216',T,20,PAPER)
text(61,297,'Already chosen',H,10.7,COOL)
for i,(name,mode,hits,word,color) in enumerate([
    ('Use the circuit','on',fork['issued'],'calls',GOLD),
    ('Do the work in software','off',fork['off_issued'],'calls',SKY)]):
    y=276+84*i
    p.curve(154,318,208,y,color,1.5,True)
    dot(208,y,3.6,color)
    text(221,y-5,name,F,11.8,color)
    text(221,y+13,f'{n(hits)} {word} to the circuit',H,10.7,COOL)
    text(549,y-4,n(fork[mode])+' ticks',T,15,PAPER,'right')
    text(549,y+14,'Rule 104' if i==0 else 'Rule 104, late',H,11,color,'right')
dot(154,318,5,PAPER)
rule(61,395,550,395,DEEP)
text(61,420,'Same examples. Same order of guesses. Same scores when we let both copies finish.',H,11,COOL)
body(470,'To test rule 104, the processor applied 216, then 104, and repeated that pair four times in all. It checked the result against the final picture. We deliberately gave it a puzzle where every guess would use 216.',536)
body(557,'We saved the processor just before the search. One copy could use the circuit. The other did the same calculation in software and tried 221 of 256 guesses before time ran out. Both eventually chose rule 104. It fit the chip and cut two further searches from 666,678 ticks to 552,438.',628)
cap(664,'The simulated processor chose the rules. A Mac turned each choice into a circuit, checked its logic and prepared a file that could configure a chip. We never ran a physical chip. The ring gave us a way to test reuse. It cannot tell us how often such reuse occurs in other work.',716)
refs(('Saved runs','ring/tables/work.csv'),('What counted as success',38),('Full study',doc('ring')))

# 05. One glyph per assigned lineage, full denominator including failures.
page('I    /    The experiment','How often did the shortcut help?')
body(132,'We tried 96 sequences of rules. We gave each search 500,000 ticks of the simulated processor’s clock. An answer had to fit on the chip, match the examples better than any other rule and help on two more searches.',198,z=14.1)
sub(220,'Each mark is one pair of searches    /    In assignment order')
summary=[0]*4
for i,v in enumerate(sorted(r['pairs'],key=lambda x:x['seed'])):
    x=56+20.4*(i%12)
    y=256+21.7*(i//12)
    kind=3 if not v['eligible'] else 2 if v['on']>r['budget'] else int(v['off']>r['budget'])
    summary[kind]+=1
    if kind==0: dot(x,y,6.2,TEAL)
    if kind==1: box(x-6.4,y-6.4,12.8,12.8,BLUE,1)
    if kind==2:
        dot(x,y,6.2,MUTED)
        dot(x,y,4.6,PAPER)
    if kind==3:
        rule(x-5,y-5,x+5,y+5,RED,2.5)
        rule(x+5,y-5,x-5,y+5,RED,2.5)
require(summary==[82,2,7,5],'paired outcomes')
for i,(txt,color) in enumerate(zip(('Both qualified in time','Only the circuit qualified in time','Both too late','Rejected regardless of time'),(TEAL,BLUE,MUTED,RED))):
    y=264+i*46
    if i<3: point(305,y-8,i,color)
    else:
        for sign in (-1,1): rule(301,y-8-4*sign,309,y-8+4*sign,color,2.2)
    text(352,y,summary[i],T,23,color,'right')
    text(365,y-3,txt,F,11.25,color)
rule(L,438,X,438)
h(473,'Twice, the shortcut made the difference')
body(501,'In 82 pairs both copies gave a useful answer on time. The circuit finished sooner in all 82. The two blue squares mark the searches where only the circuit delivered an acceptable answer by the deadline. One is the example on the cover.',560)
body(590,'We charged a full 500,000 ticks for a late or rejected answer. Across all 96 pairs, using the circuit saved an average of 9.64% of that budget. Resampling the pairs to gauge uncertainty gave a 95% interval from 8.78% to 10.46%.',656)
cap(681,'A fast mistake still counts as a failure. In run 10008 the circuit finished in 280,607 ticks, but more than one rule fit equally well and the proposed rule helped too little on the next tests. Both copies received the full charge.',719)
refs(('Every paired outcome','ring/tables/pairs.csv'),('How we handled ties',38))

# 06. All possible integer thresholds from actual traces.
page('I    /    The experiment','What if we moved the deadline?')
body(131,'At 322,000 ticks, the circuit would have delivered 52 more acceptable answers than software. At the deadline we chose before the test, it delivered two more. That is why we set the deadline first.',196,z=14.1)
sub(222,'Acceptable answers in time    /    96 assigned searches')
for i,(cname,color) in enumerate([('Programmable',BLUE),('Chosen circuit',TEAL),('Software',RED)]):
    x=77+i*151
    rule(x,249,x+22,249,color,2.4)
    text(x+28,253,cname,F,10.5,color)
def dx(t): return 77+463*t/1000000
def dy(v): return 466-1.97*v
for v in (0,30,60,91):
    rule(77,dy(v),540,dy(v))
    text(66,dy(v)+3,v,H,10.5,MUTED,'right')
for t in (0,250000,500000,750000,1000000):
    text(dx(t),485,n(t),H,10,MUTED,'center')
rule(dx(500000),275,dx(500000),466,INK,1,[2,2])
for j,col in enumerate([BLUE,TEAL,RED]):
    old=0
    path=[(77,466)]
    for row in d['supplement']['curve']:
        t,z=row[0],row[j+1]
        if z!=old:
            path.extend([(dx(t),dy(old)),(dx(t),dy(z))])
            old=z
    p.line(path+[(540,dy(old))],col,1.7)
text(dx(500000)+6,457,'Agreed deadline',F,10,INK)
text(308,508,'Clock ticks allowed',H,10.9,MUTED,'center')
h(551,'Why did the programmable rival win?')
body(580,'The blue line shows a processor that could run any of the 256 rules by changing a setting. It sped up the guesses as well as the old rule. It fit the same size limit and finished first in all 91 searches that passed. At 500,000 ticks it had 88 successes, against 84 for the chosen circuit and 82 for software.',654)
cap(680,'Read up from any time on the bottom axis to see how many answers had arrived. All three lines stop at 91 because five answers failed other checks. We drew the curves from the same completed runs after the test.',717)
refs(('Recalculate every cutoff','ring/results/deadlines.py'),('Hardware and costs',38))

# 07. Planning totals are deliberately paired only within each study.
page('I    /    Planning','Could one search do the work of three?')
body(130,'Suppose a program has counted how often it repeats each calculation. It can turn the busiest one into a shortcut, then look again. Or it can use the same list to choose several at once. We timed both approaches on three design problems.',201,z=13.95)
sub(225,'Simulated ticks spent choosing instructions    /    Lower is faster')
rows=[]
for lab,k,price in [('Three shortcuts','self','post_hoc_fixed'),('Four linked shortcuts','frontier','joint'),
                    ('Three shared instructions','shared','one_search')]:
    rows.append([lab,n(s[k]['staged']),n(s[k][price])])
p.table(252,[L,375,X],['Design problem','Search after each change','Plan together'],rows,h=30,z=12,head=10.2)
cap(380,'Compare the two times within each row. The first two rows include counting the calculations. The third starts with the counts. The first one-pass comparison came after we knew the outcome. These times exclude building circuits.',432)
h(459,'Even a shortcut that helped could be skipped')
body(487,'In the middle row the fourth shortcut used the first. Switching on the earlier circuits saved 3,772 ticks while choosing the later ones. Yet the original processor found the same final plan faster by choosing them together.',548)
body(574,'When is it risky to shorten a search? In a separate test, a program chose one of eight ways to remove specks from an image. Skipping a closer look at the two finalists saved time and kept every choice on 384 sets of artificial images.',641)
body(670,'On handwriting it changed nine of 36 filter choices. A changed choice alone tells us nothing about accuracy. To tell whether a shortcut helped, we needed to know which answer was right.',719,z=13.1,face=T)
refs(('Three shortcuts',doc('self')),('Four linked shortcuts',doc('frontier')),('Shared instructions',doc('shared')),('Filters',doc('drift')))

# 08. A timing counterexample and a finite functional collapse.
page('I    /    Evidence','What can a stopwatch miss?')
body(132,'A shortcut can save time on a guess that loses. Would the total search time tell us whether the winning guess used it? In a separate test we changed the last answer in a puzzle and reversed the order of the two finalists, rules 44 and 40.',199,z=14.1)
box(L,214,W,168,INK,2)
label(60,236,'Two puzzles    /    Ticks with these shortcuts switched on',SKY)
for j,key in enumerate(['None','1','2','1+2','3','1+3','2+3','All']):
    text(196+j*50,257,key,F,10.4,COOL,'right')
for i,which in enumerate(('scalar','right')):
    y=279+i*38
    text(61,y,['Rule 44 wins','Rule 40 wins'][i],F,10.8,WHITE)
    for j,num in enumerate(d['clock_example'][which]):
        text(196+j*50,y,n(num),M,10.65,[GOLD,SKY][i],'right')
rule(60,332,551,332,DEEP)
text(61,360,'Read down each column. The two searches took exactly the same number of ticks.',H,11.1,COOL)
body(410,'We made 32 pairs like this. In one puzzle the third shortcut helped the winner. In the other it helped reject the loser. All 26 timing checks matched within each pair. Then we timed the first wrong guess. Switching on shortcut two alone changed that time in just one puzzle of every pair.',483,z=13.1)
h(514,'A second trap in counting the options')
body(543,'A processor had to find 24 ways to connect parts of a circuit that it could tell apart. Only five switches still affected the paths. Some opened the same paths. Even trying every setting could give just four different test results. The run had to stop.',604)
for i,(val,txt) in enumerate([(n(c['six']['legal_settings']),'allowed switch settings'),('6','sets of paths'),('4','distinct test outcomes')]):
    x=[42,274,405][i]
    text(x,654,val,T,24,BLUE)
    text(x,674,txt,H,10.5,MUTED)
cap(697,'Across five completed runs, rebuilding cost an estimated 26.52 seconds more on average than the programmable rival. We combined measured build times with simulated work at 25 MHz.',720)
refs(('Why the clocks match',doc('clocks')),('Which switches still mattered',doc('six')),('Graph check','rewire/CONTRACTION.md'))

# 09. Plot only the measured mask. A slash marks a pixel the program ignored.
page('II    /    Handwriting','Can we ignore half a digit and still read it?')
body(126,'Could a processor do less work without making more mistakes? We chose handwriting because we knew the right answer for each drawing. Our program, Pulse, saw each drawing as 64 squares and compared it with a sample of each digit. To check half as many squares, it had to skip four rows. Each round it tested the remaining rows one by one and dropped the one that left the fewest errors on 128 new practice drawings.',205,z=13.1)
example=c['pulse']['example']
for j,(key,txt,col) in enumerate([('before','All 64 squares',INK),('after','32 squares left',RED),('exact','35 chosen squares',TEAL)]):
    view=example[key]
    x=L+j*184
    text(x,229,txt,F,11.7,col)
    for i in range(64):
        u,v=divmod(i,8)
        xx,yy=x+v*19,243+u*19
        use=view['mask'][u][v]=='1'
        bit=example['bitmap'][u][v]=='1'
        box(xx,yy,17.6,17.6,(col if bit else '#DFE7E9') if use else '#F6EFDF',1.5)
        if not use: rule(xx+5,yy+13,xx+13,yy+5,'#B8A98A',.9)
    text(x,423,'Reads '+str(view['prediction']),T,19,col)
cap(447,'The same handwritten eight appears three times. A slash marks a square the processor skipped. This was the first Optical Digits test drawing the original rule got right and the four-row version missed.',481)
h(516,'Why the middle picture gave us a one')
body(544,'Pulse chooses the digit with the fewest differences. With four rows gone, the 1, 4 and 8 each had six differences. The lowest digit won the tie. Across 1,797 test drawings, correct answers fell from 1,395 to 1,271.',581,z=13.35)
h(613,'Which squares could we safely leave out?')
body(640,'For the picture on the right, we started again. All ten reference pictures agree on 29 squares. A mismatch there costs every digit one point, so it can never change the winner. Keeping the other 35 preserves every answer, even mistakes. Skipping rows kept 14 squares that tell us nothing and lost 17 that can matter.',702,z=13.25)
refs(('Original Pulse study',doc('pulse')),('Recheck the eight',REVIEW+'handwriting.py'),('Why 35 squares suffice','pulse/SUPPORT.md'))

# 10. The relationship of performance to quality.
page('II    /    Handwriting','Faster at searching, better at reading?')
body(126,'Keeping 35 squares preserved every mistake, too. Could we correct some? Pulse II used all 64 squares and tried eight ways to pair the top half with the bottom. It counted every mismatch and added a point for each pair with just one mismatch. Each round it kept the new pairing that got the most practice drawings right.',201,z=13.25)
sub(220,'First round    /    Practice drawings read correctly out of 128')
for i,(k,lab,col) in enumerate([(OPT,'Optical Digits',BLUE),('zero','Empty grids',TEAL)]):
    x=42+i*273
    text(x,252,lab,T,17,col)
    for j,score in ep[k]['first_scores']:
        y=277+17*j
        text(x,y+3,f'Rule {j}',H,10.1,MUTED)
        box(x+42,y-5,160,8,'#E3E9E8')
        box(x+42,y-5,160*score/128,8,col)
        text(x+234,y+3,score,F,10.6,col,'right')
body(440,'Rule 2 beat rule 3 by one answer. To see if a close contest mattered, we ran a test where no rule could win outright. We erased every drawing and reference. We labeled every empty grid zero. All eight rules guessed zero every time.',501)
h(533,'The next search saved 76,800 ticks either way')
body(563,'We built a circuit for the selected rule and used it to try the remaining rules. In this original program, on both real and empty grids it saved 60 ticks on each of 1,280 comparisons. Changing how the program did the arithmetic cut the saving to 39 ticks.',620)
body(644,'After four choices it corrected 44 Optical Digits errors and made 42 new ones. It lost one correct answer on a separate check and fourteen on another collection, Semeion. It failed the accuracy test we set in advance.',708,z=13.15,face=T)
refs(('Follow the instructions','edgepulse/ticks.py'),('Check the answers',39),('Pulse II',doc('pulse-ii')))

# 11. The matched-terminal comparison with the programmable alternative.
page('II    /    Handwriting','Four builds or one?')
body(130,'The rules fell short, but they let us test a design decision. Each of the first three circuits saved about three milliseconds on the next search. The Mac took seconds to turn a choice into a checked wiring file. Could we wait until all four choices were in?',203,z=13.8)
box(L,214,W,182,INK)
label(62,240,'Optical Digits    /    The number names the rule chosen',SKY)
for i,(txt,col) in enumerate([('Build each time',GOLD),('Build at the end',SKY)]):
    y=274+47*i
    text(61,y+4,txt,F,11.5,col)
    rule(190,y,454,y,col,1.25)
    for j,k in enumerate(ep[OPT]['choices']):
        x=201+73*j
        if i==1 and j<3:
            dot(x,y,12,PAPER)
        else:
            for t in [-8,0,8]: rule(x+t,y-17,x+t,y+17,col,1.7)
            box(x-13,y-13,26,26,col,2)
        text(x,y+4,k,F,11.8,INK,'center')
    p.curve(454,y,481,298,col,1.4,True)
text(492,295,'Same',F,11,WHITE)
text(492,309,'circuit',F,11,WHITE)
text(61,374,'A square means we built a circuit. A circle means we changed a setting.',H,11.1,COOL)
body(422,'The 158 outputs included 128 predictions, 26 scores and four choices. With neither machine ready, building every round delivered the first 41 outputs sooner and the other 117 later. Both plans ended with identical wiring files, programs, saved states and logs.',493,z=13.05)
sub(518,'Estimated seconds to the same circuit    /    Both processors start ready')
rows=[]
for k,lab in zip(cases,names):
    fees=ep[k]['cost']
    rows.append([lab,*[f'{fees[mtd]:.2f}' for mtd in ('repeated_s','once_s','lead_s')]])
p.table(546,[L,286,438,X],['Collection','Four builds','Programmable, then one','Time saved'],rows,h=24,z=11.6)
body(636,'If we only wanted the choices, staying programmable took about 44 milliseconds on either collection. Requiring a final circuit changes the question. Would waiting still win with the original processor and program?',711,z=13.5,face=T)
refs(('Timing and file comparisons','edgepulse/TERMINAL.md'),('What the clock includes',39))

NEW = REPO + '/blob/dadc4ebd0691035cf55d70bd10d4b8fe6f4ce48d/flagship/'
q = plans[OPT]
# 12. Show the ten observed pieces behind the eight reconstructions.
page('III    /    The cost of a build','What if we changed only when we built?')
body(132,'We went back to the same processor and program for every plan. After each of three rounds we could build all the rules chosen so far or let software handle the missing ones. Three yes-or-no decisions gave eight plans. All had to build the final circuit after round four.',202,z=13.5)
box(L,219,W,260,INK,3)
label(61,245,'Optical Digits    /    Simulated ticks in each round',SKY)
xs = [220,319,418,517]
text(61,280,'Rules installed',F,10.5,COOL)
for j,x in enumerate(xs):
    text(x,280,'Round '+str(j+1),F,10.5,COOL,'center')
for a,name in enumerate(['None','First','First two','First three']):
    y=314+34*a
    text(61,y,name,F,11.4,PAPER)
    for j,x in enumerate(xs):
        if a>j:
            continue
        v=q['windows'][f'{j}/{a}']['ticks']
        on=a==(0 if j<2 else 2)
        if on:
            box(x-44,y-17,88,24,GOLD,3)
        text(x,y,n(v),M,12,INK if on else PAPER,'center')
text(61,452,'Gold shows one plan. Build after round two, then wait until the end.',H,11.3,GOLD)
h(519,'How to read the table')
v=q['plans']['2']['ticks']
body(548,f'Follow the gold numbers. The processor starts with no new rules, then uses two together for the last two rounds. Add the four times to get {n(v-8193)} ticks. Loading the final program adds 8,193 for a total of {n(v)}. We still have to add the time to build two circuits.',621,z=13.25)
body(634,'We reconstructed each plan from saved runs, restarting the program every round. Changing when we built left all 158 outputs unchanged. Those were 128 digit predictions, 26 scores for the candidate rules (8 + 7 + 6 + 5) and four choices.',709)
refs(('Analysis plan',NEW+'PLAN.md'),('Recorded runs','edgepulse/evidence.zip'),('Calculation',NEW+'schedules.py'),('Independent check',NEW[:-9]+'tests/test_flagship.py'))

# 13. Use seconds here rather than a ratio so that a common final cost is visible.
page('III    /    The cost of a build','One build beat all seven alternatives')
body(132,'The last row spends the fewest ticks computing. The first finishes the job in the fewest seconds. The difference is the time the processor would have to wait while the Mac prepared its new circuits.',197,z=14.3)
sub(218,'Time to the same final circuit    /    With a restart each round')
rows=[]
codes=['none','1','2','3','12','13','23','123']
for code in codes:
    row=['None' if code=='none' else ', '.join(code)]
    for k in cases:
        z=plans[k]
        row += [n(z['plans'][code]['ticks']),f"{z['routes'][0]['totals_s'][code]:.2f}"]
    rows.append(row)
for x,title in [(250,names[0]),(467,names[1])]:
    text(x,252,title,T,15,TEAL,'center')
p.table(277,[L,251,351,471,X],['Early builds after round','Ticks','Total seconds','Ticks','Total seconds'],rows,h=25,hot=0,z=11.65,head=9.9)
cap(507,'“None” means waiting for the final build. Both processors start ready. We added time measured on the Mac to simulated ticks at 25 million per second. This table uses one arrangement of parts on the chip, called layout 7.',551)
h(580,'What happened to the time we saved?')
lead=q['routes'][0]['arrival']['123']
body(610,f'On Optical Digits, building every round cut {n(lead["ticks_saved"])} ticks, about 24.5 milliseconds. The three early builds took another 36.31 seconds. Across all eight plans, no early build brought even one of the 158 outputs forward.',673)
cap(687,'Waiting won on both collections and empty grids at all three layouts. Building after round two was next fastest, except on Semeion at layouts 19 and 41, where building after round one came second.',720)
refs(('All results',NEW+'schedules.json'),('Model and exceptions',39),('Check the arithmetic',40))

# 14. Actual units on both scales. An exact tie at each boundary.
page('III    /    The cost of a build','How fast would a rebuild have to be?')
body(132,'A future machine might change circuits in a fraction of a second. To see how much that would help, we gave every early build the same imaginary delay. Start on the left with free changes. Follow the strip to the right as the delay grows.',201,z=13.8)
sub(226,'Optical Digits    /    Fastest schedule by delay per early build')
fees=[int(Fraction(a['fee'])) for a in q['uniform_price']]
scale=lambda f:L+W*f/500000
for a,b,co,lab in [(0,fees[1],BLUE,'All three'),(fees[2],fees[3],TEAL,'After round two'),(fees[3],500000,INK,'Wait')]:
    x0,x1=scale(a),scale(b)
    box(x0,249,x1-x0,37,co)
    text((x0+x1)/2,272,lab,F,11.3,PAPER,'center')
for a,lab,orient in [(0,'Free','left'),(fees[2],'4.20 ms','center'),(fees[3],'16.10 ms','center'),(500000,'20 ms','right')]:
    text(scale(a),305,lab,H,10.9,MUTED,orient)
ax=scale(fees[1])
rule(ax,246,ax,289,RED,2.3)
for u in [224,388]:
    rule(ax,310,u,369,RULE,1.1)
box(L,369,182,35,BLUE)
box(224,369,164,35,RED)
box(388,369,182,35,TEAL)
for x,lab in [(133,'All three'),(306,'After one and two'),(479,'After round two')]:
    text(x,391,lab,F,11.3,PAPER,'center')
for x,f in zip([224,388],fees[1:3]):
    text(x,426,n(f)+' ticks',F,11.3,RED,'center')
cap(456,'The lower strip enlarges the short interval around the red mark. Inside those 21 ticks, less than a millionth of a second, two early builds win. The plans tie at each boundary. These are exact cutoffs in a hypothetical calculation.',502)
h(532,'How far were we from breaking even?')
body(563,'Building after round two alone saves 402,572 ticks on the processor, or 16.103 milliseconds. The build has to take less time than that to help. Ours took 8.63 seconds, more than 500 times as long.',628)
body(649,'On Semeion the best two rounds move to two and three. The winning interval for that plan is just 15 ticks wide. An engineer would need a much cheaper way to change circuits before that distinction mattered here.',711)
refs(('Exact prices and ties',NEW+'schedules.json'),('Which costs change',39))

# 15. Vary time of use rather than total workload.
page('III    /    The cost of a build','When the work arrives matters')
body(134,'Imagine a school with a stack of handwritten forms. If the forms can wait until both plans reach the same final circuit, neither plan gains ground by reading them. What if the school needs answers between rounds?',202,z=14.35)
box(L,226,W,196,SEA,3)
for j,name in enumerate(['All the extra work at the end','Extra work between rounds']):
    y=269+87*j
    text(61,y,name,T,14.6,TEAL)
    rule(320,y-5,540,y-5,TEAL)
    for t in range(4):
        x=320+60*t
        dot(x,y-5,9,TEAL)
        text(x,y-1,str(t+1),F,10,PAPER,'center')
        count=9 if j==0 and t==3 else (3 if j==1 and t<3 else 0)
        for u in range(count):
            box(x+15+u*3,y-17,1.8,24,INK)
    text(61,y+29,('Each plan uses the same final circuit.' if not j else 'A faster circuit can save time while later choices are still open.'),H,11.6,INK)
cap(447,'Each dot is a choice. Each line is a share of the same extra work. In the lower picture the work is split evenly among the three gaps. The practice drawings and the choices stay the same.',486)
h(517,'How much work would repay one early build?')
for j,(k,name) in enumerate(zip(cases,names)):
    count=plans[k]['routes'][0]['extra_batches_to_tie_or_beat']['2']
    x=L+268*j
    text(x,570,n(count),T,32,BLUE)
    text(x+89,568,name,F,11.4,INK)
body(605,'Add this many extra batches of 32 drawings in each of the three gaps. At these volumes, building after round two first catches up with waiting on the original processor with restarts. Could it beat the programmable rival too?',666)
cap(682,'These estimates use layout 7 and the cost of rereading the same drawings held in memory. We have no data about a school’s actual workload. The thresholds depend on the programs that read the digits.',716)
refs(('Service calculation',NEW+'schedules.py'),('Other ways to run the program',39))


# 16. Arbitrary nonnegative amounts in each gap, costs held fixed.
FIGURE = REPO + '/blob/268de5d38c242ef2bbe56ba08a3c9ea2d102ead2/'
SERVICE = REPO + '/blob/aac2508b8e24ff83b5e3c9733477d9b0c090f1d8/flagship/'
volume=json.loads(Path('flagship/service.json').read_bytes())['cases']
page('III    /    The cost of a build','The program can change who wins')
body(126,'We found a problem with the comparison. While we timed the reading, only the program for the custom circuit also made a list of missing rules. That gave its rival an advantage. Here are the times before we changed the test.',185,z=13.25)
sub(198,'Optical Digits    /    Original programs    /    Layout 7')
x=volume[OPT]
cold=x['layouts'][0]['cold']
data=[]
for key,lab in [('continuous','Original, kept running'),('2','Build after round two'),
                ('123','Build every round'),('programmable','Programmable, then one')]:
    data.append([lab,f"{cold['totals_s'][key]:.2f}",*map(n,x['service_ticks'][key])])
# The cheapest start and fastest batches belong to different plans.
for x0,x1,i in [(230,292,0),(304,386,3),(402,478,3),(494,570,3)]:
    box(x0,230+24*i,x1-x0,23,SEA)
p.table(220,[L,285,380,472,X],['Plan','Seconds','Gap 1','Gap 2','Gap 3'],data,h=24,z=11.4)
cap(345,'Seconds include startup and the final build. The first and last plans wait until the end to build. The gaps show ticks for each extra batch of 32 drawings. Green marks the lowest cost.',379)
body(397,'In this table the original processor leads until we add 864 extra batches in each gap. Then the programmable rival wins. At these rates it beats all seven early plans even with no extra reading. Each additional batch widens that lead.',460,z=13.08)
h(491,'What if we change the reading program?')
body(517,'Look at gap 1. Building every round took 38,028 ticks against 21,794 for the rival. We installed all rules chosen so far, removed the search work and tried three ways to keep score on both machines.',558,z=13.0)
sub(583,'Ticks per batch    /    Fastest of three versions for each processor')
for j,(lab,val,co) in enumerate(zip(('New circuit','Programmable'),timing['ticks']['optical-1']['best'],(TEAL,BLUE))):
    y=607+j*22
    text(L,y,lab,F,11,INK)
    box(158,y-9,325*val/20000,10,co)
    text(X,y,n(val),F,11.65,co,'right')
body(660,'With each machine’s best routine, the new circuit won all nine batches. Those times cover reading alone. We put both routines into one program to see who finished the whole job first.',712,z=13,face=T)
refs(('Try the figure',FIGURE+'flagship/figure.html'),('Original times',SERVICE+'service.json'),('Reading test',REVIEW+'matched/README.md'),('A second timing',41))

extension.whole_job(p)
extension.cost(p)
extension.volume(p)
extension.forecast(p)
extension.challenge(p)
decisions.exits(p)
decisions.thresholds(p)
decisions.limits(p)
changes.example(p)
changes.measurements(p)
changes.challenge(p)
changes.overlap(p)

# 29. A change of model, and a complete hand calculation.
page('IV    /    A separate proof','Can a better design be out of reach?',dark=True)
body(130,'The programmable rival had room for every rule we needed. What happens when the next shortcut must displace an old one? We can answer a precise version of that question for a printer.',198,z=14.5)
body(218,'One press prints a letter or a stamp. A stamp can hold two or more consecutive letters, up to a whole word. Print each word separately in as few presses as possible. Trade one stamp at a time. After each trade, count how many presses the same order would take with the new box.',292)
sub(319,'The order    /    Four words and room for two stamps')
toy=m['toy']
for j,(word,copies) in enumerate(toy['words']):
    x=L+j*133
    text(x,357,word,M,21,GOLD)
    text(x,380,f'{copies} copies',H,12,COOL)
rule(L,401,X,401,DEEP)
for j,t in enumerate(toy['direct']):
    y=440+49*j
    text(L,y,['Start','Trade one','Trade again'][j],F,11.3,COOL)
    for a,word in enumerate(t['box']):
        x=156+a*90
        box(x,y-22,77,31,DEEP,3)
        text(x+38.5,y,word,M,15,PAPER,'center')
    text(351,y,['14 + 40','7 + 28 + 20','28 + 20'][j],H,12,COOL)
    text(X,y,f'{t["cost"]} presses',T,15,[PAPER,GOLD,SKY][j],'right')
rule(L,566,X,566,DEEP)
body(596,'At first, fourteen copies take one press each. Ten take four each. Trading ABCD for FGH saves twenty presses on the last two words but costs twenty-one on the first. With ABC and FGH, each word takes two presses. For example, print ABC, then D.',663,z=13.1)
cap(677,'We checked all 153 two-stamp boxes. Every path to fewer than 54 presses has to go above 54 first. A printer that refused any temporary loss would be stuck. This proof has its own rules. It does not explain the processor timings.',716)
refs(('Check the boxes',NEW+'moves.py'),('Printing rules','bridge/PROOF.md'),('Spare space',33),('Return to the processors',36))

# 30. Distinguish the distance to *any* improvement from the price along a path.
page('IV    /    Mathematics','How many stamps must we replace?')
body(131,'Fill the box with the most frequent whole four-letter words. Every order has positive copy counts. Count how many different words contain a particular pair of neighboring letters. Repeating a word does not change that count.',200,z=14)
sub(231,'Start with the most frequent four-letter words as whole stamps')
for j,(pair,words,col) in enumerate([('AA',['AAAA','AABB'],BLUE),('AA',['AAAA','AABB','CCAA'],RED)]):
    x=L+274*j
    box(x,251,254,130,[LIGHT,ROSE][j],3)
    for a,word in enumerate(words):
        dy=316+(a-(len(words)-1)/2)*35
        p.curve(x+63,316,x+159,dy,col,1.1,True)
        dot(x+159,dy,2.9,col)
        text(x+172,dy+5,word,M,15,INK)
    box(x+18,298,48,36,col,4)
    text(x+42,321,pair,M,16,PAPER,'center')
cap(405,'The stamp AA can print twice in AAAA. On the left it saves three presses on one copy of each word, the same as a whole-word stamp. A third word makes a fourth saving possible.',440)
h(462,'If no pair occurs in more than two words')
body(491,'Whenever a cheaper box exists, one exists that replaces at most two of the starting stamps. We may still have to lose ground along the way. The printer on page 29 needs both replacements.',550)
h(581,'Allow a third word per pair')
body(606,'Now there are orders of arbitrarily large size where every cheaper box replaces every stamp. One proof guarantees a 1,440-place example with a loss of at least 79 extra presses somewhere along every path. The next page gives a stronger example.',671,z=12.95)
cap(680,'Those orders use a growing alphabet and unequal numbers of copies. Give every word the same number of copies and five replacements suffice to find a saving whenever one exists, even without a limit on shared pairs.',716)
refs(('Full argument','bridge/PROOF.md'),('Other word lengths','bridge/LENGTH.md'),('What changes with space',33))

extension.barrier(p)
decisions.cuts(p)

# 33. Exact thresholds for chosen endpoints.
page('IV    /    Mathematics','How much empty space is enough?')
body(132,'Lend the printer a third place. It can bring in FGH before letting go of ABCD. That one change lets it reach 48 presses without ever exceeding 54.',188,z=14.3)
sub(212,'The same order as page 29    /    Presses after each move')
for a,(name,col,opt) in enumerate([('Two places',RED,'direct'),('One extra place',TEAL,'spare')]):
    y=258+52*a
    text(L,y,name,F,11.8,col)
    for j,t in enumerate(toy[opt]):
        x=204+107*j
        if j:
            p.arrow(x-81,y-4,x-27,col)
        text(x,y+1,str(t['cost']),T,21,col,'center')
cap(348,'The printer gives the extra place back. The count climbs from 34 to 48, but never goes above the starting count. Each number prices the whole order with the stamps then on hand.',385)
h(405,'When can one spare place fall short?')
body(433,'Start with whole four-letter words. Pick a final box of the same size that takes no more presses. Count the original stamps missing at the end. The route may take more moves. Through six replacements one spare always works. For exactly seven, two may be necessary and always suffice.',513,z=13.05)
rows=[]
for key,name in [('seven','Seven changes'),('eight','Eight, restricted')]:
    a=m[key]
    rows.append([name,*map(n,[a['start'],*a['peaks'],a['end']])])
p.table(543,[L,200,282,375,475,X],['Example','Start','No spare','One spare','Two spares','End'],rows,h=27,z=11.8)
cap(622,'The middle columns show the lowest possible peak, including the start. A move can add one stamp, remove one or do both. In the first row one spare still leaves us one press over.',652)
body(659,'The second row adds a condition. In a shortest final printing, no two words we removed use the same two different new stamps, even in reverse order. With that restriction one spare works through seven changes. At eight we can need two. Two suffice.',715,z=12.55)
refs(('Seven changes','seven/PROOF.md'),('The restriction','eighth/README.md'),('Exact paths',NEW+'moves.py'))

# 34. External engineering data, with distinct units and denominators.
page('IV    /    Circuit data','What happened with words from circuits?')
body(132,'Would these obstacles appear in data supplied by someone else? We took 20 public circuit designs from EPFL and wrote their logic as tables. Four bytes from a table became a four-letter word. Groups of 32 tables made our main orders. We regrouped the same tables in blocks of 64 for a second check.',205,z=13.7)
cen=m['census']
sub(230,'12,616 overlapping cases    /    Boxes with seven or eight places')
for j,(v,lab,description) in enumerate([
    (cen['cases']-cen['improvable'],'Already best','No cheaper box existed.'),
    (cen['improvable']-cen['need_spare'],'Room enough','We could reach a saving without extra space.'),
    (cen['need_spare'],'One spare needed','Every path to a saving needed a spare or a loss.')]):
    y=272+j*45
    text(113,y,n(v),T,22,[INK,TEAL,RED][j],'right')
    text(132,y-2,lab,F,11.3,INK)
    text(259,y-2,description,H,11,MUTED,limit=310)
    rule(L,y+14,X,y+14,RULE)
cap(396,'All 2,948 possible first savings were within three replacements. In 30 cases the cheapest box needed seven or eight, yet every step could save presses. All 16 obstacles came from three designs in the larger blocks. The 8,416 primary cases had none.',444)
h(472,'A separate test with a four-place box')
bar=m['bar']
for i,(name,seq,co) in enumerate([('Presses, four places',[j['cost'] for j in bar['direct']],RED),
                                  ('Presses, five places',[j['cost'] for j in bar['spare']],TEAL),
                                  ('Bits sent with spare',bar['frame_bits'],INK)]):
    y=513+32*i
    text(L,y,name,F,11.2,co)
    for j,v in enumerate(seq):
        x=222+102*j
        if j:
            p.arrow(x-78,y-4,x-24,co)
        text(x,y,n(v),T,15,co,'center')
body(608,'None of the first 8,425 groups of 16 tables needed a temporary loss. This group of 32 did. A spare stamp shortened the message enough to fit within 695 bits, the original number of zeros and ones. The reader needed 18 more logic cells and one more register. Across 37 cases, reading all updates took 192,054 simulated ticks. Sending just the final versions took 61,527.',714,z=12.85)
refs(('Circuit census','eighth/RESULTS.md'),('Encoded bits','bridge/PACKED.md'),('Reader traces','bridge/readers.json'))

# 35. Distinguish foresight from learning by identifying what the controller was told.
page('IV    /    Decisions over time','When is it wise to turn back?')
body(131,'So far the order has stayed the same. Now a printer with sixteen stamps gets new work for either 16 or 88 batches. It finds out which at batch 17. Then the old work returns for 24 batches. Each batch allows one trade costing one press. The printer must finish with its original box.',203,z=13.3)
turn=m['turn']
sub(222,'A 60.5% chance of a long order    /    What every best plan does')
box(L,240,W,135,INK,3)
for j,(missing,bill) in enumerate(zip(turn['missing'],[turn['before'],turn['after']])):
    x=62+265*j
    text(x,268,'Batch '+str(15+j),F,11.8,PAPER)
    for i in range(16):
        box(x+i*12.6,282,10,20,GOLD if i>=missing else DEEP,1)
    text(x,325,f'{16-missing} original stamps in the box',H,11.6,GOLD)
    text(x,352,f'{bill} presses'+(' plus one for the trade' if j else ' for printing'),T,13,PAPER)
body(406,'At batch 16 the printer puts back an old stamp. It must do more work today, but it is better prepared if the old order returns next. Forbidding any such retreat until the news raises the average from 19,635.5 by just 0.605 presses.',466)
cap(480,'The retreat is forced for a long-order probability strictly between 363/601 and 38/55. Even if we allow any final box, the retreat remains necessary at 60.5%. If we also remove the returning work, it ceases to be necessary.',530)
h(559,'Could the printer learn the odds?')
forecasts=json.loads(Path('crossing/all_paths.json').read_bytes())
risk,=[v for v in forecasts['risk'] if v['n']==16]
blind=Fraction(forecasts['blind'])
gain=blind-Fraction(risk['matched'])
loss=Fraction(risk['reversal'])-blind
body(588,f'In a separate test we planted a clue. A previous order of 28 batches meant a 90% chance of a long order. After 36 batches the chance was 10%. With 16 examples for each clue, learning saved {float(gain):.0f} presses on average over the best plan without the clue. Reverse the pattern and it cost {float(loss):.0f} extra presses.',666,z=13.05)
cap(683,'We calculated averages over possible outcomes. The Mac supplied 20 plans. The processor used past orders to estimate the odds and choose among them. A fixed machine could use that clue.',716)
refs(('Rules and proof','crossing/REVERSAL.md'),('All forecasts','crossing/all_paths.json'),('Learning experiment','crossing/README.md'))

# 36. Discussion and the burden of proof for the next test.
page('V    /    Discussion','What would change our conclusion?',dark=True)
body(136,'Could the programmable rival have won just because we let it use nearly all 2,400 logic cells? We tried smaller versions after the main test. One used 2,178 cells and still beat the evolving design in all 264 searches, using 15.21% fewer ticks in total.',231,z=14.85)
for j,(title,copy) in enumerate([
    ('Give the fixed processor the same knowledge.',
     'A machine with fixed wiring can still learn. Let it remember good ideas, choose several changes together and run equally well written code. On page 16, the way we wrote the program changed which processor read faster.'),
    ('Give each new circuit a separate test.',
     'Save the search again. Switch off only the newest contribution. Does the next useful design arrive later? Repeat this for at least two successive changes. An early lead can last a long time without growing.'),
    ('Put the work on the calendar.',
     'Count the jobs that arrive before the next change, time spent checking rejected ideas and the wait for new hardware. Then see which machine has delivered more correct work by the same date.')]):
    y=266+126*j
    rule(L,y-18,X,y-18,DEEP)
    text(L,y+2,f'0{j+1}',F,11,SKY)
    text(83,y+4,title,T,17,GOLD)
    body(y+31,copy,y+102,x=83,w=487,z=13.2)
rule(L,626,X,626,DEEP)
body(654,'The next test needs new tasks whose useful shortcuts cannot all fit at once. Can a processor choose which circuit to replace, use its new circuit to design the next one and finish more correct work by the deadline?',718,z=13.65)
refs(('Smaller rivals',changes.SNAP+'ring/folded/README.md'),('Schedule comparison',12),('Methods',38),('Evidence archive',43))

extension.scope(p)

# 38. Primary design and selection.
page('Methods    /    Search','Which answers counted?')
body(131,'We drew 96 starting rules from the 208 left after practice. Puzzles showed where the lights ended after several steps, with deliberate errors. The 256 ways to light the ring include rotations of one another. They are related inputs to one test.',201)
h(230,'A fair race and a useful result')
body(257,'We ran the two copies of a simulated PicoRV32 processor in random order. Allowed to finish, both had to agree on every guess, score and decision. Software worked on several lights at once without using the custom circuit.',318,z=13.05)
body(338,'A new rule had to be the only best fit, with at most 512 wrong lights in 2,048 positions across 256 starting rings. We checked the rule circuit for every legal input. We tested the whole processor in simulation. It had to fit and save at least 5% across two further searches. We judged all three competitors by that same design.',416,z=12.95)
sub(443,'Run 10012    /    Most space used and slowest predicted clock across layouts')
area=d['supplement']['area']
rows=[]
for k,desc in [('empty','Original'),('216','Rule 216'),('104-216','Rules 216 and 104'),('all','Programmable')]:
    a=area[k]
    rows.append([desc,n(a['cells']),n(a['ff']),f"{a['mhz']:.1f}"])
p.table(474,[L,289,410,X],['Circuit','Logic cells','Registers','Clock in MHz'],rows,h=20,z=11.05)
cap(581,'Logic cells compute and registers hold values. We tried three layouts on the ECP5-25K. Each had to fit 2,400 cells, 650 registers and 16 memory blocks with no signal processing units and reach 25 MHz internally. We left external pins unconstrained.',622)
body(642,'We divided the saving in each pair by 500,000 and took the mean. We resampled whole pairs 20,000 times for the middle 95% interval. Its lower end exceeded our 4% target. The interval is approximate because we drew starting rules without replacement. It describes time saved on this puzzle. The later comparisons are exploratory.',719,z=12.55)
refs(('Frozen rules','ring/protocol/confirmatory.md'),('Machine sizes','ring/tables/routes.csv'),('Analysis',NEW+'search.py'))

# 39. New schedule and checks. Actual costs and projections have different units.
page('Methods    /    Pulse II','Did it read more digits correctly?')
body(129,'Pulse II had to beat the original reader on all three checks. It also had to finish within two percentage points of a rival that chose four rules at once. It met the second condition. It failed the first.',187,z=13.9)
rows=[]
for k,st in [(OPT,'validation'),(OPT,'test'),(SEM,'test')]:
    a=ep[k]['quality']
    if st=='validation':
        a=a['validation']
    check = checks[k]['pulse2'][st]
    rows.append([('Optical' if k==OPT else 'Semeion')+' '+st,*[n(a[j]) for j in ('n','before','after','gain','loss')],n(check['pooled'])])
p.table(213,[L,210,276,332,409,493,X],['Check','Drawings','Before','After','Errors fixed','New errors','Rival'],rows,z=11.1,h=23)
cap(311,'Before, after and rival count correct answers. The rival tried all 70 sets on the same 512 practice drawings at once. We fitted fresh reference pictures for Semeion. These checks cannot establish performance on new writers.',352)
h(378,'What if a practice drawing showed up again?')
body(404,'Turning pictures into black and white made 88 Optical test drawings match earlier grids. We excluded them as a check. On the remaining 1,709 drawings, correct answers rose from 1,319 to 1,321. The tiny gain still hid 44 errors fixed and 42 new errors.',465,z=13.0)
h(500,'How we timed the original programs')
body(526,'Each round reads 32 drawings and scores the remaining rules on 128 practice drawings. We matched every output before joining saved runs. We added 8,193 ticks to load the final program, then divided total ticks by 25 million. Skipping the restarts saved 34,164 ticks on the original processor.',599,z=12.9)
body(624,'We added seconds on the Mac to generate, check and lay out each circuit and write its file. We assumed no overlap or transfer delay. Charging for transfers at 1, 10 or 100 MB per second hurt early builds further. We excluded energy, labor, downtime and physical input costs.',680,z=12.55)
cap(699,'Size matters too. Lowering the limit from 2,400 to 2,300 cells after the test leaves all eight plans in play and excludes our 2,303-cell rival. Other fixed designs may fit.',719)
refs(('Check every drawing',REVIEW+'handwriting.py'),('Who saw which inputs',REVIEW+'handwriting.json'),('Costs',NEW+'schedules.py'))

# 40. State model limitations, a negative result and proof ideas.
page('Methods    /    Two checks','What changed the result?')
h(134,'On the ring, did the second circuit help with the third?')
ch=r['chains']
body(162,f'Yes. When we let the searches finish, 88 sequences passed all three design checks. Only 85 of these also belonged to the 88 on-time programmable successes on page 6. Switching off the second circuit alone cost {n(ch["g3_saved"])} ticks across the 88 third searches. The programmable rival still won all 264 full searches.',236,z=12.95)
body(254,'At 25 MHz the circuit saves 0.243 seconds per 96 searches over software. Recovering 938.56 seconds of setup takes 3,859 repeats with free switching and no saved answers. The same searches took just 0.622 milliseconds in warmed C code on the Mac, excluding input and output. The circuit projection is 1.217 seconds.',343,z=12.5)
rule(L,346,X,346)
h(380,'Why did changing the program change the winner?')
body(407,'We timed one batch after each of three choices on two collections and on blank grids. We removed search work. One program contained routines for both devices. The new circuit read fastest with the digit kept separate. Its rival was fastest with 24 bits. All answers agreed.',482,z=12.95)
sub(508,'Where we put the digit and score    /    Time saved per 32 drawings')
p.table(533,[L,431,X],['Method','Faster processor','Ticks saved'],[
    [label0,who,n(abs(timing['comparisons'][method]['serial_minus_wired'][0]))]
    for label0,who,method in [('Leave four bits for the digit','New circuit','pack4'),
        ('Leave 24 bits for the digit','Programmable','pack24'),
        ('Keep the digit separate','New circuit','direct')]],h=22,z=11.5)
body(633,'A bit holds a zero or a one. Both devices can store a digit in four bits, but they return scores in different places. Moving the score costs time on 320 comparisons per batch. Leaving 24 bits instead of four swung the lead by 4,480 ticks every time. We excluded startup, program changes and builds.',710,z=12.9)
refs(('Ring data','ring/tables/summary.json'),('Mac timing',changes.SNAP+'ring/results/native.py'),('Reading times',REVIEW+'matched/results.json'),('Program and checks',REVIEW+'matched/README.md'))


# 41. A second price list and a deliberate adverse example.
page('Methods    /    Original programs','How fragile was the timing estimate?')
body(128,'Here we keep the original programs, including the extra work on page 16. We repeated the programmable startup and the final program build. Before any extra reading, nine of 63 comparisons with early builds changed direction. That is seven plans times three sets of drawings times three layouts.',203,z=13.4)
h(228,'Which conclusions survived the second timing?')
body(256,'The original and programmable processors can both wait to build. Call their times A and B. For each early plan we found a weighted average of A and B that started cheaper and added no more time per batch in any gap. The smallest starting margin in that calculation was 0.187 seconds.',326,z=13.05)
body(341,'An average of 10 and 20 minutes lies between them. If an early plan takes longer than the average, the faster of A and B beats it. We can pick a winner if we know the workload. This calculation holds for the original programs. It cannot tell us who wins with the new code.',417,z=13.05)
sub(449,'Semeion    /    Layout 41    /    4,050 extra batches after choice two only')
test=volume[SEM]['layouts'][2]['repeat']
rows=[]
for label0,key in [('Original, kept running','continuous'),('Build after round two','2'),('Programmable, then one','programmable')]:
    rows.append([label0,*[f'{test[t][key]:.3f}' for t in ('matched_s','asymmetric_s')]])
p.table(481,[L,381,X],['Seconds from startup','Same program cost','Unequal program costs'],rows,h=24,z=11.2,head=9.7)
cap(586,'In the middle column, everyone pays the same amount of time to prepare the final program. On the right, only the programmable machine pays the repeat price. The other plans pay 1.437 seconds less.',636)
body(657,'We chose this example after seeing the times. A different charge for identical work made the early plan win on the right. Two timings cannot tell us how much a fresh build will vary.',716,z=13.7,face=T)
refs(('Second timing',SERVICE+'service.json'),('Exact comparisons',SERVICE+'service.py'),('Independent test',FIGURE+'tests/test_flagship.py'))

# 42. Selected literature on related but different questions.
lit = [
    'https://archive.fosdem.org/2023/schedule/event/rv_selfhosting_all_the_way_down/',
    'https://www.vut.cz/www_base/vav_priloha.php?prilohaID=278735&vavID=30754',
    'https://www.doc.ic.ac.uk/~wl/papers/08/tcad08ka.pdf',
    'https://www.cs.ucr.edu/~vahid/pubs/date05_warp_microblaze.pdf',
    'https://fp7-faster.eu/_docs/UGENT-SRCS-FPL2012.pdf',
    'https://ufdcimages.uflib.ufl.edu/UF/E0/05/59/87/00001/Wilson_D.pdf#page=67',
    'https://www.ijcai.org/proceedings/2024/425',
    'https://www.comp.nus.edu.sg/~tulika/date09.pdf',
    'https://arxiv.org/abs/2111.14030',
    'https://arxiv.org/abs/2501.06246',
    'https://github.com/lsils/benchmarks',
    'https://doi.org/10.24432/C50P49',
    'https://doi.org/10.24432/C5SC8V',
    'https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ITCS.2022.36',
    'https://doi.org/10.1287/opre.21.5.1071',
    'https://proceedings.neurips.cc/paper_files/paper/2018/file/73a427badebe0e32caa2e1fc7530b7f3-Paper.pdf',
]
page('References    /    Related work','What others have already shown')
body(126,'What we can add to this work is a direct comparison. We can replay the same search with a particular circuit switched on or off, then count the cost of building it.',163,z=12.8)
for i,(idx,tag,venue,detail) in enumerate([
    (6,'Cheng et al.   /   Automated CPU design from examples','IJCAI 2024',
     'Our first check covered one output of their QiMeng processor. The published and regenerated equations agreed until we deliberately changed a wire.'),
    (1,'Vasicek and Sekanina   /   Accelerators for genetic programming','EuroGP 2008',
     'Special hardware can speed up circuit design. That is a reason to test a changing design against a fast processor built once.'),
    (2,'Atasu et al.   /   CHIPS','IEEE TCAD 2008',
     'Choosing several new instructions together is an established alternative to choosing them one at a time. Page 7 tests that idea.'),
    (0,'Self-Hosting (Almost) All The Way Down','FOSDEM 2023 talk',
     'A RISC-V system ran tools to rebuild its own hardware. In our experiment the Mac ran the build tools. The simulated processor chose the rule.'),
    (5,'Wilson   /   Seiba, chapter 5','Florida dissertation, 2019',
     'Wilson proposed trying changes on programmable logic and removing the extra logic at the end. We timed two routes to one identical circuit.'),
    (7,'Huynh and Mitra   /   Runtime reconfiguration of custom instructions','DATE 2009',
     'Prior work schedules which instructions to load. Page 13 holds the final choice fixed while changing when the circuits are built.'),
    (4,'Davidson, Bruneel and Stroobandt   /   Dynamic circuit specialization','FPL 2012',
     'Hardware changes take time to pay back. Page 15 separates work that arrives before the next change from work that can wait.'),
    (9,'Lim et al.   /   A Partition Cover Approach to Tokenization','arXiv 2501.06246',
     'Choosing pieces that shorten a text resembles choosing stamps. The printing problem also limits how those pieces can change.'),
    (8,'Ohsaka and Matsuoka   /   Reconfiguration problems','arXiv 2111.14030',
     'Earlier work studies paths between good solutions under a loss limit. Our thresholds depend on the four-letter printing rules on page 29.'),
    (13,'Censor-Hillel et al.   /   Distributed Vertex Cover Reconfiguration','ITCS 2022',
     'Their Theorem 8 allows spare space while every edge stays covered. Our orders can cost more on some words if other savings pay for them.'),
    (14,'Smallwood and Sondik   /   Decisions with partial observations','Operations Research 1973',
     'How a decision depends on the odds has a long history. Our claim concerns the precise interval that forces the printer to turn back.'),
    (15,'Purohit, Svitkina and Kumar   /   Improving Online Algorithms via ML Predictions','NeurIPS 2018',
     'They study when to buy using a forecast. A reliable clue and a reversed one let us price the risk of planning for the wrong order.')]):
    y=173+i*46.1
    end=link(L,y,tag,lit[idx],10.45,BLUE)
    require(end-14<X-width(venue,H,9.95),('citation overlap',tag))
    text(X,y,venue,H,9.95,MUTED,'right')
    body(y+15.6,detail,y+31,z=11.45,lead=13.65)
refs(('Literature and objections',changes.SNAP+'research/prior_art.md'),('One-bit check','evidence/miter01/result.json'),('Replication notes','fixtures/qimeng-bit88/README.md'))

# 43. The reports remain individually readable, with one pointer per document.
page('References    /    Study archive','Fourteen reports behind this paper')
body(132,'These 14 reports contain 117 pages of experiments and proofs. They share data. Pages 16 and 40 compare reading programs. Pages 17 to 28 examine complete jobs. Page 41 tests the original program at different prices.',193,z=13.95)
sections = [
    ('First processor experiments','Why a fixed pair could beat repeated search'),
    ('Ring','The saved search and all 96 outcomes'),
    ('Changing workloads','How shortening the search changed the result'),
    ('Three upgrades','What the first list of instructions gave away'),
    ('Planning ahead','When an invention depends on an earlier one'),
    ('The fourth plan','How instructions could share hardware'),
    ('What the clocks missed','Two different answers with identical timing'),
    ('Six choices left','Which circuit connections mattered'),
    ('Pulse','When removing pixels changed an eight to a one'),
    ('Pulse II','Comparing four builds with one on handwriting'),
    ('One empty slot','When every first trade makes things worse'),
    ('The seventh stamp','The first job that can need two extra places'),
    ('The eighth stamp','A restriction on how new stamps work together'),
    ('One stamp comes home','Why a printer puts an old stamp back early')]
for x,txt in [(L,'Original report'),(231,'Where to look'),(536,'Pages')]:
    label(x,215,txt,BLUE,z=9.25)
for j,(key,(title,desc)) in enumerate(zip(REPORTS,sections,strict=True)):
    y=245+30*j
    if key in ('pulse','one-slot'):
        rule(L,y-20,X,y-20,TEAL,1)
    else:
        rule(L,y-20,X,y-20,RULE)
    link(L,y,title,BASE+doc(key),11.1,BLUE)
    text(231,y,desc,R,11.8,INK,limit=304)
    text(X,y,d['reports'][key]['pages'],F,11,INK,'right')
rule(L,649,X,649,RULE)
cap(677,'In pilot 693 a circuit met a deadline that software missed. The fixed design finished sooner. The next proposed change failed to qualify. That early result led us to test all three rivals.',715)
refs(('Companion study',extension.REV+'output/pdf/when.pdf'),('Reading programs',REVIEW+'matched/README.md'),('Pilot record','analysis/pairs.csv'),('All 14 studies',decisions.SNAP+'flagship/STUDIES.md'))

# 44. Release and attribution.
page('Reproduction    /    Research record','How to check the results',dark=True)
body(133,'Try the example on the cover first. Then switch the way the processor records a score. Can you make the other processor win?',194,z=14.6)
for j,(name,file,desc) in enumerate([
    ('Watch the race','output/replay.html','Try the rejected answer in run 10008.'),
    ('Try the figure','flagship/figure.html','Change the workload or the way scores are kept.'),
    ('Move the work','flagship/delivery.html','Allow one temporary return, then two.'),
    ('Change the odds','crossing/sixteen.html','Move from 60.3% to 60.5% and watch batch 16.')]):
    y=205+25*j
    link(L,y,name,changes.SNAP+file,12.2,SKY)
    text(218,y,desc,H,11.8,PAPER)
cap(308,'Download the linked HTML files and open them locally. The demonstrations replay saved data.',329)
rule(L,341,X,341,DEEP)
h(378,'From a copy of the repository')
for i,(cmd,desc) in enumerate([('make successor windows-traces journal-audit','Check the printed claims, scheduling calculations and recorded processor runs.'),
                                ('make successor-paper REPORT_PY=python3','Rebuild the PDF from the checked records with ReportLab 4.4.10.')]):
    y=413+61*i
    text(L,y,cmd,M,13.2,GOLD)
    text(L,y+23,desc,H,11.25,COOL)
body(534,'Use Python 3.10 or later and Poppler. We ran the simulations on a Mac with an M4 Pro and 24 GiB of memory. We checked the studies on saved runs. Later experiments added simulations and timed builds. No timing came from a physical board.',599,z=12.7)
rule(L,610,X,610,DEEP)
cap(635,'UCI data under CC BY 4.0. We made binary grids from Optical Digits (Alpaydin and Kaynak), Semeion (Tactile Srl) and Pen Digits (Alpaydin and Alimoglu). EPFL supplied the logic designs. The linked records describe the changes and licenses.',677)
cap(691,'Codex and its agents wrote and tested this work. Gemini Neon Extra High reviewed the 40-page draft and challenged the new analysis. We had no reader study and no independent peer review.',717)
refs(('Optical Digits',lit[11]),('Semeion',lit[12]),('Pen Digits',extension.J+'inputs/README.md'),('CC BY 4.0','https://creativecommons.org/licenses/by/4.0/'),('EPFL',lit[10]+'/tree/82d8cc6910419298e713a46644ed59fd3df53038'),('Project',REPO))

if __name__=='__main__':
    p.finish()
    OUT.with_suffix('.tmp').replace(OUT)
    print(OUT)
