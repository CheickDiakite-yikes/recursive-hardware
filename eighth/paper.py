"""Typeset checked evidence. ReportLab 4.4.10 and its built-in PDF fonts."""
import json
from hashlib import sha256
from math import sin, cos, pi
from pathlib import Path
import zlib
from reportlab.pdfbase import pdfdoc as pdf
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from eighth.witness import expand
from eighth.ties import inputs

here = Path(__file__).resolve().parent
root = here.parent
out = root/'output/pdf/eighth.pdf'
out.parent.mkdir(exist_ok=True,parents=True)
repo = 'https://github.com/CheickDiakite-yikes/recursive-hardware/'
edition = 'a7b329f47ec24f3a10662726453cf71476e7ab8a'
base = repo+'blob/'+edition+'/'
source = base+'eighth/'
c = Canvas(str(out),pagesize=(612,792),invariant=1,pdfVersion=(1,7))
c.setAuthor('Recursive hardware research project')
c.setTitle('The eighth stamp | What makes a change hard?')
ink,blue,red,muted = '#142b39','#005e6a','#9d371e','#415967'
paper,light,warm,rule = '#fdfbf6','#e2efed','#f6e6db','#bccace'
R,I,T,H,B,M = 'Times-Roman','Times-Italic','Times-Bold','Helvetica','Helvetica-Bold','Courier-Bold'
page_no=0
PAGES=15

# Static attachments only. Opening the document runs no code.
attachments = {'referee.txt':here/'referee.py','layer.jsonl.xz':root/'seven/layer.jsonl.xz',
               'proof.jsonl.xz':here/'proof.jsonl.xz'}
entries=[]
for filename,path in sorted(attachments.items()):
    stream=pdf.PDFStream(pdf.PDFDictionary({'Type':pdf.PDFName('EmbeddedFile')}),
                         path.read_bytes(),filters=[])
    spec=pdf.PDFDictionary({'Type':pdf.PDFName('Filespec'),'F':pdf.PDFString(filename),
                            'EF':pdf.PDFDictionary({'F':c._doc.Reference(stream)})})
    entries.extend([pdf.PDFString(filename),c._doc.Reference(spec)])
c._doc.Catalog.Names=pdf.PDFDictionary({'EmbeddedFiles':pdf.PDFDictionary(
    {'Names':pdf.PDFArray(entries)})})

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
    c.bookmarkPage('page%d'%page_no)
    c.addOutlineEntry(title,'page%d'%page_no)
    label(49,38,'DISCRETE RECONFIGURATION    /    RESEARCH NOTE',B,9,blue)
    label(563,38,section.upper(),B,9,muted,'right')
    line(49,51,563,51)
    label(48,101,title,R,39 if page_no>1 else 48,ink)
    line(49,742,563,742)
    label(49,762,'The eighth stamp',I,11,muted)
    label(306,762,'22 DECEMBER 2026     /     REVISED TECHNICAL REPORT',H,8,muted,'center')
    label(563,762,f'{page_no:02d}    /    {PAGES:02d}',B,9,blue,'right')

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
orders=read('orders.json')
moves=read('moves.json')['rows']
byte_test=read('bytespace.json')
long_words=read('six_letters.json')
peaks=[p['peak'] for p in job['paths']]
blocks=json.loads(zlib.decompress((here/'optima.zlib').read_bytes()))
trace=next(x['trace'] for a,n,k,i,x in blocks if (a,n,k,i)==('mem_ctrl',32,8,129))
need(sum(n for r,q,m,o,n in moves if m==4)==8 and sum(n for r,q,m,o,n in moves if o==4)==6,'moves')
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
para(499,'One spare still leaves the shop six presses over budget. Two are enough. For four-letter words, starting with whole words, this can first happen at eight replacements if no two departing words use the same two distinct new stamps. Page 4 gives the exact rule.',583,14.3)
heading(606,'The same distance, a different journey')
para(636,'For data from a memory controller we had to replace all eight stamps to reach the cheapest box. We found a route where every swap made the bill smaller. The difference came down to which words shared a piece and which stamps we had chosen when several were equally good.',722,14.4)

page('02    /    The construction','An order you can check')
para(139,'Every word has four letters. One press prints one letter or one stored stamp. Letters need no storage. A stamp can be any consecutive two, three or four letters of a word in the order. Use it as often as you like. Find the shortest spelling of each word separately.',207,13.8)
coords={v:(164+93*sin(i*2*pi/5),332-93*cos(i*2*pi/5)) for i,v in enumerate('EACBD')}
for w in job['old']:
    a,b=w[0],w[2]
    line(*coords[a],*coords[b],blue,1.6)
for v,(x,y) in coords.items():
    dot(x,y,18,blue)
    label(x,y+4.2,v*2,M,12,paper,'center')
label(300,239,'Eight old stamps',T,18,ink)
para(263,'Read each line in alphabetical order. Print each of these words 42 times.',295,13.6,300,258)
for j in range(2):
    label(300,308+16*j,'  '.join(job['old'][4*j:4*j+4]),M,12.6,blue)
label(300,348,'Eight new stamps',T,18,ink)
para(373,'Buy the five double letters in the drawing and the whole words abcd, efgh and ijkl. Each lowercase word occurs 28 times.',435,13.6,300,258)
para(468,'Five more words finish the order. They are AAAA, BBBB, CCCC, DDDD and EEEE, each printed nine times. AA alone can print AAAA in two presses. This second use matters.',534)
table(555,['Order','Copies','Old bill','New bill'],[
    ('Eight words on the lines','336','336','672'),
    ('Three lowercase words','84','336','84'),
    ('Five repeated words','45','180','90'),
    ('All words','465',job['start'],job['end'])],[57,343,443,554])
para(697,'AACC alone takes one press. AA followed by CC takes two. Spelling out A, A, C, C takes four. A word printed 42 times pays for every one of those extra presses 42 times.',731,12.3,face=I,col=muted)

page('03    /    The lower bound','The price of the second pair')
para(138,'Watch just five stamps, AA through EE. Everything else serves only one word. Trade any such piece for its whole word and merge duplicates. The box can only get smaller and printing can only get cheaper. A legal step still changes at most one entry each way.',221)
heading(241,'Give the shop every advantage')
para(268,'How much is a place worth? At most 84 presses on a word outside the old box. For instance, abcd saves three presses on each of 28 copies. A double letter occupies one place and saves 18 on its repeated word. Charge it the difference, 66. Give the shop 84 back for each old stamp it removes.',366)
para(382,'Losing an old stamp costs 126, 84 or 42 as zero, one or both ends arrive. After the 84 credit, only a line with both ends present helps, by 42. Count every such line even if we keep its old stamp. Subtract 42 per enclosed line and 84 per spare from 66 per double letter.',461)
table(488,['Double letters present','0','1','2','3','4','5'],[
    ('Most enclosed lines',0,0,1,3,5,8),
    ('Least excess allowed by the bound',0,66,90,72,54,-6)],
    [57,309,357,404,453,504,553])
para(582,'Only five double letters can win after all spares return. Keeping even one old stamp raises that bound from -6 to +36. All eight must leave. At two double letters the excess reaches at least 90. One spare covers 84. Six remain. See page 8 for the routes.',652)
para(678,'We also checked all 65 stamps directly. Below 858 with one spare, 1,156 boxes are reachable. None finishes cheaper with the spare returned. Each of their 280,770 distinct neighbors outside costs at least 858.',732,12.6,face=I,col=muted)

page('04    /    The theorem','Why seven still works')
para(138,'Start with k different whole four-letter words. Give every word a positive weight, such as the number of copies ordered. Choose any final box of k distinct stamps whose total weighted bill is no higher. Distance counts old entries missing at the end.',210,14)
para(224,'One move can remove one stamp, add one, or do both at once. A new stamp works immediately. With q spares, the box holds at most k + q stamps. The bill can rise after a saving. Keep it at or below the starting bill. Return all borrowed space.',300,13.7)
rect(49,315,514,158,light)
para(340,'Fix one shortest spelling per word in the final box. Among old words that leave, forbid any two from using the same two distinct incoming stamps, even in reverse order. One such choice of spellings suffices. A stamp used twice in one word is allowed.',399,13.2,63,486,R,blue)
para(422,'Under this rule one spare suffices through distance seven. At eight, two always suffice and can be necessary. Without the rule, the first failure of one spare is at seven.',460,13.3,63,486,T,blue)
heading(508,'Why a proof can fit in a file')
para(538,'Think of the missing old words as debts and the new stamps as payments. A reader might try a million prices and still miss the dangerous one. Instead we ask which steps could all be expensive together. Sometimes two bills add up to at most twice the budget. Then at least one of those steps must be safe.',631,13.8)
para(636,'The proof combines these arithmetic facts until every attempt to block all routes fails. Pages 9 and 10 show how. Both tables of integers and a separate checker travel inside this PDF. Page 11 gives a six-letter counterexample.',720,13.6)

page('05    /    The circuit test','When eight changes are easy')
para(141,'We took 20 public EPFL circuits and wrote each small lookup table as four bytes. A byte now plays the part of a letter. In each block we picked the most frequent whole words, breaking ties in ascending byte order. We chose the encoding and the bills.',218)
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
para(478,'A saving was always within three entries when possible. Eight cases took four moves with the fewest spares. Six still did with one spare. How far away was the cheapest box?',532)
table(565,['Cells / places','Cases','Could improve','Need 7*','Need 8*'],
      [(key.replace('/',' / '),f"{v['total']['cases']:,}",
        f"{v['total']['cases']-v['total']['0']:,}",v['total'].get('7',0),v['total'].get('8',0))
       for key,v in sorted(opt.items())],[58,235,367,462,552],24)
para(695,'* Minimum distance to an optimum. All 30 cases have a strictly descending route. They come from 27 blocks in mem_ctrl (28 cases) and cavlc (2). Page 13 explains the mapping.',733,12.6,face=I,col=muted)

page('06    /    The tie test','Which eight came first?')
para(143,'All 32 words in memory-controller block 129 occur once. Put any eight whole words on the shelf and the bill is 104. We had decided to put them in byte order. That innocent decision accounts for seven of the eight changes.',219,15)
heading(251,'Same price, different starting boxes')
para(279,'Look again at the final box. Seven of its stamps are whole words. The eighth prints two zero bytes. Choose the seven whole words at the outset and only one change remains. From our recorded start, getting there still costs seven swaps. Each keeps the bill at 104.',373)
para(376,'Keep the words above the frequency cutoff. Call them H. Let T be the words tied there. If q places remain, take as many as possible from the goal. Let W be the whole words in the goal. The closest start shares this many entries with the goal.',468)
label(306,469,'size of W in H  +  min(q, size of W in T)',T,14,blue,'center')
heading(505,'A statement about every cheapest box')
para(528,'Pick any goal that is cheapest. Its closest tied start is at most six entries away in these data. Reach it by equal-price swaps and apply the six-entry guarantee. The closest start can depend on the goal. Page 12 checks all 31,824 goals of block 129.',609)
rect(49,627,514,83,light)
para(650,'Every best whole-word start can reach every cheapest box with one spare on these data. In 16 cases even the first saving requires a spare from every tied start. The worst case here is exactly one.',700,14.4,64,481,T,blue)
link(49,730,'Counting proof and both sets of results',source+'RESULTS.md')

page('07    /    The order of moves','Which stamp goes in first?')
stats=orders['paths']
odd,=[v for v in stats if v['safe']!=v['total']]
need(len(stats)==30 and sum(v['nonincreasing']==v['total'] for v in stats)==29 and
     odd['case']==['mem_ctrl',32,8,75] and odd['safe']*70==61*odd['total'],'orders')
para(137,'Take the 30 saved destinations. Try every order of departures and arrivals, one swap per missing entry. In 29 cases no direct order ever raises the bill. In memory-controller block 75, nine in seventy orders go over budget. Here is the entire block, two digits per byte.',204,13.5)
case75=next(block for key,block in inputs() if key==odd['case'])
goal75=next(r['target'].split() for a,n,k,i,r in blocks if [a,n,k,i]==odd['case'])
start75={w.hex() for w in sorted(set(case75),key=lambda w:(-case75.count(w),w))[:8]}
rect(49,201,514,100,light)
for i,w in enumerate(case75):
    col=red if w.hex() in start75-set(goal75) else blue if w.hex() in set(goal75)-start75 else ink
    x=59+62.5*(i%8)
    y=224+(i//8)*21
    if col==red:
        rect(x-1.8,y-10,57.5,13.7,warm)
    elif col==blue:
        line(x,y+2,x+54,y+2,blue,1.2)
    label(x,y,w.hex(),M,11.25,col)
para(323,'Keep 44444444, which occurs twice. Every other word occurs once. The seven shaded words leave. Bring in the five underlined words and two short stamps, 0000 and 000000. The five contain neither short stamp.',377,13.1)
label(49,402,'Eight places    /    Start at 101 presses    /    Remove 0000111f',B,11,muted)
label(62,429,'Add 0000',M,12)
label(176,429,'98 presses',T,15,blue)
label(328,429,'Add 000000',M,12)
label(466,429,'102 presses',T,15,red)
para(459,'Three departing words start with three zero bytes. Four start with just two. Outside the start, four words contain only the double and one has the triple. Bring the double first and it saves at least five against three lost. A later triple costs at most one extra press.',535,13.1)
para(540,'Bring the triple first and it saves two on the outside word and two per departed triple word. The bill exceeds 101 exactly if all three still remain. Whole-word swaps cannot raise the bill. A later double saves at least four.',610,13.1)
para(619,'Of 42 ordered positions for the triple and double, 7 - t put the triple at step t and the double later. Independently, the first t departures all come from the four in a fraction C(4,t)/C(7,t) of orders. Multiply and sum for t = 1 to 4 to get 9/70. Here C(n,t) counts ways to choose t from n.',705,13.1)
link(49,722,'Derivation and counts for every saved destination',source+'RESULTS.md')
link(370,722,'Check the order count',source+'orders.py')

page('A    /    Attainment','The three routes')
para(139,'Read down a column. The left stamp leaves as the right one arrives. A dash means none. If swaps must be split, one more place suffices. Insert before deleting. Conversely, erase each visit to that extra top size in a split route. Its neighbors differ by at most one swap. Thus the minimum peak is unchanged with that extra place.',211,13.1)
for j,p in enumerate(job['paths']):
    x=49+174*j
    rect(x,226,166,31,light)
    label(x+8,246,['No spare','One spare','Two spares'][j],B,10.6,blue)
    label(x+158,246,'Bill',B,10.6,blue,'right')
    for t,bill in enumerate(p['bills']):
        y=278+t*23
        move='Start'
        if t:
            left,right=[expand(a) or '-' for a in p['steps'].split()[t-1].split('/')]
            move=f'{left:<4}  /  {right:<4}'
        label(x+6,y,move,M,11.2)
        label(x+158,y,bill,M,11.6,red if bill==p['peak'] else ink,'right')
        line(x,y+7,x+166,y+7)
heading(552,'What if we pay by the byte?')
need(byte_test['excluded_budget']==35 and byte_test['reachable']==1096 and
     byte_test['boundary']==277842 and byte_test['least_exit']==858,'payload')
para(579,'Pack each letter into one byte. Let the number of stamps vary. The old box takes 32 bytes and the new one 22. Read down the last column again. Its largest payload is 36 bytes. We can finish with less space than we began with and still need four extra bytes along the way.',655,13.3)
para(666,'At 35 bytes and at most 852 presses, 1,096 boxes are reachable. None wins at 32 bytes or less. All 277,842 distinct exits cost at least 858. Page 14 proves this limit by hand. We omit tags, addresses, alignment and the cost of writing.',714,12.7)
link(49,728,'All paths and bills',source+'examples.json')
link(226,728,'Check the byte limit',source+'bytespace.py')
link(403,728,'Read the byte trace',source+'bytespace.json')

page('B    /    Proof of sufficiency','A bill we can bound')
para(140,'Keep common stamps. Let r old words leave and r new stamps arrive. Fix the final spellings from page 4. Each departing word i gives a row. Its debt d(i) is its extra weighted cost at the end. Each arriving stamp j gives a column. Its credit b(j) is what its uses save on words outside the start. Each use saves its length minus one, times the word weight.',229,13.5)
para(244,'Outside words began as letters. The credits add because the chosen uses do not overlap. Count a repeated use twice. Write D for total debt and B for total credit. The promise about the final bill says D is at most B.',308,13.5)
heading(331,'Give every row two ends')
para(359,'Two different stamps on a departing word must each be two letters long. Each saves exactly the word weight, which is also its debt. Name the stamps as ends. With a single distinct stamp, put both ends on it. It saves at most twice the weight, even for a triple or a double use. The debt is at least the weight. With no stamp put both ends anywhere on one column.',444,13.3)
para(453,'For removed rows R and installed columns S, spell missing pieces in letters. With m(i) ends missing from S, counting a missing loop twice, the actual excess is at most',504,13.3)
rect(49,509,514,46,light)
label(306,538,'L = sum over R of d(i) × (1 + m(i))  -  sum over S of b(j)',T,15,blue,'center')
para(585,'Only two orders of a distinct pair can form different old words. Hence at most two rows may share those ends. The extra rule at seven cuts this to one. A loop may repeat without limit.',638,13.4)
para(650,'At distance zero or one do nothing or swap. Otherwise add once, swap r - 1 times and delete once. The add is safe. Once every arrival is present L is at most D - B. Only the layers with t = 1 through r - 2 removals and t + 1 arrivals need checking. At two, that leaves no layer.',724,13.2)

page('C    /    Certificate','How the finite check works')
para(139,'In one layer each candidate state records which rows left and which columns arrived. A path takes one state per layer, adding one index to each set every time. It can start with either of the first two arrivals and end by dropping the last two old entries in either order, one during the final swap.',209,13.2)
para(222,'At seven, remove rows with identical ends cheapest first. Install columns that have no ends in order of greatest credit first, relative to each other. Keep only prefixes in those groups. Averaging the weights in each group can only raise the loss of a prefix. Identical rows have identical multipliers when removed. Elsewhere use groups of size one.',304,13.1)
para(323,'For each supplied list form a positive integer sum of losses L. Let U be the largest group mean of its debt coefficients and V the smallest group mean of its credit coefficients, ignoring the minus sign. The checker requires U at most V. The sum is at most UD - VB, hence at most zero. At least one state on the list must be safe.',408,13.1)
para(426,'Mark a state bad if L is positive. Demand a bad state on each path and a safe one in each list. Force the last possible choice, otherwise try both labels. Every branch contradicts a requirement. Thus some whole path is safe for any allowed weights. We only need one.',493,13.1)
table(523,['Distance','Classes','Labeled patterns','Paths','Lists'],[
    (str(n),f'{a:,}',f'{b:,}',f'{d:,}',f'{e:,}') for n,a,b,d,e in [
     (3,13,53,27,13),(4,48,655,166,205),(5,173,10428,1068,2186),
     (6,665,203770,8602,20482),(7,1143,1966080,19600,83237)]],[58,186,350,450,551],20)
para(654,'For seven choose j distinct edges among 21, then distribute 7 - j loops over seven columns. Sum C(21,j) × C(13 - j,6) for j = 0 to 7. C(n,j) counts ways to choose j of n. The attached checker expands all column permutations, rejects overlapping classes and matches this count. At three through six it also allows doubled edges.',727,12.4)
page('D    /    The boundary','Why length matters')
heading(146,'From seven to eight')
para(174,'At eight, install the column with the smallest credit. Keep the row with the largest debt until last. The seven remaining credits total at least 7B/8 and the seven debts at most 7D/8. The smaller problem still has enough credit.',246,13.7)
para(254,'If an end was on the column already installed, copy its other end. If both were there, put a loop anywhere. This can only increase the bound on the missing charge and introduces no new distinct pair. Use one more spare for the seven-row schedule. Drop the saved row last. Its debt is covered once all eight stamps are present.',348,13.7)
heading(374,'A six-letter challenge from the reviewer')
para(402,'Take four blocks ABC, DEF, GHI and JKL. Join each two different blocks in the order shown. Print each of the six resulting words twenty times. These six are the old stamps. Print mnopqr and stuvwx twelve times each and each doubled block, such as ABCABC, once. Buy the four blocks and the two lowercase words.',488,13.3)
need([max(p['bills']) for p in long_words['paths']]==[360,300,288],'six letters')
table(519,['Letters per word','Old bill','New bill','No spare','One spare','Two spares'],[
    ('Four',852,846,942,858,852),('Six',288,272,360,300,288)],
    [58,217,290,372,457,553],24)
para(601,'The last three columns are minimum peaks for these two examples. In the six-letter job, losing a triple costs two extra presses per copy. Page 9 allowed one for a missing distinct end. With one spare the best route now peaks twelve presses above the start even at distance six.',673,13.4)
para(681,'We checked all 132 stamps. Below 300, the 2,409 reachable boxes contain no cheaper finish. This example leaves open the first failure at length six.',716,12.8)
link(49,731,'Lower bound and schedule',source+'REFEREE.md')
link(310,731,'Check all six-letter spellings',source+'six_letters.py')

page('E    /    A hand check','Count the zeros')
sample=next(block for key,block in inputs() if key==['mem_ctrl',32,8,129])
para(138,'Here is the entire memory-controller block from page 5. Each group is a four-byte word in hexadecimal. Each two digits are one byte. Look for two consecutive zero bytes, shown in red. Read only at byte boundaries.',202,13.4)
rect(49,210,514,111,light)
for i,w in enumerate(sample):
    x=59+62.5*(i%8)
    y=233+(i//8)*24
    for j,v in enumerate(w):
        a=w.find(bytes(2))
        label(x+13.5*j,y,f'{v:02x}',M,11.25,red if a>=0 and a<=j<a+2 else ink)
need(orders['example']['targets']==31824 and orders['example']['best']==93,'example')
para(351,'There are fourteen such words, each with the zero pair at one end. All eight old words start with it. Give the pair a stamp. It saves fourteen against an all-letter bill of 128. The other eighteen words can each save three if bought whole. Choose seven. The bill is 128 - 14 - 21 = 93.',425,13.4)
heading(452,'Could another purchase do better?')
para(479,'Replace a piece that serves only one word by that word. The remaining short rivals appear below. Count all uses, even overlapping ones, for an upper bound. With the zero pair already paid for, subtract one for each use touching it. Two disjoint uses cannot both touch a pair at the end.',554,13.2)
shared=orders['example']['shared']
keys=sorted(set(shared)-{'0000'})
table(578,['Rival',*keys],[('Alone',*[shared[k][0] for k in keys]),
    ('After 0000',*[shared[k][1] for k in keys])],[58,201,255,307,360,415,470,553],21)
para(649,'Without 0000, eight stamps save at most 4 + 4 + 6 × 3 = 26. With it, only the eighteen whole words without 0000 still save three. Exactly C(18,7) = 31,824 boxes win at 93. All lose the eight old stamps. A direct eight-swap route to any optimum must install 0000 first to fall at every step. Allow a detour and ff0000 can go first. Replace it with 0000 next. The bill goes from 104 to 103 to 100, then falls by one at each swap.',727,12.5)

page('F    /    External inputs','What the circuits supplied')
para(137,'We used the 20 arithmetic and control designs from the pinned EPFL suite, excluding the three very large designs. ABC mapped the logic to tables with at most five inputs. For two through five inputs we repeated each truth table to 32 bits and wrote the low byte first. We kept file and pin order. Yosys checked the table values.',217,13.1)
para(233,'Within each design take complete blocks from offset zero, dropping short tails. Block numbers start at zero. The 32-cell blocks were primary. The 64-cell check reuses the data. Test both seven and eight places, capped at the number of distinct words. Blocks and capacities overlap. Every case finished.',299,13.1)
names=['mem_ctrl','cavlc','log2','multiplier','sin']
def counts_for(names):
    rows=[(k,name,v) for k,g in cases.items() for name,v in g.items() if name in names]
    return [f"{v:,}" for v in (sum(d['blocks'] for _,_,d in rows),
        sum(d.get('one',0)+d.get('zero',0) for _,_,d in rows),
        sum(d.get('one',0) for _,_,d in rows),sum(opt[k][n].get('path',0) for k,n,_ in rows))]
others=set(cases['32/7'])-set(names)-{'total'}
need(len(others)==15 and counts_for(names+list(others))==['12,616','2,948','16','30'],'table')
table(326,['Design','Cases','Cheaper possible','Spare needed','Distance 7 or 8'],
    [(n,*counts_for([n])) for n in names]+[('Other 15',*counts_for(others)),('All',*counts_for(['total']))],
    [58,215,340,450,552],21)
para(505,'Only the 64-cell cases needed a spare for a first saving. Each tied best whole-word start lies in the same region as the recorded start in its case. If any could escape without a spare, so could the recorded one. We exhausted all exits from 43 states across 16 separate regions.',576,13.1)
para(591,'After the first test we asked for a global optimum. For each subset of shared pieces fill remaining places with whole words ranked by frequency times extra presses without that word. A private fragment cannot be optimal. Buying its whole word strictly helps, or it is redundant and we can buy another missing word.',666,13.1)
para(678,'C++ checked 192,786,831 subsets. Python checked the best prices and tie counts separately. Counting tied choices within cases gave 3,757,054 optimal boxes. Just two were six entries from a closest tied start. None was farther.',726,12.4)

page('G    /    Proof by hand','The ninth stamp')
para(139,'A box can be cheap and still be out of reach. Take out AACC and AADD. Put in AA, CC, efgh and abc. That box fits in 35 bytes and costs 802 presses. But can we get there one move at a time?',198,14.7,face=I,col=blue)
para(213,'Suppose the bill stays below 858 with 35 bytes. Until the first tenth stamp, page 3 allows at most one double letter. Reaching two would cost at least 858 with nine or fewer stamps. Adding a tenth must be a pure insertion of at least two bytes. The preceding nine stamps must fit in 33 bytes. We will rule that out.',303,13.1)
heading(304,'How much can a freed byte buy?')
para(328,'Every private stamp of AACC contains the middle AC. At most one fits and it overlaps both ends. On each old word keep only the longest private stamp for pricing. Extra stamps still cost bytes. Let H be the sum of the bytes freed in the table.',418,13.1)
table(402,['Longest private stamp','Whole','Triple','Middle two','None'],
      [('Bytes freed, h',0,1,2,4),('Least loss with one double',0,42,84,84),
       ('Loss without a double',0,42,84,126)],[58,283,361,478,552],21)
para(501,'Old words lose at least 21H presses. Outside private stamps earn at most 21 per byte. Only a whole lowercase word earns that rate. A triple saves at most 56, falling seven short of 63. A private pair saves at most 28. A repeated word saves at most 27 in total.',554,12.8)
para(570,'With one double and at most 33 bytes, at most H - 1 bytes remain for outside stamps. The double saves 18, so the excess is at least 21 - 18 = 3. Every loose bound costs at least seven more. Equality needs exactly 33 bytes, all in whole words except the double. Four times an integer plus two cannot be 33.',635,12.6)
para(647,'With no double, at most H + 1 bytes remain. For H at least two we lose at least 21H + 42 and save at most 21H + 21. At H = 1 we lose 42 against at most 28 saved. At H = 0 the ninth stamp cannot fit. A finish at 32 bytes with zero or one double saves nothing. The middle route on page 8 fits in 34 bytes. At both 34 and 35 the best peak is exactly 858.',727,12.6)

page('H    /    Evidence','How to challenge the result')
para(139,'We measured how much room a change needs while the old order can still be filled. A processor would also pay to plan, check and write a change. We did not measure a speedup or show that improvements compound. The circuit exercise tests a representation we chose. It cannot establish how often real designs need extra space.',224,13.4)
heading(244,'Check the upper proof with this file alone')
para(271,'This PDF carries two compressed tables and a plain text verifier. Save the attachments together. Read the verifier before running it with Python 3.10 or later. With Poppler installed the two commands below reproduce the table on page 10 in an empty directory containing this PDF.',339,13.2)
label(49,358,'pdfdetach -saveall eighth.pdf',M,12,blue)
label(49,380,'python3 -B referee.txt',M,12,blue)
for j,(name,p) in enumerate(sorted(attachments.items())):
    label(49,406+j*19,name,M,9.1,ink)
    label(563,406+j*19,sha256(p.read_bytes()).hexdigest(),M,9,muted,'right')
label(49,463,'SHA-256 for the three attachments. A separate copy is in the repository.',I,11.5,muted)
heading(494,'Data, methods and limits')
link(49,518,'github.com/CheickDiakite-yikes/recursive-hardware   /   a7b329f',repo+'tree/'+edition)
label(49,542,'make eighth-audit',M,11.6,blue)
label(200,542,'Python and C++17. Runs locally on the saved data.',H,10.4,muted)
x=link(49,565,'First test and scope',source+'PROTOCOL.md')
x=link(x,565,'Data and tie proof',source+'RESULTS.md')
x=link(x,565,'Proof tables',source+'README.md')
link(x,565,'Review and answers',source+'REFEREE.md')
para(589,'Codex wrote the code and text. Gemini Neon Extra High proposed the five-vertex example, challenged the proofs and suggested the six-letter test. Review led to the move, order and byte checks. No human peer review or claim of priority.',636,12)
para(643,'The first source supplies the circuits. The other two study changes under value or size limits. Here the question is the first failure under specific spelling rules.',676,11.8)
link(49,688,'L. Amarù, P.-E. Gaillardon and G. De Micheli. The EPFL Combinational Benchmark Suite. IWLS 2015.','https://si2.epfl.ch/~demichel/publications/archive/2015/IWLS15.pdf',9.5)
link(49,707,'N. Ohsaka and T. Matsuoka. Reconfiguration Problems on Submodular Functions. WSDM 2022.','https://doi.org/10.1145/3488560.3498382',9.5)
link(49,726,'K. Censor-Hillel, Y. Maus, S. Romem-Peled and T. Tonoyan. Distributed Vertex Cover Reconfiguration. ITCS 2022.','https://doi.org/10.4230/LIPIcs.ITCS.2022.36',9.2)
need(page_no==PAGES,'page count')
c.save()
print(out.name,page_no,'pages')
