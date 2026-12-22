"""The integrated research paper. Rebuild offline from the frozen synthesis record."""
from fractions import Fraction
import os
from pathlib import Path
import json
from .evidence import read, REPORTS
from .layout import (Book, INK, PAPER, WHITE, BLUE, TEAL, RED, MUTED, LIGHT, SEA, ROSE,
                     RULE, DEEP, COOL, GOLD, SKY, REPO, BASE, TITLE, L, X, W,
                     R, T, I, H, F, M, width, require)

# Make the embedded date repeatable across time zones and clean builds.
os.environ['SOURCE_DATE_EPOCH']='1797940800'  # 22 December 2026 UTC
OUT = Path('output/pdf/successor.pdf')
OUT.parent.mkdir(parents=True, exist_ok=True)
d = read()
s = d['search']
r = s['ring']
fork = r['fork']
c = d['circuits']
m = d['moves']
ep = c['edgepulse']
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


# 01. Thin traces share a starting point. Only the three endpoints are data.
page('A synthesis of fourteen reports',TITLE,dark=True,cover=True)
text(L,122,'Can a processor',T,53,PAPER,limit=W)
text(L,183,'help design its',T,53,PAPER,limit=W)
text(L,245,'own successor?',I,60,GOLD,limit=W)
body(297,'The processor searched faster with its new circuit. A programmable design beat it without changing a wire.',362,z=17.6,lead=23)
rule(L,372,X,372,DEEP)
sub(398,'One search    /    Clock ticks to submit the same answer')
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
    p.curve(58,531,121,y,co,1.4,True)
    rule(121,y,x,y,co,1.45)
    for j in range(1,4):
        dot(cx(100000*j),y,2.6,co)
    text(126,y-15,title,F,11.2,co)
    text(min(x+1,mark-12),y-15,n(fork[key]),T,16,co,'right')
    dot(x,y,6,co)
    dot(x,y,2.25,INK)
dot(58,531,7,PAPER)
dot(58,531,3,INK)
text(mark-9,423,'Deadline   500,000',F,10.1,COOL,'right')
text(58,557,'Start',H,10,COOL,'center')
cap(642,'The software run missed the deadline. We let a separate copy finish to learn when it would have answered. These are simulated search times. Building the circuits took additional time.',696)
link(L,725,'Read the findings',2,11.5,SKY)
link(214,725,'See the experiment',3,11.5,SKY)
link(409,725,'Check the evidence',27,11.5,SKY)

# 02. Abstract and navigation.
page('Overview    /    Abstract','What did the new circuit buy us?')
body(137,'Imagine giving a computer a task and a little space to build a tool. If the tool helps the computer design a second tool, should we keep rebuilding the computer?',211,z=17,lead=22.5)
body(222,'We tried this on simulated processors. In 96 paired searches, using a rule the processor had already found saved an average of 9.64% of the time allowed for the next search. Software delivered 82 acceptable answers on time. The new circuit delivered 84. A fixed processor built to run any of the 256 rules delivered 88. We could follow 88 cases through three searches each. The programmable processor finished first in all 264 searches.',319)
body(342,'We next asked a processor to read handwriting and choose a new circuit in four steps. We compared eight ways to schedule the builds. Waiting until the last step won. Even when we allowed extra reading between steps, one of two ways to wait always beat building early at the prices we recorded.',422)
body(455,'A separate mathematical study asks how much room a printer needs to change its stamps without adding work. When we start with stamps for whole four-letter words, one spare place always suffices for up to six changes. Seven changes can require two spare places.',533)
rule(L,549,X,549,RULE)
sub(573,'Choose a starting point    /    Page links are live')
for j,(num,title,detail) in enumerate([
    (3,'The experiment','How we tested whether one invention helped with the next'),
    (8,'The handwriting','What the processor gained and what it stopped seeing'),
    (11,'The new comparison','All eight schedules, starting with the same machine'),
    (16,'The mathematics','A printing problem you can solve with a pencil'),
    (21,'The implications','What would change our conclusion')]):
    y=602+j*28
    text(L,y,f'{num:02}',F,10.5,BLUE)
    link(71,y,title,num,11.1,TEAL)
    text(220,y,detail,H,10.9,INK,limit=350)
cap(736,'The studies share data and methods. We do not count the reports as independent trials.',737)

# 03. Anchor in the real saved state and one specific rule.
page('I    /    The experiment','Two copies at the starting line')
body(133,'In the experiment on the cover, a ring of eight lights changes one step at a time. Each light depends on its neighbors and its own history. The processor knows the first rule. From examples, it must work out which of 256 rules comes next.',196,z=14.2)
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
body(478,'We saved the machine just before it started to search. We restored it twice. Both copies held the circuit for rule 216. Only one could use it. We made every guess depend on that rule. This gave the circuit a chance to help each time. Software tried 221 of 256 candidates before time ran out.',547)
body(579,'Rule 104 passed the checks. It was the unique best match, it fit on the chip, and the processor used it to finish two further tests in 552,438 ticks instead of 666,678.',636)
body(674,'Who built what? The simulated processor chose the rule. A Mac translated it into a circuit, checked its logic and prepared the chip files. We never ran a physical chip.',715,z=12.4,face=H,col=MUTED)
refs(('Saved runs','ring/tables/work.csv'),('What counted as success',22),('Full study',doc('ring')))

# 04. One glyph per assigned lineage, full denominator including failures.
page('I    /    The experiment','How often did the shortcut help?')
body(133,'We repeated the comparison on 96 different sequences of rules. We set a budget of 500,000 clock ticks for each search. A tick is one beat of the simulated processor’s clock.',196,z=14.3)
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
h(473,'Most of the gain came before the deadline')
body(501,'Both copies produced an acceptable answer in time in 82 pairs. The circuit was faster in every one of those pairs. Only twice did the saving change whether we had an acceptable answer at the deadline.',558)
body(596,'We charged the full budget for a late or rejected answer. Across all 96 pairs, the average saving was 9.64% of the budget. The paired 95% interval ran from 8.78% to 10.46%.',649)
cap(681,'A fast mistake still counts as a failure. In run 10008 the circuit finished in 280,607 ticks, but more than one rule fit equally well and the proposed rule helped too little on the next tests. Both copies received the full charge.',719)
refs(('Every paired outcome','ring/tables/pairs.csv'),('How we handled ties',22))

# 05. All possible integer thresholds from actual traces.
page('I    /    The experiment','What if we moved the deadline?')
body(133,'The same runs could tell a more dramatic story. Set the deadline near 322,000 ticks and the new circuit gets 52 more answers in than software. Set it where we agreed in advance and it gets two more.',197,z=14.1)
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
h(553,'There was a third machine')
body(581,'Its wiring stayed fixed. A setting let it run any of the 256 rules. It fit under the same size limit and finished first on every one of the 91 searches whose answers passed. At 500,000 ticks it had 88 successes, compared with 84 for the chosen circuit and 82 for software.',651)
cap(681,'The blue line can meet the others but never falls below them. We drew these curves after the experiment from complete runs. Changing the cutoff gives a new way to view those runs. It adds no new evidence.',720)
refs(('Recalculate every cutoff','ring/results/deadlines.py'),('Hardware and costs',22))

# 06. Planning totals are deliberately paired only within each study.
page('I    /    Planning','Could we have planned ahead?')
body(133,'Suppose a processor studies its own program and finds three jobs it does often. It builds a shortcut for the first. Now it can look for the second a little faster. What if the first list already told us all three?',196,z=14.3)
sub(225,'Simulated ticks spent choosing instructions    /    Lower is faster')
rows=[]
for lab,k,price in [('Three shortcuts','self','post_hoc_fixed'),('Four linked shortcuts','frontier','joint'),
                    ('Three shared instructions','shared','one_search')]:
    rows.append([lab,n(s[k]['staged']),n(s[k][price])])
p.table(252,[L,375,X],['Design problem','Search after each change','Plan together'],rows,h=30,z=12,head=10.2)
cap(381,'Read across each row. The first two include counting how often each job occurs. The third starts with those counts supplied. All three exclude the time to build hardware.',427)
h(464,'One shortcut really did use an earlier one')
body(492,'The fourth instruction in the middle row used the first as part of its calculation. Turning on the earlier circuits saved 3,772 ticks during the repeated searches. Software on the original processor still found the same final plan in one pass.',555)
body(590,'We tried a different test with eight filters. At the smaller hardware limit, changing the filter saved time while the program refined its two leading guesses. We skipped that step. The fixed machine finished sooner and kept all 384 choices on the artificial examples.',648)
body(681,'That shortcut changed nine of 36 choices on handwriting. Before making a search shorter, check which answers it changes.',714,z=13.4,face=T)
refs(('Three shortcuts',doc('self')),('Four linked shortcuts',doc('frontier')),('Shared instructions',doc('shared')),('Filters',doc('drift')))

# 07. A timing counterexample and a finite functional collapse.
page('I    /    Evidence','A clock cannot tell us which rule mattered')
body(133,'We built two puzzles. Both required the processor to test the same two finalists. In one puzzle, the third rule it had learned was part of the winning answer. In the other, it helped rule out a wrong answer.',193,z=14.3)
box(L,214,W,168,INK,2)
label(60,239,'One pair of puzzles    /    Eight ways to turn earlier shortcuts on or off',SKY)
for i,which in enumerate(('scalar','right')):
    y=279+i*38
    text(61,y,['Rule 44 wins','Rule 40 wins'][i],F,10.8,WHITE)
    for j,num in enumerate(d['clock_example'][which]):
        text(196+j*50,y,n(num),M,10.65,[GOLD,SKY][i],'right')
rule(60,332,551,332,DEEP)
text(61,360,'Read down each column. The two searches took exactly the same number of ticks.',H,11.1,COOL)
body(410,'The finalists agreed on the first eleven examples. We changed the last answer and reversed the order of guesses so the wrong candidate always failed last. All 32 pairs matched on all 26 timing checks. With equal odds, those times alone cannot beat a coin toss.',481)
h(515,'Even counting the choices can mislead')
body(545,'In a separate experiment, the processor chose connections for a new circuit. At one point it could still set its switches in over two billion legal ways. But only five positions could affect a path through the circuit. We checked every combination of those five.',608)
for i,(val,txt) in enumerate([(n(c['six']['legal_settings']),'legal settings'),('6','different maps'),('4','maps the test could tell apart')]):
    x=[42,274,405][i]
    text(x,654,val,T,24,BLUE)
    text(x,674,txt,H,10.5,MUTED)
cap(706,'Five of six runs finished. In our 25 MHz model, rebuilding cost an extra 26.52 seconds per completed run on average against a fixed programmable rival.',725)
refs(('Why the clocks match',doc('clocks')),('Which switches still mattered',doc('six')),('Graph check','rewire/CONTRACTION.md'))

# 08. Plot only the measured mask. A slash marks a pixel the program ignored.
page('II    /    Handwriting','How an eight became a one')
body(135,'Someone wrote an eight. The processor agreed. On separate practice drawings it chose four rows to ignore, one at a time. When we showed it this eight again, it read one.',199,z=15.1)
example=c['pulse']['example']
for j,(key,txt,col) in enumerate([('before','All 64 squares',INK),('after','32 squares left',RED),('exact','35 chosen squares',TEAL)]):
    view=example[key]
    x=L+j*184
    text(x,224,txt,F,11.7,col)
    for i in range(64):
        u,v=divmod(i,8)
        xx,yy=x+v*19,244+u*19
        use=view['mask'][u][v]=='1'
        bit=example['bitmap'][u][v]=='1'
        box(xx,yy,17.6,17.6,(col if bit else '#DFE7E9') if use else '#F6EFDF',1.5)
        if not use: rule(xx+5,yy+13,xx+13,yy+5,'#B8A98A',.9)
    text(x,430,'Reads '+str(view['prediction']),T,20,col)
cap(462,'A slash marks a square the processor ignored. This is the first Optical Digits test drawing the original rule got right and the four-row version got wrong.',495)
h(537,'The tie went to the lowest digit')
body(566,'The processor compares a drawing with a reference picture for each digit. Fewer differences mean a closer match. After four rows disappeared, the one, the four and the eight each had six differences. The tie rule chose one.',623)
body(654,'We later found exactly 35 squares that keep every decision of the original rule, even its mistakes. Each of those squares can change the answer on some input. Removing whole rows had thrown away information we needed.',707)
refs(('Original Pulse study',doc('pulse')),('Digit source','pulse/data/README.md'),('Why 35 squares suffice','pulse/README.md'))

# 09. The relationship of performance to quality.
page('II    /    Handwriting','The search got faster even with no clues')
body(132,'For the next study, Pulse II, we kept all 64 squares. The processor tried eight ways to pair them. Each pair added one point to a digit’s score if exactly one square differed from the reference. The lowest score still won.',192,z=13.9)
sub(220,'First round    /    Correct answers out of 128')
for i,(k,lab,col) in enumerate([(OPT,'Optical Digits',BLUE),('zero','Empty grids',TEAL)]):
    x=42+i*273
    text(x,252,lab,T,17,col)
    for j,score in ep[k]['first_scores']:
        y=277+17*j
        text(x,y+3,f'Rule {j}',H,10.1,MUTED)
        box(x+42,y-5,160,8,'#E3E9E8')
        box(x+42,y-5,160*score/128,8,col)
        text(x+234,y+3,score,F,10.6,col,'right')
body(443,'Rule 2 beat rule 3 by one answer. Then we erased every drawing and reference picture and set every answer to zero. Every rule tied. Pulse guessed zero on every drawing and got a perfect score.',504)
h(540,'The next search saved 76,800 ticks in both cases')
body(568,'Each winner became part of the circuit that tested the remaining rules. Each search compared 128 pictures with ten reference digits. The new circuit saved 60 ticks over its predecessor on each of those 1,280 comparisons.',626)
body(653,'We traced the gain to a calculation the program could skip. After we rewrote the loop, the saving fell to 39 ticks per comparison. Measuring speed alone could never have told us whether Pulse was reading better.',711)
refs(('Follow the instructions','edgepulse/ticks.py'),('Check the answers',23),('Pulse II',doc('pulse-ii')))

# 10. The matched-terminal comparison with the programmable alternative.
page('II    /    Handwriting','Four builds or one?')
body(134,'Each of the first three circuits saved about three milliseconds on the next search. Building one took seconds. We tried making all four choices on a programmable processor and building only its final design.',198,z=14.5)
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
body(432,'Both processors chose the same rules in the same order. Even the files to configure the chip matched byte for byte. The final program, saved state and run log matched too.',486)
sub(520,'Time to the same final circuit    /    Seconds after startup')
rows=[]
for k,lab in zip(cases,names):
    fees=ep[k]['cost']
    rows.append([lab,*[f'{fees[mtd]:.2f}' for mtd in ('repeated_s','once_s','lead_s')]])
p.table(546,[L,286,438,X],['Collection','Four builds','Programmable, then one','Time saved'],rows,h=24,z=11.6)
body(646,'There is a catch. We changed the processor and the program as well as the build schedule. Could we get the same result simply by waiting, with the machine we already had?',708,z=14.6,face=T)
refs(('Timing and file comparisons','edgepulse/TERMINAL.md'),('What the clock includes',23))

NEW = REPO + '/blob/dadc4ebd0691035cf55d70bd10d4b8fe6f4ce48d/flagship/'
q = plans[OPT]
# 11. Show the ten observed pieces behind the eight reconstructions.
page('III    /    New analysis','When should we build?')
body(134,'We went back to the original processor. After each of the first three rounds, it can keep its circuit or install every rule chosen so far. Software handles any rules still missing. Round four always ends with a final build.',201,z=14.2)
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
h(519,'One example shows how we counted')
v=q['plans']['2']['ticks']
body(549,f'Follow the gold numbers. We use the starting circuit for two rounds. Then we build the first two rules together and use that circuit twice. Those runs take {n(v-8193)} ticks. Loading the final memory adds 8,193 for a total of {n(v)}. We still owe two builds.',621)
body(638,'Three yes-or-no decisions give eight plans. We reconstructed each one from saved runs, restarting the program every round. We checked every digit prediction, score and choice against the original sequence. All 158 matched in each plan.',704)
refs(('Analysis plan',NEW+'PLAN.md'),('Recorded runs','edgepulse/evidence.zip'),('Calculation',NEW+'schedules.py'),('Independent check',NEW[:-9]+'tests/test_flagship.py'))

# 12. Use seconds here rather than a ratio so that a common final cost is visible.
page('III    /    New analysis','One build beat all seven alternatives')
body(134,'At layout seed 7, building after round two came closest. Even then the starting processor could finish the search long before the new circuit was ready.',198,z=15.1)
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
p.table(277,[L,251,351,471,X],['Build after round','Guest ticks','Total seconds','Guest ticks','Total seconds'],rows,h=25,hot=0,z=11.65,head=9.9)
cap(507,'Times start with the processor and program ready. All rows pay for the final build. Seconds combine measured build times with simulated work at 25 million ticks per second.',551)
h(580,'What happened to the time we saved?')
lead=q['routes'][0]['arrival']['123']
body(610,f'On Optical Digits, building every round cut {n(lead["ticks_saved"])} ticks, about 24.5 milliseconds. The three early builds took another 36.31 seconds. Across all eight plans, no early build brought even one of the 158 outputs forward.',673)
cap(695,'Waiting won on both collections and the empty grids at all three layout seeds. On Semeion at seeds 19 and 41, building after round one came second. Page 10 used a different processor.',717)
refs(('All results',NEW+'schedules.json'),('Model and exceptions',23),('Check the arithmetic',24))

# 13. Actual units on both scales. An exact tie at each boundary.
page('III    /    Sensitivity','How cheap would a change have to be?')
body(134,'Suppose every early build took the same time. Give it a price in clock ticks. Add the price once for each early build. Now the eight rows on page 12 tell us which plan wins at any price.',198,z=14.2)
sub(226,'Optical Digits    /    Best of eight plans at each hypothetical price')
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
cap(456,'The red strip magnifies a span of just 21 ticks, less than a millionth of a second. Two early builds win inside it. The plans tie at each boundary. This precision comes from the model.',502)
h(532,'Where the saving disappears')
body(563,'Building only after round two saves 402,572 ticks. That buys 16.103 milliseconds. A longer pause wipes out the saving. Our actual build took 8.63 seconds, more than 500 times as long.',628)
body(650,'For Semeion, two early builds win for just 15 ticks of the price scale. And the best two rounds change to two and three. A schedule can depend on details as small as these.',710)
refs(('Exact prices and ties',NEW+'schedules.json'),('Which costs change',23))

# 14. Vary time of use rather than total workload.
page('III    /    Sensitivity','When the work arrives matters')
body(135,'Say a school has a stack of handwritten forms. Will the machine read them tomorrow, after it has learned all four rules? Or must it start reading today, between lessons?',201,z=15.3)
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
cap(448,'Dots mark choices. Each group of three lines stands for an equal amount of extra reading. We kept the training examples and the order of the choices fixed.',486)
h(519,'When could an early build beat the original?')
for j,(k,name) in enumerate(zip(cases,names)):
    count=plans[k]['routes'][0]['extra_batches_to_tie_or_beat']['2']
    x=L+268*j
    text(x,570,n(count),T,32,BLUE)
    text(x+89,568,name,F,11.4,INK)
body(606,'Add this many batches of 32 drawings in each gap. Building after round two just beats waiting on the original processor with restarts. It still loses to the programmable processor on the next page.',663)
cap(686,'We repeated the cost of reading the same drawings already in memory, using seed 7. We have no measurement of a school, a live queue or new drawings arriving at that rate.',710)
refs(('Service calculation',NEW+'schedules.py'),('Other ways to run the program',23))


# 15. Arbitrary nonnegative amounts in each gap, costs held fixed.
FIGURE = REPO + '/blob/1e7a0944c08c1a5665f143b35f47242f3fcd5a42/'
SERVICE = REPO + '/blob/aac2508b8e24ff83b5e3c9733477d9b0c090f1d8/flagship/'
volume=json.loads(Path('flagship/service.json').read_bytes())['cases']
page('III    /    A stronger test','Give the rival the same extra work')
body(131,'The early build beat one way of waiting. What if we let the programmable processor from page 10 read those same drawings and then build the same final circuit?',189,z=14.1)
sub(217,'Optical Digits    /    Starting from scratch at layout seed 7')
x=volume[OPT]
cold=x['layouts'][0]['cold']
data=[]
for key,lab in [('continuous','Original, kept running'),('2','Build after round two'),
                ('123','Build every round'),('programmable','Programmable, then one')]:
    data.append([lab,f"{cold['totals_s'][key]:.2f}",*map(n,x['service_ticks'][key])])
p.table(252,[L,285,380,472,X],['Strategy','Seconds','Gap 1','Gap 2','Gap 3'],data,h=25,z=11.45,hot=3)
cap(384,'Seconds include both startup and the final build, before adding any batches. The last three columns show ticks for each extra batch of 32 drawings after the first, second and third choices.',429)
h(459,'Which machine wins depends on when we start')
body(489,'Building the original processor costs less. Left running, it wins at first. At 864 extra batches in each gap, the programmable processor takes the lead. If both machines start ready, the programmable one wins with no extra batches.',551,z=13.05)
body(580,'Now compare the programmable processor with every plan that builds early. It finishes sooner before we add any work. It takes fewer ticks for each extra batch in every gap. No matter how we divide those batches, the early builds cannot catch it.',652,z=13.05,face=T)
cap(674,'We checked all seven early plans on both collections and on empty grids, at three layout seeds, with and without startup. This argument assumes the same programs, build prices and time per batch. Different work or faster circuits could change the answer.',715)
refs(('Try the figure',FIGURE+'flagship/figure.html'),('All ten plans',SERVICE+'service.json'),('Check the inequalities',SERVICE+'service.py'),('A second timing',25))

# 16. A change of model, and a complete hand calculation.
page('IV    /    Mathematics','Can a better design be out of reach?',dark=True)
body(134,'Now consider a separate mathematical question. If every change were free, could a shortage of space alone force a temporary loss?',202,z=15.2)
body(221,'Imagine a printer. Every letter is available. Each press prints one letter or one stamp. A stamp can hold any unbroken piece of a word, from two letters to the whole word. Print each word separately in the fewest presses possible. Trade one stamp at a time. After each trade the printer must still fill the order.',289)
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
body(598,'At first, fourteen copies take one press each. Ten take four each. Trading ABCD for FGH saves twenty presses on the last two words but costs twenty-one on the first. With ABC and FGH, every word takes two presses.',663)
cap(684,'We checked all 153 two-stamp boxes. Every route to a saving must go above 54. We have no evidence that this obstacle caused any of the delays in the processor tests.',711)
refs(('All boxes and checks',NEW+'moves.py'),('The model','bridge/PROOF.md'),('Spare space',18))

# 17. Distinguish the distance to *any* improvement from the price along a path.
page('IV    /    Mathematics','The third word changes the answer')
body(133,'Count how many different words contain a pair of neighboring letters. For example, AB appears in two words on the previous page. Printing seven copies of each still counts as two.',201,z=14.4)
sub(231,'Start with the most frequent four-letter words as whole stamps')
for j,(pair,words,col) in enumerate([('AB',['ABCD','ABCE'],BLUE),('AA',['AABB','AACC','AADD'],RED)]):
    x=L+274*j
    box(x,251,254,130,[LIGHT,ROSE][j],3)
    for a,word in enumerate(words):
        dy=316+(a-(len(words)-1)/2)*35
        p.curve(x+63,316,x+159,dy,col,1.1,True)
        dot(x+159,dy,2.9,col)
        text(x+172,dy+5,word,M,15,INK)
    box(x+18,298,48,36,col,4)
    text(x+42,321,pair,M,16,PAPER,'center')
cap(405,'Examples of how to count. The links alone do not tell us whether the job has a better box.',439)
h(462,'If no pair occurs in more than two words')
body(491,'Whenever a cheaper box exists, one exists that replaces at most two of the starting stamps. We may still have to lose ground along the way. The printer on page 16 needs both replacements.',550)
h(581,'Allow a third word per pair')
body(609,'We can make jobs as large as we like where the only cheaper box replaces every stamp. The proof guarantees a job where all 1,440 stamps must change to save one press. Every route costs at least 79 extra presses at some step.',671)
cap(693,'The construction uses more letters as the box grows. If every word has the same weight, five trades always suffice for an available gain, even without the limit on pairs.',718)
refs(('Full argument','bridge/PROOF.md'),('Other word lengths','bridge/LENGTH.md'),('Proof outline',24))

# 18. Exact thresholds for chosen endpoints.
page('IV    /    Mathematics','How much empty space is enough?')
body(133,'Lend the printer one place. It can bring in FGH before giving up either of the stamps it needs. Watch what happens to the number of presses.',185,z=14.5)
sub(212,'The same order as page 16    /    Presses after each move')
for a,(name,col,opt) in enumerate([('Two places',RED,'direct'),('One extra place',TEAL,'spare')]):
    y=258+52*a
    text(L,y,name,F,11.8,col)
    for j,t in enumerate(toy[opt]):
        x=204+107*j
        if j:
            p.arrow(x-81,y-4,x-27,col)
        text(x,y+1,str(t['cost']),T,21,col,'center')
cap(346,'The printer gives the borrowed place back. Its count climbs from 34 to 48, yet stays below the original 54. Our guarantee concerns that starting count.',384)
h(412,'The first change that can need two spares')
body(441,'Start with whole four-letter words. Pick an equally full box that costs no more to use. A move can add one stamp, remove one or do both. If at most six stamps change, one spare always works. At seven, two can be necessary and always suffice.',505)
rows=[]
for key,name in [('seven','Seven changes'),('eight','Eight, restricted')]:
    a=m[key]
    rows.append([name,*map(n,[a['start'],*a['peaks'],a['end']])])
p.table(543,[L,200,282,375,475,X],['Example','Start','No spare','One spare','Two spares','End'],rows,h=27,z=11.8)
cap(624,'The middle columns show the smallest possible peak, counting the start. In the first row, even the best route with one spare goes one press over.',660)
body(668,'Suppose some shortest final printing never uses the same two different new stamps on two departing words, in either order. Then one spare works through seven changes. At eight, two can be necessary and always suffice.',716,z=12.9)
refs(('Seven changes','seven/PROOF.md'),('The restriction','eighth/README.md'),('Exact paths',NEW+'moves.py'))

# 19. External engineering data, with distinct units and denominators.
page('IV    /    Circuit data','How often did we need that space?')
body(134,'We took 20 public circuits from EPFL and mapped them to small tables of logic. Four bytes from a table became a word. A block of tables became a print order. Now the circuits supplied the words and their frequencies.',206,z=14.3)
cen=m['census']
sub(231,'Out of 12,616 combinations of a block and a box size')
for j,(v,lab,description) in enumerate([
    (cen['cases']-cen['improvable'],'Already best','No cheaper box existed.'),
    (cen['improvable']-cen['need_spare'],'Room enough','We could reach a saving without extra space.'),
    (cen['need_spare'],'One spare needed','Every path to a saving needed a spare or a loss.')]):
    y=272+j*45
    text(113,y,n(v),T,22,[INK,TEAL,RED][j],'right')
    text(132,y-2,lab,F,11.3,INK)
    text(259,y-2,description,H,11,MUTED,limit=310)
    rule(L,y+14,X,y+14,RULE)
cap(400,'We tested boxes of seven or eight places, breaking ties in byte order. The blocks overlap. The four-place example below comes from a separate test of the same circuit collection.',444)
h(476,'One block of a circuit that shifts bits')
bar=m['bar']
for i,(name,seq,co) in enumerate([('Four places',[j['cost'] for j in bar['direct']],RED),
                                  ('Borrow a fifth',[j['cost'] for j in bar['spare']],TEAL),
                                  ('Bits in each frame',bar['frame_bits'],INK)]):
    y=513+32*i
    text(L,y,name,F,11.2,co)
    for j,v in enumerate(seq):
        x=222+102*j
        if j:
            p.arrow(x-78,y-4,x-24,co)
        text(x,y,n(v),T,15,co,'center')
body(617,'The extra stamp fits inside the same 695 bits because it shortens the message. Sending every intermediate version still takes time. In a separate test of 37 paths, the reader took 192,054 simulated ticks. Sending only the final versions took 61,527.',698)
refs(('Circuit census','eighth/RESULTS.md'),('Encoded bits','bridge/PACKED.md'),('Reader traces','bridge/readers.json'))

# 20. Distinguish foresight from learning by identifying what the controller was told.
page('IV    /    Decisions over time','When does it pay to take a step back?')
body(132,'A printer with sixteen stamps gets a new order for 16 or 88 batches. It learns which at batch 17. Then, after the order, the old work returns for 24 batches. The printer must finish with its original box. It may trade one stamp per batch for one press.',199,z=13.6)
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
body(406,'Putting back an old stamp makes today’s job harder. If the old work comes back next, the printer is a step ahead. At these odds, forbidding any move back toward the old box before the news costs just 0.605 presses on average.',477)
cap(489,'Exact result for this constructed job. The return is forced whenever the chance of a long order lies strictly between 363/601 and 38/55. Remove the returning job and the conclusion fails.',531)
h(563,'Can it learn which order to expect?')
forecasts=json.loads(Path('crossing/all_paths.json').read_bytes())
risk,=[v for v in forecasts['risk'] if v['n']==16]
blind=Fraction(forecasts['blind'])
gain=blind-Fraction(risk['matched'])
loss=Fraction(risk['reversal'])-blind
body(594,f'We made the length of the previous job a clue. With 16 training examples for each clue, using it saved {float(gain):.0f} presses on average over the best plan that could not see it. When the relationship reversed, using it cost {float(loss):.0f} extra presses.',655)
cap(686,'These are exact expectations rounded to presses. We supplied the clue and the legal actions. The learner estimated the odds. A programmable processor can do that too.',715)
refs(('Rules and proof','crossing/REVERSAL.md'),('All forecasts','crossing/all_paths.json'),('Learning experiment','crossing/README.md'))

# 21. Discussion and the burden of proof for the next test.
page('V    /    Discussion','What would change our conclusion?',dark=True)
body(138,'A new circuit helped the processor choose its next circuit. Across these studies we found no case where that advantage grew over generations and repaid the cost of rebuilding against the strongest fixed design we tested.',232,z=16.8)
for j,(title,copy) in enumerate([
    ('Give the fixed processor the same knowledge.',
     'It can remember every good idea. It can run the same learning program and plan several changes at once. If that gets it to the same place sooner, what we learned was how to use the machine we already had.'),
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
body(655,'The hardest test remains open. Give both processors new tasks whose useful shortcuts cannot all fit at once. Can one build a circuit, use it to design the next one and finish more correct work by the deadline?',719,z=13.7)
refs(('Experiment',3),('Schedule comparison',11),('Methods',22),('Evidence archive',27))

# 22. Primary design and selection.
page('Methods    /    Search','Which answers counted?')
body(130,'We fixed the Ring experiment before opening its test data. We drew 96 different starting rules from 208 available after development. Every search used the same family of rules. We added noise to the examples and hid the answers.',198)
h(230,'A fair race and a useful result')
body(258,'We ran the two copies of the simulated PicoRV32 processor in random order. Both copies had to agree on every proposal, score and decision when allowed to finish. The software copy used packed arithmetic. It executed no custom instructions in the search.',318,z=13)
body(343,'The chosen rule had to be new and uniquely best, with at most 512 wrong bits. We checked the logic over all operand pairs and required the whole design to fit. Using the new rule had to save at least 5% across two more searches. Each rival faced the same admission decision.',408,z=13)
sub(446,'Run 10012 and rivals    /    Largest size and lowest estimated clock')
area=d['supplement']['area']
rows=[]
for k,desc in [('empty','Original'),('216','Rule 216'),('104-216','Rules 216 and 104'),('all','Programmable')]:
    a=area[k]
    rows.append([desc,n(a['cells']),n(a['ff']),f"{a['mhz']:.1f}"])
p.table(474,[L,289,410,X],['Circuit','Logic cells','Registers','Clock in MHz'],rows,h=20,z=11.05)
cap(582,'Three placements on ECP5-25K, each limited to 2,400 cells, 650 registers, 16 memory blocks, no signal processing units and at least 25 MHz internally. External pins were unconstrained.',622)
body(643,'For each pair we divided the difference in charged ticks by 500,000. We took the mean and resampled whole pairs 20,000 times for the middle 95% interval. Its lower end exceeded the 4% target. The interval describes this task generator. The later comparisons are exploratory.',712,z=12.6)
refs(('Frozen rules','ring/protocol/confirmatory.md'),('Machine sizes','ring/tables/routes.csv'),('Analysis',NEW+'search.py'))

# 23. New schedule and checks. Actual costs and projections have different units.
page('Methods    /    Pulse II','Did it read more digits correctly?')
body(133,'Only on one of three checks. Even there, a gain of two hid a lot of change. The final rule fixed 44 mistakes and introduced 42 new ones.',183,z=15)
rows=[]
for k,st in [(OPT,'validation'),(OPT,'test'),(SEM,'test')]:
    a=ep[k]['quality']
    if st=='validation':
        a=a['validation']
    rows.append([('Optical' if k==OPT else 'Semeion')+' '+st,*[n(a[j]) for j in ('n','before','after','gain','loss')]])
p.table(212,[L,238,321,395,476,X],['Check','Drawings','Before','After','Fixed','New errors'],rows,z=11.5,h=23)
cap(314,'Before and after count correct answers. Five Optical test rows repeat an image used in design and one repeats a validation image. These previously studied collections give descriptive results.',358)
h(392,'How we priced every plan')
body(419,'Each round reads 32 drawings and scores the remaining rules on 128 labeled examples. The processor restarts with the choices so far. We checked ten combinations of round and installed rules per collection. We joined the recorded times only after matching every output.',486,z=12.95)
body(512,'Add the ticks for four rounds and 8,193 for the final memory load. Divide by 25 million. Add seconds on the Mac for each new circuit, including generation, proof, fault checks, synthesis, layout and packing. We assume no overlap or transfer delay. We exclude energy, physical inputs, downtime, labor and research costs.',592,z=12.95)
h(619,'Two ways to challenge the comparison')
body(647,'Skip the restarts when waiting. The recorded continuous run saved another 34,164 ticks and preserved all 158 outputs. Or charge for each new chip file at 1, 10 or 100 MB per second. That makes every early build less attractive.',711,z=12.95)
refs(('Quality checks',NEW+'circuits.py'),('Schedules',NEW+'schedules.py'),('Separate final use test','edgepulse/TERMINAL.md'))

# 24. State model limitations, a negative result and proof ideas.
page('Methods    /    Limits','What the checks can rule out')
h(139,'Did the second circuit help with the third?')
ch=r['chains']
body(169,f'Yes. Of the 91 accepted Ring histories, 88 also passed the third stage. Keeping the first rule on and switching off the second cost {n(ch["g3_saved"])} extra ticks in the third search across those 88. Yet the programmable circuit finished first in all 264 full searches. We made every candidate use the earlier rules.',248,z=13.3)
body(266,'Even against software, repeating all 96 second searches saves just 0.243 seconds per round at 25 MHz. The extra setup took 938.56 seconds. At full precision, it takes 3,859 rounds to recover that time with free switching.',328,z=13.3)
rule(L,357,X,357)
h(392,'Does the build schedule settle every race?')
body(420,'No. Charge both starting designs on page 10. Building every round now delivers the first 41 outputs earlier and the other 117 later. That first lead is a startup difference. The eight plans on page 12 all start on the same machine.',483,z=13.15)
body(509,'We also tried a lower limit after seeing the sizes. All eight plans fit in 2,300 logic cells. The 2,303-cell programmable rival misses it. Ruling out that one circuit leaves other fixed designs and software in play.',562,z=13.15)
rule(L,586,X,586)
h(618,'Why do two words and three differ?')
body(646,'With at most two words per pair, we can group the gains and losses of a better box into trades of at most two stamps. Some group must gain. With three, the proof links words in a graph. Changing only part of it breaks enough shared uses to erase the saving. The full proof gives the details.',717,z=12.65)
refs(('Three searches','ring/paper/ring.tex'),('Cold starts',NEW+'schedules.json'),('Pair proof','bridge/PROOF.md'),('Spare proof','seven/PROOF.md'))


# 25. A second price list and a deliberate adverse example.
page('Methods    /    A price check','Can a second timing change the winner?')
body(135,'We built the programmable processor a second time. It took longer. Using those startup times, nine of 63 comparisons with early builds changed direction. Did any early build now win the whole race?',193,z=14.1)
h(227,'There are two ways to wait')
body(256,'Call the time on the original processor A and the time on the programmable processor B. Both build only at the end. For each early plan, we found a weighted average of A and B that starts cheaper and adds no more time for a batch in any gap.',327)
body(345,'The faster of A and B can never take longer than that weighted average. So at least one beats the early plan, however many batches we add. Which one wins depends on the workload. This argument assumes we can choose with that workload in mind.',411)
sub(449,'Semeion    /    Layout 41    /    4,050 extra batches after choice two only')
test=volume[SEM]['layouts'][2]['repeat']
rows=[]
for label0,key in [('Original, kept running','continuous'),('Build after round two','2'),('Programmable, then one','programmable')]:
    rows.append([label0,*[f'{test[t][key]:.3f}' for t in ('matched_s','asymmetric_s')]])
p.table(481,[L,381,X],['Seconds from startup','Same compile price','Different compile prices'],rows,h=24,z=11.2,head=9.7)
cap(586,'In the middle column, every plan pays the repeat price for the same final program. On the right, only the programmable machine pays that price. The others pay 1.437 seconds less.',634)
body(659,'We picked this example after seeing the prices. The early build wins on the right because we changed the bill for identical work. Its circuit did not improve.',715,z=14,face=T)
refs(('Second timing',SERVICE+'service.json'),('Exact comparisons',SERVICE+'service.py'),('Independent test',FIGURE+'tests/test_flagship.py'))

# 26. Selected literature on related but different questions.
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
]
page('References    /    Related work','What others have already shown')
body(131,'Researchers have long asked computers to design hardware. The question here is what changes in the next search when the computer can use its previous answer.',186,z=14.3)
for i,(idx,tag,venue,detail) in enumerate([
    (6,'Cheng et al.   /   Automated CPU design from examples','IJCAI 2024',
     'We checked one published QiMeng output against a regenerated version. They agreed. A changed wire broke the agreement. That exercise covers one output of a processor.'),
    (1,'Vasicek and Sekanina   /   Hardware accelerators for genetic programming','EuroGP 2008',
     'Specialized hardware can speed the search for circuits. That gives a reason to compare a changing design with a strong accelerator built once.'),
    (2,'Atasu et al.   /   CHIPS','IEEE TCAD 2008',
     'Choosing several custom instructions together is an established alternative to choosing them one at a time. We put that idea to work on page 6.'),
    (0,'Self-Hosting (Almost) All The Way Down','FOSDEM 2023 talk',
     'A RISC-V system can run tools to rebuild its own hardware. Our saved searches ask how much time a particular inherited instruction saves.'),
    (5,'Wilson   /   Seiba, chapter 5','Florida dissertation, 2019',
     'Wilson proposed trying changes on programmable logic and removing the extra logic at the end. Our comparison measures who reaches the same final circuit sooner.'),
    (7,'Huynh and Mitra   /   Runtime reconfiguration of custom instructions','DATE 2009',
     'Scheduling which instructions to load is an established problem. We used recorded searches to compare eight schedules that led to exactly the same final circuit.'),
    (4,'Davidson, Bruneel and Stroobandt   /   Dynamic circuit specialization','FPL 2012',
     'A circuit change has to pay for itself during use. The handwriting study separates the work before the final circuit arrives from the work it does afterward.'),
    (9,'Lim et al.   /   A Partition Cover Approach to Tokenization','arXiv 2501.06246',
     'Our stamp box is related to choosing a vocabulary so a text takes fewer pieces to write. We also constrain how that vocabulary can change.'),
    (8,'Ohsaka and Matsuoka   /   Reconfiguration problems','arXiv 2111.14030',
     'Earlier work studies routes between good solutions under a temporary loss limit. Our thresholds depend on the specific four-letter printing rules on page 16.')]):
    y=197+i*58.7
    link(L,y,tag,lit[idx],10.65,BLUE)
    text(X,y,venue,H,10.2,MUTED,'right')
    body(y+19,detail,y+48,z=12.05,lead=15.3)
refs(('Literature and objections','research/prior_art.md'),('One-bit check','evidence/miter01/result.json'),('Replication notes','fixtures/qimeng-bit88/README.md'))

# 27. The reports remain individually readable, with one pointer per document.
page('References    /    Study archive','Fourteen reports behind this paper')
body(134,'These reports contain 117 pages of experiments and proofs. Several draw on the same data and programs. Each link opens the original report.',186,z=14.4)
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
refs(('Input file hashes',SERVICE+'evidence.json'),('Pilot record','analysis/pairs.csv'),('Evidence index','MANIFEST.md'))

# 28. Release and attribution.
page('Reproduction    /    Research record','How to check the results',dark=True)
body(137,'Start with the saved searches. They let you follow one decision without installing a circuit simulator. Then try to change the conclusion.',191,z=15.8)
for j,(name,file,desc) in enumerate([
    ('Watch the race','output/replay.html','Try the rejected answer in run 10008.'),
    ('Try the figure','flagship/figure.html','Change when the extra work arrives on page 15.'),
    ('Change the odds','crossing/sixteen.html','Move from 60.3% to 60.5% and watch batch 16.')]):
    y=216+31*j
    link(L,y,name,FIGURE+file,12.2,SKY)
    text(218,y,desc,H,11.8,PAPER)
cap(308,'Download the linked HTML files and open them locally. The demonstrations replay saved data.',329)
rule(L,341,X,341,DEEP)
h(378,'From a copy of the repository')
for i,(cmd,desc) in enumerate([('make successor','Check the archives, rebuild the numerical comparisons and test the printed claims.'),
                                ('make successor-paper REPORT_PY=python3','Rebuild the PDF from the checked records with ReportLab 4.4.10.')]):
    y=413+61*i
    text(L,y,cmd,M,13.2,GOLD)
    text(L,y+23,desc,H,11.25,COOL)
body(540,'Use Python 3.10 or later and Poppler. The original studies used a Mac with an M4 Pro and 24 GiB of memory. New comparisons reuse its saved circuit runs. Their times combine simulation with measured preparation costs.',595,z=12.7)
rule(L,610,X,610,DEEP)
cap(635,'UCI handwriting data, CC BY 4.0. E. Alpaydin and C. Kaynak supplied Optical Digits. Tactile Srl created Semeion. We converted the images to binary grids. The EPFL logic benchmarks supplied the circuit tables. The source notes record the transformations and licenses.',677)
cap(691,'Codex and its subagents wrote code, checked data and drafted this paper. Gemini challenged the design and interpretation. This project report has had no independent peer review.',716)
refs(('Optical Digits',lit[11]),('Semeion',lit[12]),('CC BY 4.0','https://creativecommons.org/licenses/by/4.0/'),('EPFL',lit[10]+'/tree/82d8cc6910419298e713a46644ed59fd3df53038'),('Project',REPO))

if __name__=='__main__':
    p.finish()
    OUT.with_suffix('.tmp').replace(OUT)
    print(OUT)
