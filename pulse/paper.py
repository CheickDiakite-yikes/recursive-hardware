"""Rebuild the illustrated Pulse technical note from the saved product measurements."""
import json
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from tools.record import require

def read(key):
    return json.loads(Path('pulse',key+'.json').read_bytes())

result, matched, transfer, proof = map(read,['results','matched','transfer','support'])
demo, ledger = result['demo'],result['ledger']
accuracy = result['accuracy']
circuits = result['hardware']
views = demo['stages']+[demo['exact']]
word = int(demo['samples'][0][0],16)
repo = 'https://github.com/CheickDiakite-yikes/recursive-hardware/'
source = repo+'tree/main/pulse/'
out = Path('output/pdf/pulse.pdf')
out.parent.mkdir(parents=True,exist_ok=True)
c = Canvas(str(out),pagesize=(612,792),invariant=1,pdfVersion=(1,7))
c.setTitle('The eight that became a one | Pulse')
c.setAuthor('Recursive hardware research project')
R,I,T,H,B,M = 'Times-Roman','Times-Italic','Times-Bold','Helvetica','Helvetica-Bold','Courier-Bold'
ink,muted,green,red = '#102e32','#425c5f','#07644f','#a43919'
paper,mint,rule,tan = '#fdfcf8','#e3f3e9','#c7d3cf','#f9e9de'
page_no=0


def text(x,y,s,face=R,z=14,color=ink,align='left'):
    s=str(s)
    w=c.stringWidth(s,face,z)
    x-=w*{'left':0,'center':0.5,'right':1}[align]
    require(39<=x and x+w<=573 and y<775,(s,x,y,w))
    c.setFillColor(HexColor(color))
    c.setFont(face,z)
    c.drawString(x,792-y,s)
    return x+w


def rect(x,y,w,h,color):
    c.setFillColor(HexColor(color))
    c.rect(x,792-y-h,w,h,fill=1,stroke=0)


def para(y,s,end=730,x=48,w=516,size=14,face=R,col=ink):
    for line in simpleSplit(s,face,size,w):
        require(y<=end,(page_no,y,end,line))
        text(x,y,line,face,size,col)
        y+=size*1.32
    return y


def link(x,y,label,url,size=10):
    u=text(x,y,label,B,size,green)
    rect(x,y+2,u-x,.5,green)
    c.linkURL(url,(x,788-y,u,792-y+size),relative=0,thickness=0)
    return u+19


def title(number,section,headline):
    global page_no
    if number>1:
        c.showPage()
    page_no=number
    rect(0,0,612,792,paper)
    c.bookmarkPage('page'+str(number))
    c.addOutlineEntry(headline,'page'+str(number))
    text(48,37,'PULSE    /    RECURSIVE HARDWARE',B,9.5,green)
    text(564,37,section.upper(),B,9.5,muted,'right')
    rect(48,48,516,1,rule)
    text(48,98,headline,R,35)
    rect(48,744,516,.7,rule)
    text(48,763,'INTERIM TECHNICAL REPORT     /     22 DEC 2026',B,8.8,muted)
    text(564,763,f'{number}   /   5',M,10,green,'right')


def sub(y,s):
    text(48,y,s,T,19,green)


def picture(x,y,image,keep,size=91,point=-1):
    p=size/8
    for i in range(64):
        u,v=x+(i%8)*p,y+(i//8)*p
        on=(image>>i)&1
        active=(keep>>i)&1
        fill=(green if on else '#d8e7e2') if active else ('#edc2ae' if on else '#f6e7df')
        if i==point:
            rect(u-0.6,v-0.6,p+.15,p+.15,red)
            rect(u+1.5,v+1.5,p-4,p-4,green if on else paper)
        else:
            rect(u,v,p-1,p-1,fill)


def table(y,label,headers,cols,rows,focus=(),stride=25):
    text(51,y,label,B,10,muted)
    for j,h in enumerate(headers):
        text(cols[j],y,h,B,10,muted,'right')
    y+=8
    for i,row in enumerate(rows):
        if i in focus:
            rect(48,y,516,stride,mint)
        rect(48,y,516,.55,rule)
        text(51,y+stride*.68,row[0],B if i in focus else H,11)
        for x,s in zip(cols,row[1:],strict=True):
            text(x,y+stride*.68,s,M,11,green if i in focus else ink,'right')
        y+=stride
    rect(48,y,516,.6,rule)
    return y


title(1,'The observation','The eight that became a one')
para(136,'Somebody wrote an eight. The little machine agreed. We let it give up one row of the image, then another. By the time it had given up four, it was reading a one. The handwriting had stayed exactly the same.',205,size=16)
for i,j in enumerate([0,4,5]):
    v=views[j]
    mask=int(v['mask'],16)
    x=132+174*i
    picture(x-48,218,word,mask,96)
    digit=min(range(10),key=lambda k:((word^int(demo['centers'][k],16))&mask).bit_count())
    text(x,337,['All pixels','Four rows','Exact selection'][i],B,11,green,'center')
    text(x,358,f'{mask.bit_count()} pixels, reads {digit}',R,13.5,ink,'center')
para(385,'Figure 1. The ninth test image in UCI Optical Digits [1]. Peach marks the positions the classifier ignores. We chose this example to show the first correct answer the four-row version lost.',420,size=10.8,face=H,col=muted)
sub(448,'Which pixels can it safely ignore?')
para(475,'The processor had to give up entire rows. We asked what would happen if the compiler could keep individual pixels instead. Could it preserve every answer the machine would ever give, including its mistakes?',545)
para(545,f"On the first model the answer was exactly {proof['count']} of 64 pixels. On a second collection of handwriting [2], the same rule required {transfer['exact_pixels']}. We can show why each retained pixel matters. You can change it yourself in the workbench.",600)
rect(48,619,516,80,mint)
para(642,'The smaller circuit worked. The stronger bet failed. The processor could use its current design to choose the next one. Rebuilding it cost far more than updating a register. A timing gain survived even when we replaced all the ink with zeros.',688,x=61,w=490,size=13.4)
link(48,724,'Open the project',source)
link(175,724,'Download the offline workbench',repo+'raw/refs/heads/main/pulse/studio.html')
link(400,724,'Get the circuit kit',repo+'raw/refs/heads/main/pulse/pulse-kit.zip')

title(2,'An all-input guarantee','One square that cannot go')
pair=proof['witnesses'][0]
picture(50,130,pair['x'],2**64-1,87,pair['bit'])
picture(157,130,pair['y'],2**64-1,87,pair['bit'])
for i,key in enumerate(['class_x','class_y']):
    text(94+107*i,236,'Reads '+str(pair[key]),B,11,green,'center')
para(145,'Cover the outlined square. There is now no way to tell the two pictures apart. The classifier gives them different names. Any rule that always skips this square must get at least one of those names wrong.',231,x=269,w=288,size=14.3)
para(266,'Figure 2. We constructed this pair. The certificate contains a pair for every essential position.',290,size=10.8,face=H,col=muted)
sub(306,'The rule')
para(333,'Make one black-and-white template for each digit. Count the places where the input and each template differ. The smallest count wins. If two counts tie, choose the lower digit. We want the smallest fixed set of positions that preserves that decision on every binary image.',391)
para(416,'Keep exactly the positions where the templates disagree. At every other position, a mark adds the same cost to every candidate. We can remove all such positions together without changing any comparison.',463)
sub(496,'Why each remaining position has a witness')
para(524,'Pick a position. Among all pairs that differ there, take the nearest two templates, A and B. Break distance ties by the earlier first index, then the earlier second. Walk from A to B, changing each differing pixel once. Change the chosen pixel just after the halfway point, rounding the number of earlier changes down.',605,size=13.7)
para(616,'Along this walk, a template on A’s side of the chosen pixel cannot be nearer than A. Otherwise it would give a shorter route to B, contradicting the choice of the pair. The index rule settles equalities. The same argument holds on B’s side. The selected step therefore changes the winner from A to B.',695,size=13.7)
link(48,723,'Proof with ties and limits',source+'SUPPORT.md')
link(213,723,'All 35 witness pairs',source+'support.json')
link(360,723,'Circuit-level argument',source+'STRUCTURE.md')

title(3,'The experiment','Who did the designing?')
para(132,'A computer on the desk fitted the ten templates. A simulated RISC-V processor then read 32 digits. It tried dropping each remaining row on 128 other labeled images and chose the highest score. A tie cost the topmost tied row. It did this four times, with fresh images each time.',200)
para(223,'The processor made the choices. On Optical Digits, our compiler turned them into circuits. A second version could set all 64 switches in one instruction between requests. We tested both versions, then carried the second to Semeion.',283)
sub(312,'How many digits did it read correctly?')
names=['Start','First change','Second change','Third change','Fourth change','Best four rows on design data','Exact compiler']
table(340,'Selection',['Pixels*','Optical / 1,797','Semeion / 312'],[292,427,559],
      [(name,[64,56,48,40,32,32,'35 / 60'][i],f"{accuracy['test_hits'][accuracy['order'].index(key)]:,}",
        transfer['correct'][transfer['order'].index(key)])
       for i,(name,key) in enumerate(zip(names,['G0','G1','G2','G3','G4','one_shot','exact'],strict=True))],
      focus=(0,6),stride=23)
para(531,'* Each row has eight pixels. The exact selection depends on the fitted templates. The two experiments used different images. The second uses a project split without writer identifiers.',565,size=10.5,face=H,col=muted)
para(595,'On Optical Digits the four changes led to the very same rows as a single search over all 70 possibilities. It was a costly tie. The last design lost 250 correct answers and recovered 126. On Semeion it finished two answers behind the single search.',660)
para(685,'We required the four-row design to stay within two percentage points of both rivals. It had already failed on validation, with 113 of 152 correct against 128. The preset rules required us to show the test result anyway.',730,size=13.4)

title(4,'Cost and controls','A saving without a single digit')
para(133,'At first the special instruction looked fast. Then we taught the ordinary program to skip empty rows and reuse the counts it already had. In one version the machine with the instruction finished the whole job 301,288 cycles sooner. Its search alone took 1,815 cycles longer. It earned the time back reading digits.',201)
sub(234,'Give both programs the same reading job')
para(261,'We kept the same hardware for reading, installing and checking each change. In the larger program, the best policy used the instruction for two searches and software for the next two. In the smaller program, using the instruction in all four searches won. We chose both programs on the first collection and kept them unchanged.',326)
table(361,'Input',['Switch (scaled)','Keep (small)','Cycles saved'],[325,443,560],
      [(label,f'{s:,}',f'{t:,}',f'{t-s:,}') for label,s,t in demo['comparisons']],focus=(0,5),stride=22)
small=transfer['counts']['small']['arms']
loss=small['3']['total']-small['0']['total']
para(519,f'The table compares two different binaries in simulated cycles, including image load and startup. Within the small binary alone, switching on Semeion cost {loss:,} extra cycles. Random trials have random templates, pixels and labels. The last trial sets all three to zero.',563,size=10.6,face=H,col=muted)
para(587,'The first two savings differ by two cycles. The last four show how little that agreement tells us about handwriting. Even when every possible removal tied, the same saving appeared. Both programs still had to go through the same loop sizes.',645)
rect(48,651,516,75,tan)
para(674,'The switch saved 0.66% on Semeion. We had required 5% plus a quality check. Both failed. A fixed processor ran both programs. These measurements give us no evidence of compounding improvement.',719,x=61,w=488,size=13.3)

title(5,'Reproduction and scope','What the bill includes')
costs=demo['costs']
table(133,'Optical Digits, initial history',['After startup','Cold start'],[393,557],
      [(name,f"{ledger[key+'_s']*1000:,.2f} ms",f"{ledger[key+'_cold_s']:.2f} s")
       for name,key in [('Keep original hardware','retained'),('Write a mask','live'),('Rebuild four times','static')]],
      focus=(1,),stride=22)
para(230,'Execution uses simulated cycles at 25 MHz. Rebuilding adds observed serial generation, checks, synthesis, routing and packing for seed 7 on an M4 Pro. We grant free transfer. Cold starts include firmware and the initial circuit build. A warmed native Mac program needed about 4.09 microseconds per history.',304,size=13.3)
sub(328,'A smaller classifier can mean a bigger processor')
table(357,'ECP5 logic cells',['Full','Exact','Difference'],[348,444,557],
    [(name,f'{x:,}',f'{y:,}',f'{y-x:+,}') for name,x,y in [
      ('Optical classifier',*demo['dedicated']),
      ('Semeion classifier',*[transfer['circuits'][k][0]['cells'] for k in ('direct','reduced')]),
      ('Optical processor',views[0]['comb'],views[5]['comb'])]],stride=22)
para(459,'The original processor counts all 64 bits. Its replacement keeps that ability and adds a 35-bit count. We used three placements per design. These are routed estimates. No physical board was tested.',511,size=13.1)
para(532,'For each classifier, a separate checker follows every wire through the adders, comparisons and two registers before device mapping. The guarantee assumes a correct Yosys front end and checker. We also ran 1,867 and 1,713 test vectors per version. No human peer review or historical priority is claimed.',592,size=12.9)
rect(48,608,516,.7,rule)
link(48,630,'[1] Alpaydin & Kaynak, Optical Recognition of Handwritten Digits, UCI (1998)','https://doi.org/10.24432/C50P49')
link(48,650,'[2] Semeion Handwritten Digit, UCI (1998)','https://doi.org/10.24432/C5SC8V')
text(48,671,'Both data sources are CC BY 4.0. We pooled pixels, fitted templates and created evaluation splits.',H,10,muted)
text(48,689,'Codex implemented the experiments with subagent checks. Gemini challenged the proof and software.',H,10,muted)
link(48,717,'Replay using make pulse',source)
link(210,717,'Protocol',source+'PROTOCOL.md')
link(296,717,'Adversarial review',source+'REVIEW.md')
link(431,717,'Full cost ledger',source+'results.json')
c.save()
print(out)
