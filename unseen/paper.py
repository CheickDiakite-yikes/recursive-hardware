"""An illustrated research note, generated entirely from checked observations."""
import json
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from .study import ROOT
from tools.record import require

def read(name):return json.loads((ROOT/(name+'.json')).read_text())

out=Path('output/pdf/clocks.pdf')
out.parent.mkdir(exist_ok=True,parents=True)
c=Canvas(str(out),pagesize=(612,792),invariant=1)
c.setTitle('What the clocks missed')
c.setAuthor('Recursive hardware research project')
ink='#142F3A'
green='#126457'
warm='#973C25'
pale='#E5EEE9'
paper='#FCFAF2'
line='#B6C4BF'
gray='#445D64'
H='Helvetica'
B='Helvetica-Bold'
P='Times-Roman'
I='Times-Italic'
repo='https://github.com/CheickDiakite-yikes/recursive-hardware/tree/main/unseen'
r=read('results')
main=r['main']
w=read('twins')['witness']
fault=read('fault')['results']
native=read('native')
audit=read('audit')
costs=read('costs')
ips=main['estimates']
require(costs['cumulative']==[-77,-34,109,433] and costs['uses_to_recover'][0]['n']==58,'schedule')
require(fault['skip/v8f1/wrong_id_correct_outputs']==32 and read('twins')['comparisons']==832,'diagnostic')
require(all(x['max_error']==0 for panel in r.values() for byv in panel['mechanisms'].values() for x in byv.values()),'prediction')
def fmt(n):return f'{n:,}'
def percent(x):return f'{100*x:.2f}%'


def text(x,y,s,size=12,font=H,color=ink,align='left'):
    c.setFillColor(HexColor(color));c.setFont(font,size)
    width=c.stringWidth(s,font,size)
    require((x+width if align=='left' else x if align=='right' else x+width/2)<591,f'overflow {s}')
    {'left':c.drawString,'right':c.drawRightString,'center':c.drawCentredString}[align](x,792-y,s)


def rect(x,y,width,height,col):
    c.setFillColor(HexColor(col));c.rect(x,792-y-height,width,height,fill=1,stroke=0)


def para(y,s,size=15,font=P,width=506,x=53,color=ink):
    for row in simpleSplit(s,font,size,width):
        text(x,y,row,size,font,color);y+=size*1.25
    require(y<748,'page overflow '+s[:30])
    return y


def begin(n,label,title,deck=''):
    rect(0,0,612,792,paper)
    rect(53,34,506,2,ink)
    text(53,54,'RECURSIVE HARDWARE    /    RESEARCH NOTE',9,B,green)
    text(559,54,label.upper(),9,B,ink,'right')
    text(53,105,title,35,P)
    if deck:para(135,deck,16,I,color=gray)
    rect(53,746,506,0.7,line)
    text(53,765,'21 DEC 2026     /     EXPLORATORY     /     SIMULATION',8.5,B,gray)
    text(475,765,'Code and evidence',9,B,green,'right')
    c.linkURL(repo,(360,20,479,40))
    text(559,765,f'{n}   /   5',10,B,ink,'right')


def sub(y,s):text(53,y,s,18,'Times-Bold')
def end():c.showPage()


begin(1,'Two histories','What the clocks missed')
y=para(143,'On the twelfth example the machines parted company. One chose rule 44. The other chose rule 40. Both stopped on the same tick.',20)
y=para(y+7,'Each machine had made three little rules and was looking for a fourth. Only one needed its third rule in the answer. We tried to tell which one by slowing down the old rules, one at a time and in every combination. The clocks agreed eight times.')
text(53,292,'ONE PAIR   /   TIME TO REPORT THE FOURTH RULE',10,B,green)
for j,label in enumerate(['All old rules in ordinary memory','All old rules in fast memory']):
    y=321+89*j
    text(53,y,label,13,B)
    for a in range(2):
        clock=[w['scalar'],w['right']][a][j*7]
        yy=y+20+a*21
        text(53,yy+3,'AB'[a],11,B)
        rect(76,yy-7,377,11,'#E3E4DD')
        rect(76,yy-7,377*clock/w['scalar'][0],11,[green,warm][a])
        text(559,yy+3,fmt(clock)+' cycles',12,B,ink,'right')
para(492,'Recorded scalar searches in pair 00. Each machine returned to its own saved state before every timed search. Both had the same old rules. Their final problems differed.',11,H,color=gray)
sub(563,'What did the machines save?')
para(591,'Both tried the same two guesses. Each spent twelve examples on the guess it would throw away. In one machine the newest rule helped make the answer. In the other it helped make the mistake.')
rect(53,651,506,75,pale)
para(675,'We found a small reward for keeping earlier work close. A fixed programmable processor could earn all of it. The extra savings that looked like compounding had a local explanation.',14,P,478,67)
end()

begin(2,'The test','New rules for both machines','Imagine eight rooms and four keys. The same key can send you to a different place depending on which room you are in.')
y=para(195,'A rule lists the destination for each of the 32 ways to start. During development each key sent the eight starting rooms to eight different rooms. Every new test rule broke that pattern. At least two rooms now shared a destination for one key.')
sub(282,'How one rule becomes a candidate for the next')
for i,(label,small) in enumerate([('Older rule','optional'),('Fresh map','choose 1 of 2'),('Fresh map','choose 1 of 2'),('Older rule','optional')]):
    x=53+i*132
    rect(x,306,110,57,pale if i in [0,3] else '#F3E5D9')
    text(x+55,330,label,13,B,ink,'center')
    text(x+55,349,small,11,H,gray,'center')
    if i<3:
        rect(x+112,333,15,1,ink)
        text(x+122,338,'>',12,B)
y=para(391,'A guest program sees the starting room, a sequence of six keys and the room reached at the end. It gets twelve such examples. The program tries candidates in a shuffled order. A wrong prediction ends a trial. The first survivor must report its entire table before the answer key opens.')
y=para(y+5,'After a full check the program tries all 32 inputs on the installed rule. It then serves 32 new sequences of twelve keys. The next problem stays hidden until the job is done.')
sub(553,'One processor, twelve programs')
y=para(580,'All programs ran on the same simulated RISC-V processor. It can combine whole tables and keep four rules nearby. Both sides could store the old answers as ordinary data. One program kept them in the fast slots. Its closest rival filled the slots anew at each search.')
para(y+5,'On 64 fresh histories, every program found the same verified answers. Only '+str(main['chains'])+' histories used the newest rule in every winning design. Faster work never changed a winner.',15,I,color=green)
end()

begin(3,'The misleading signal','A wrong guess counts, too','How much sooner did the search finish when we switched the newest rule back on, leaving every earlier rule available?')
text(53,199,'GENERATION',10,B,gray)
text(175,199,'SCALAR SEARCH',10,B,green)
text(386,199,'WHOLE TABLES',10,B,warm)
for j,g in enumerate((2,3,4)):
    yy=237+j*49
    text(56,yy,str(g),21,P)
    for v,x,col in [(0,175,green),(6,386,warm)]:
        avg,lo,hi=ips[f'{v}/{g}/latest']
        rect(x,yy-11,avg*2000,10,col)
        text(x+avg*2000+6,yy,percent(avg),12,B,col)
        text(x,yy+16,percent(lo)+' to '+percent(hi),10,H,gray)
para(388,'Means over 64 histories. The ranges are paired 95% bootstrap intervals. These are two separate ways of measuring the search, with every other rule held fixed.',11,H,color=gray)
sub(459,'The surprise in the arithmetic')
y=para(488,'In the fourth scalar search, using old rules together saved '+percent(ips['0/4/additive'][0])+' of all-off time beyond adding their separate savings. Even when we arranged for no winning answer to use an old rule, the extra saving was '+percent(r['flat']['estimates']['0/4/additive'][0])+'.')
rect(53,549,506,51,pale)
text(306,581,'Extra cycles saved per two-parent trial  =  51 + 24 × examples checked',15,'Times-Bold',green,'center')
m=main['mechanisms']['0']
lost=sum(i['losers'] for i in m.values())
total=sum(i['interaction'] for i in m.values())
y=para(628,f'We wrote down this prediction before the test. It missed by zero cycles. Rejected guesses accounted for {fmt(lost)} of the {fmt(total)} extra cycles in the primary sample, about {lost/total:.0%}. With whole tables, the extra saving vanished. Both programs used the very same old rules.')
para(y+3,'The formula describes these compiled loops. It is no general law of learning.',13,I,color=gray)
end()

begin(4,'A deliberate fault','Right answer, wrong history','What would we have believed if we had checked only what came out?')
y=para(180,'We built 32 pairs like the one on page one. Both guesses agree on the first eleven examples. The last example settles it. A tries rule 40 before 44. B tries them in reverse. Both use the first old rule. Rule 44 also uses the third, while 40 uses the second.')
y=para(y+4,'Across 832 matched comparisons, all recorded aggregate times, instruction counts and memory counts agreed. Reading the order of the guesses revealed the difference.')
sub(340,'Replace rule 3 with rule 2')
for i,(label,desc) in enumerate([
    ('After the first guess','A lost its answer in all 32 cases. B kept its answer and its entire trace. The fault reached A just when it needed rule 3.'),
    ('Before the first guess','B called its first guess rule 44. Under the fault that guess now did exactly what rule 40 should do. It passed every output check in all 32 cases. The independent check of the history caught the wrong name each time.')]):
    yy=367+i*102
    rect(53,yy,4,77 if not i else 97,[green,warm][i])
    text(68,yy+13,label,14,B,[green,warm][i])
    para(yy+37,desc,14,P,484,68)
sub(607,'The eighth guess in pair 29')
y=para(634,'In A the eighth guess matched all twelve examples. It was wrong in 28 of the 32 room and key combinations. The machine refused to install it.')
para(y+4,'These pairs were built to expose a blind spot. They tell us that timing can hide ancestry. They cannot tell us how often that happens in the world.',14,I,color=gray)
end()

begin(5,'Costs and scope','What did it buy?','Keeping the rules cost 77 extra cycles at first. It drew ahead on the third job. After four jobs it had saved 433 cycles, or 17.32 microseconds at the agreed clock, against reloading them.')
text(53,206,'COMPARISON WITH KEEPING RULES IN PLACE',9,B,gray)
text(422,206,'WINS / 64',9,B,gray,'right')
text(555,206,'MEAN SAVING',9,B,gray,'right')
for j,(k,label) in enumerate([('selected','Reload previous tables'),('scratch','Use a temporary table only'),('home','Write each guess to its final address'),('oracle','Best separate program for each history'),('programmable','Fixed processor allowed the same policy')]):
    yy=233+j*27
    rect(53,yy-17,506,24,pale if j==4 else '#F3F2E9')
    text(59,yy,label,12,H)
    z=main['comparisons'][k]
    text(422,yy,str(z['wins']),12,B,ink,'right')
    text(555,yy,f'{ips[k][0]*100:.3f}%',12,B,green,'right')
y=para(370,'The last row gives 64 ties by construction. A fixed program can make the same table writes. In the row above it, a temporary table beat retention once by 79 cycles. Including that loss gave a '+percent(ips['oracle'][0])+' overall saving.',14)
sub(447,'A small economy')
y=para(473,f'Loading, booting, searching, checking, writing and serving cost an average of {main["totals"][8]/64:,.2f} cycles. That projects to 2.83 milliseconds at 25 MHz. Common preparation cancels in the paired comparison. One extra millisecond of setup would take 58 full histories to recover against reloading. There is no saving to recover it against an identical fixed policy.',14)
y=para(y+4,f'A native Mac program with inputs already in memory took {native["median_us"]:.2f} microseconds per history in the median batch. These platforms have different power and memory budgets. We measured neither board time nor energy.',14)
rect(53,619,506,1,line)
para(642,'Reproduce with make unseen-all. The eight practice histories chose the programs. A separate 64 supplied the main test, 32 forced a chain and 32 ruled out inherited winners. We sampled whole histories 10,000 times for each interval. The paired counterexamples came later. The guest is a bounded search program. Its rules are data in a fixed processor. No model trained here, and no silicon was fabricated.',11,H,color=gray)
text(53,727,'Methods, primary sources, assistance disclosure and raw measurements',10,B,green)
c.linkURL(repo,(53,57,540,83))
end()
c.save()
