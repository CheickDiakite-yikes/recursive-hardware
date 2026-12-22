"""Typeset checked evidence. ReportLab 4.4.10 and its built-in PDF fonts."""
import json
from math import sin, cos, pi
from pathlib import Path
import zlib
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit

here = Path(__file__).resolve().parent
root = here.parent
out = root/'output/pdf/eighth.pdf'
out.parent.mkdir(exist_ok=True,parents=True)
repo = 'https://github.com/CheickDiakite-yikes/recursive-hardware/'
source = repo+'tree/main/eighth/'
c = Canvas(str(out),pagesize=(612,792),invariant=1)
c.setAuthor('Recursive hardware research project')
c.setTitle('The eighth stamp | What makes a change hard?')
ink,blue,red,muted = '#142b39','#005e6a','#9d371e','#415967'
paper,light,warm,rule = '#fdfbf6','#e2efed','#f6e6db','#bccace'
R,I,T,H,B,M = 'Times-Roman','Times-Italic','Times-Bold','Helvetica','Helvetica-Bold','Courier-Bold'
page_no=0

def read(name):
    return json.loads((here/name).read_bytes())

def need(ok, why):
    if not ok:
        raise ValueError((page_no,why))

def label(x,y,s,font=R,z=13,col=ink,align='left'):
    s=str(s)
    width=c.stringWidth(s,font,z)
    x-= width*{'left':0,'center':.5,'right':1}[align]
    need(33<=x and x+width<=579 and y<=768, (x,y,width,s))
    c.setFillColor(HexColor(col))
    c.setFont(font,z)
    c.drawString(x,792-y,s)
    return x+width

def line(x,y,u,v,col=rule,width=.65):
    c.setLineWidth(width)
    c.setStrokeColor(HexColor(col))
    c.line(x,792-y,u,792-v)

def rect(x,y,w,h,col):
    c.setFillColor(HexColor(col))
    c.rect(x,792-y-h,w,h,fill=1,stroke=0)

def dot(x,y,r,col):
    c.setFillColor(HexColor(col))
    c.circle(x,792-y,r,stroke=0,fill=1)

def para(y,s,stop=728,size=14,x=49,width=514,face=R,col=ink):
    for p in simpleSplit(s,face,size,width):
        need(y<=stop, (p,y,stop))
        label(x,y,p,face,size,col)
        y+=size*1.3
    return y

def link(x,y,s,url,size=10):
    u=label(x,y,s,B,size,blue)
    line(x,y+2,u,y+2,blue,.45)
    c.linkURL(url,(x,789-y,u,792-y+size),relative=0,thickness=0)
    return u+20

def heading(y,s):
    label(49,y,s,T,19,blue)

def page(section,title):
    global page_no
    if page_no:
        c.showPage()
    page_no+=1
    rect(0,0,612,792,paper)
    label(49,38,'RECURSIVE HARDWARE    /    RESEARCH NOTE',B,9,blue)
    label(563,38,section.upper(),B,9,muted,'right')
    line(49,51,563,51)
    label(48,101,title,R,39 if page_no>1 else 48,ink)
    line(49,742,563,742)
    label(49,762,'The eighth stamp',I,11,muted)
    label(306,762,'22 DECEMBER 2026     /     TECHNICAL REPORT',H,8,muted,'center')
    label(563,762,f'{page_no:02d}    /    07',B,9,blue,'right')

def table(y,headers,rows,xs,h=26):
    rect(49,y-16,514,22,light)
    for j,v in enumerate(headers):
        label(xs[j],y,v,B,9,blue,'right' if j else 'left')
    for row in rows:
        y+=h
        for j,v in enumerate(row):
            label(xs[j],y,v,M if j else H,11 if j else 11.5,ink,'right' if j else 'left')
        line(49,y+8,563,y+8)
    return y+8

first,tag,job=read('examples.json')
cases=read('summary.json')
opt=read('optima.json')
ties=read('ties.json')
peaks=[p['peak'] for p in job['paths']]
blocks=json.loads(zlib.decompress((here/'optima.zlib').read_bytes()))
trace=next(x['trace'] for a,n,k,i,x in blocks if (a,n,k,i)==('mem_ctrl',32,8,129))
need(peaks==[942,858,852] and job['end']==846 and len(blocks)==12616,'job or data')
need(ties['targets']==3757054 and ties['by_distance']['6']==2,'tie counts')

page('01    /    The question','The eighth stamp')
para(145,'A print shop can save six presses on an order. It owns every stamp it needs to do the job the old way. The new stamps are on the counter. What the shop is short of is a place to put them.',218,18.6,face=I,col=blue)
para(244,'Today the order takes 852 presses. Tomorrow it could take 846. The shop must keep printing while it changes stamps. It can take one stamp out and put another in at the same instant. At every stop, the customer can ask for the whole order.',316,14.7)
rect(49,336,514,129,light)
for j,(value,caption) in enumerate(zip(peaks,['No spare','One spare','Two spares'])):
    x=134+j*171
    if j:
        line(x-85,353,x-85,443,'#b0cac8')
    label(x,368,caption,B,11,blue,'center')
    label(x,416,value,T,41,red if j<2 else blue,'center')
    label(x,440,'lowest possible peak',H,10,muted,'center')
para(499,'One empty place still leaves the shop six presses over budget. Two are enough. We prove exactly where this first becomes possible when each pair of incoming stamps serves at most one outgoing word.',579,14.7)
heading(601,'The same distance, a different journey')
para(631,'In data from a memory controller, we also had to change all eight stamps to reach the cheapest box. Every swap made the job cheaper. Both stories are true. To tell them apart we had to look at which pieces the words shared and which starting choices had tied.',715,14.6)

page('02    /    The construction','An order you can check')
para(139,'One press prints one letter or one stored string. Every word has four letters and starts afresh. The printer always uses the fewest presses it can. Any consecutive piece of two, three or four letters may be a stamp.',203)
coords={v:(164+93*sin(i*2*pi/5),332-93*cos(i*2*pi/5)) for i,v in enumerate('EACBD')}
for w in job['old']:
    a,b=w[0],w[2]
    line(*coords[a],*coords[b],blue,1.6)
for v,(x,y) in coords.items():
    dot(x,y,18,blue)
    label(x,y+4.2,v*2,M,12,paper,'center')
label(300,239,'Eight old stamps',T,18,ink)
para(263,'Each line joins two pieces. The line from AA to CC stands for AACC. There are 42 copies of each old word.',328,13.6,300,258)
label(300,348,'Eight new stamps',T,18,ink)
para(373,'Buy the five pairs in the drawing and the whole words abcd, efgh and ijkl. Each lowercase word occurs 28 times.',435,13.6,300,258)
para(468,'Five more words finish the order. They are AAAA, BBBB, CCCC, DDDD and EEEE, each printed nine times. AA alone can print AAAA in two presses. This second use matters.',534)
table(555,['Order','Copies','Old bill','New bill'],[
    ('Eight words on the lines','336','336','672'),
    ('Three lowercase words','84','336','84'),
    ('Five repeated words','45','180','90'),
    ('All words','465',job['start'],job['end'])],[57,343,443,554])
para(699,'For example, the old AACC stamp takes one press. AA followed by CC takes two. The lowercase words save enough to pay for the extra work.',731,12.3,face=I,col=muted)

page('03    /    The lower bound','The price of the second pair')
para(138,'Watch just five stamps, AA through EE. Everything else serves only one word. Trade any such piece for its whole word and merge duplicates. The box can only get smaller and printing can only get cheaper. A legal step still changes at most one entry each way.',221)
heading(241,'Give the shop every advantage')
para(268,'An outside whole word saves at most 84 presses. A shared pair occupies one place but earns 18 presses on its repeated word. Charge it the difference, 66. For each old word removed, credit a free place worth 84. Losing the old stamp costs 126, 84 or 42 according to whether zero, one or both of its pairs are present.',366)
para(390,'Only a line with both ends present can help, by 42. Give the shop all such savings, even if it cannot collect them at once. Before counting the spare, the excess is at least 66 per installed pair less 42 per enclosed line.',458)
table(488,['Pairs present','0','1','2','3','4','5'],[
    ('Most enclosed lines',0,0,1,3,5,8),
    ('Least excess allowed by the bound',0,66,90,72,54,-6)],
    [57,309,357,404,453,504,553])
para(586,'With all borrowed space returned, only five pairs can win. A route from zero to five must pass through two. There the bill rises by at least 90. One spare can cover 84 of those presses. Six remain.',652)
para(678,'We checked the limit on the original 65 stamps too. Below 858 with one spare, the reachable region contains 1,156 boxes. Each of the 280,770 distinct neighbors outside it costs at least 858. No cheaper finished box lies inside.',732,12.6,face=I,col=muted)

page('04    /    The upper bound','Why seven still works')
para(138,'Begin with whole words. Choose a final box of equal size that costs no more. Fix a cheapest spelling of each word there. Suppose no two outgoing words use the same two different arriving stamps, even in reverse order. The same stamp twice is allowed.',217)
heading(244,'One place is enough for seven changes')
para(271,'Give each outgoing word a row. Its weight is the cost of losing its old stamp once the change is complete. Its two ends name the pieces that help pay for it. Use a loop if only one piece helps, or put a loop anywhere if none helps. Missing an end adds at most one more row weight to the bill.',358)
para(386,'Each new stamp also earns a credit on words outside the starting box. Total credit covers total row weight. Add one stamp, then swap. Five intermediate bills matter. Once all seven new stamps are present, the last old stamp can leave safely.',464)
heading(489,'A finite proof for infinitely many prices')
para(516,'Sort identical rows cheapest first and unused columns by highest credit first. Replacing each sorted group by its average can only hurt a prefix. We can therefore use integer combinations of bills to prove that certain groups of steps cannot all be over budget.',600)
para(622,'The checker finds no way to block every saved path while respecting these inequalities. It covers 1,966,080 labeled patterns in 1,143 classes. At eight, install the lowest credit first and hold the largest cost until last. The remaining seven fit the proof, using a second spare.',704)
link(49,724,'Full weight argument and case count',source+'README.md')
link(307,724,'Standalone integer checker',source+'check.py')

page('05    /    The circuit test','When eight changes are easy')
para(141,'We took 20 public circuits from EPFL. We turned each lookup table into four bytes, then asked how to print consecutive blocks of 32 or 64 tables. The circuits came from other engineers. We chose this particular way to count the work.',218)
heading(245,'Two orders, no spare places')
for j,(name,values,col) in enumerate([
    ('Print shop',job['paths'][0]['bills'],red),
    ('Memory controller',[v for v,_ in trace],blue)]):
    y=291+j*89
    label(49,y,name,B,11,col)
    label(49,y+18,'presses',H,10,muted)
    low,high=min(values),max(values)
    points=[(203+i*43,y+21-42*(v-low)/(high-low)) for i,v in enumerate(values)]
    for (x,a),(u,b) in zip(points,points[1:]):
        line(x,a,u,b,col,1.6)
    for (x,a),v in zip(points,values):
        dot(x,a,3,col)
        label(x,a-9,v,M,10,col,'center')
label(49,440,'The vertical scales differ. Read each row from the starting bill through eight swaps.',I,12.6,muted)
para(478,'A first saving took at most three changes in every case that could improve. So we made the question harder. What if the printer has to reach the cheapest possible box?',532)
table(565,['Cells / places','Cases','Could improve','Need 7*','Need 8*'],
      [(key.replace('/',' / '),f"{v['total']['cases']:,}",
        f"{v['total']['cases']-v['total']['0']:,}",v['total'].get('7',0),v['total'].get('8',0))
       for key,v in sorted(opt.items())],[58,235,367,462,552],24)
para(695,'* Minimum changes to any optimum from the byte-order start. All 30 long routes fell in price on every swap. They came from 27 blocks of just two circuits.',733,12.6,face=I,col=muted)

page('06    /    The tie test','Which eight came first?')
para(143,'All 32 words in that memory-controller block occur once. Put any eight whole words on the shelf and the bill is 104. We had decided to put them in byte order. That innocent decision accounts for seven of the eight changes.',219,15)
heading(251,'Same price, different starting boxes')
para(279,'Look again at the final box. Seven of its stamps are whole words. The eighth is a pair of zero bytes. Choose the seven whole words at the outset and only one change remains. From our recorded start, getting there still costs seven swaps. Each keeps the bill at 104.',373)
para(395,'The lesson extends to ties of any size. Keep every word more frequent than the last one that fits. Fill the tied places with as many whole words from the goal as possible. This is a closest starting box for that goal.',468)
heading(500,'A statement about every cheapest box')
para(528,'For each optimal box we counted how far it lies from a closest tied start. Across the entire study the largest answer was six. We can first trade tied words at no extra printing cost, then use the earlier six-change guarantee. It allows the same pair twice.',609)
rect(49,627,514,83,light)
para(650,'Every best whole-word start can reach every cheapest box with one spare on these data. In 16 cases even the first saving requires a spare. The worst case here is exactly one.',700,14.4,64,481,T,blue)
link(49,730,'Counting proof and both sets of results',source+'RESULTS.md')

page('07    /    Audit trail','What the result covers')
para(140,'One spare fails first at eight under the single-pair condition. When a pair can serve two old words, the earlier answer is seven. These statements concern every allowed weight. The circuit result concerns only this mapping, these capacities and these blocks.',215)
heading(241,'What changed under review')
para(268,'Gemini Neon Extra High proposed the five-vertex example. A later challenge found a gap in our test for a second saving. A unique best box can still have a cheaper runner-up than the start. We corrected that check and kept a failing example. Reusing AA twice in AAAA then improved the margin from 1/172 to 1/142 in the specified family.',363,13.6)
heading(386,'What we counted')
para(412,'An independent C++ program enumerated 192,786,831 subsets of shared pieces. Python checked all endpoint counts and distances by a separate method. We counted 3,757,054 optimal boxes within cases. Unused fillers do not count. Overlapping blocks and tied answers are not independent trials.',501,13.6)
para(528,'The price is a count of presses, with no charge for searching or writing a stamp. This study did not measure a faster processor or establish compounding. The methods are automated. There has been no human peer review.',603,13.6)
heading(615,'Reproduce and compare')
label(49,642,'make eighth eighth-test eighth-optimum',M,12,ink)
x=link(49,667,'Source and frozen plan',source+'PROTOCOL.md')
x=link(x,667,'Margin proof',source+'MARGIN.md')
link(x,667,'Review record',source+'REVIEW.md')
link(49,692,'EPFL circuits, Amaru et al. (2015)','https://si2.epfl.ch/~demichel/publications/archive/2015/IWLS15.pdf')
link(287,692,'Reconfiguration, Ohsaka and Matsuoka','https://arxiv.org/abs/2111.14030')
link(49,716,'Vertex cover schedules, Censor-Hillel et al. (2022)','https://doi.org/10.4230/LIPIcs.ITCS.2022.36')
link(358,716,'Previous six-change proof',repo+'blob/931f7b3/seven/PROOF.md')
need(page_no==7,'page count')
c.save()
print(out.name,page_no,'pages')
