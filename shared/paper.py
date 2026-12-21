"""Vector working paper. Run make shared-paper after installing ReportLab."""
import json,math
from pathlib import Path
from reportlab.lib.colors import HexColor as color
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas
from .weighted import theory

INK='#1A2B35'
GREEN='#006B60'
RUST='#A73D1F'
BLUE='#275E96'
GREY='#4A6071'
PALE='#EAF3F1'
LINE='#D4E0E4'
WHITE='#FFFFFF'
P='Times-Roman'
H='Helvetica'
B='Helvetica-Bold'
T='Times-Bold'
M='Courier-Bold'
I='Times-Italic'
R=json.loads(Path('turning/results.json').read_text())
STEPS=R['steps']
BOX=json.loads(Path('turning/boxes.json').read_text())
TOTAL=16
URL='https://github.com/CheickDiakite-yikes/recursive-hardware'
NEW=URL+'/tree/main/turning'
ROOT=URL+'/tree/main/shared'
WIDTH=510
load=lambda f:json.loads(Path('shared',f).read_text())
A=load('results.json')
D=load('migration.json')
design=D['designs']
loop=A['loop']
OUT=Path('output/pdf/shared.pdf')


def text(x,y,s,size=10,font=H,ink=INK,align='left',link=None):
    s=str(s)
    w=c.stringWidth(s,font,size)
    if align=='right':x-=w
    if align=='center':x-=w/2
    if min(x,y)<0 or x+w>608 or y>788:raise ValueError((x,y,s))
    c.setFillColor(color(ink));c.setFont(font,size);c.drawString(x,y,s)
    if link:c.linkURL(link,(x,y-2,x+w,y+size),relative=0,thickness=0)


def rect(x,y,w,h,col):
    c.setFillColor(color(col));c.rect(x,y,w,h,stroke=0,fill=1)


def line(x,y,u,v,col=LINE,weight=.65):
    c.setStrokeColor(color(col));c.setLineWidth(weight);c.line(x,y,u,v)


def dot(x,y,r,col):
    c.setFillColor(color(col));c.circle(x,y,r,fill=1,stroke=0)


def para(y,s,x=51,w=WIDTH,pt=12.3,lead=15.6,font=P,ink=INK):
    for row in simpleSplit(s,font,pt,w):
        text(x,y,row,pt,font,ink)
        y-=lead
    return y


def section(y,title):
    text(51,y,title,15,T,GREEN)
    return y-21


def page(n,topic,title):
    if n>1:c.showPage()
    c.bookmarkPage(str(n));c.addOutlineEntry(title,str(n))
    if n>1:text(51,748,'The fourth plan',12,I,INK)
    else:text(51,748,'Recursive hardware research',10,B,GREEN,link=URL)
    text(561,748,topic,9.4,H,GREY,'right')
    line(51,736,561,736)
    text(51,693 if n>1 else 681,title,29 if n>1 else 45,T)
    line(51,47,561,47)
    text(51,29,'Working paper   /   21 December 2026   /   Not independently reviewed',8.5,H,GREY)
    text(561,29,f'{n}   /   {TOTAL}',9,B,INK,'right')


def story(y,s):
    return para(y,s,pt=14.1,lead=18.7)


def jump(x,y,label,n):
    text(x,y,label,10,B,GREEN)
    c.linkAbsolute(label,str(n),(x,y-4,x+c.stringWidth(label,B,10),y+12),thickness=0)


def table(y,head,rows,widths,h=21,pt=9.4):
    if sum(widths)!=WIDTH:raise ValueError(widths)
    for j,row in enumerate([head]+rows):
        y-=h
        if j==0 or j%2==0:rect(51,y,WIDTH,h,INK if not j else PALE)
        x=51
        for k,(s,w) in enumerate(zip(row,widths,strict=True)):
            font=B if j==0 or k==0 else H
            if c.stringWidth(str(s),font,pt)>w-11:raise ValueError((s,w))
            text(x+w-6 if k else x+6,y+h*.5-pt*.34,s,pt,font,INK if j else WHITE,'right' if k else 'left')
            x+=w
    line(51,y,561,y)
    return y


def note(y,s):
    return para(y,s,pt=10,lead=13.4,font=H,ink=GREY)


def end(y,name,ref):
    if y<68:raise ValueError(('overflow',name,y))
    text(51,59,name,9.2,B,GREEN,link=ref if ref.startswith('https:') else ROOT+'/'+ref)
    print(name,'bottom',round(y,1))


def plot(x,y,w,h,xmax,ymax,xt,yt,curve,series,fmt):
    X=lambda t:x+w*t/xmax
    Y=lambda t:y+h*t/ymax
    for t in yt:
        line(x,Y(t),x+w,Y(t))
        text(x-6,Y(t)-3,fmt(t),8,H,GREY,'right')
    for t in xt:
        text(X(t),y-12,f'{t:g}',8,H,GREY,'center')
    line(x,y,x+w,y,GREY)
    last=(x,Y(curve(0)))
    for i in range(1,181):
        v=xmax*i/180
        xy=(X(v),Y(curve(v)))
        line(*last,*xy,GREEN,1.7)
        last=xy
    for points,col in series:
        for a,b,lo,hi in points:
            line(X(a),Y(lo),X(a),Y(hi),col,1)
            for mark in [lo,hi]:line(X(a)-2,Y(mark),X(a)+2,Y(mark),col)
            dot(X(a),Y(b),2.55,col)


def first():
    page(1,'An experiment in processor design','The fourth plan')
    text(52,648,'Can a processor help design its own successor?',20,I,GREEN)
    y=story(601,"On the fourth try the machine found a plan it could never beat.")
    y=story(y-5,"It went on looking.")
    y=story(y-12,"We know this because we kept the list. There were fifty-six plans in all. The fourth earned 3,392 points. The thirty-first earned just as many. At the end of the list, the machine reported the fourth plan.")
    y=story(y-11,"We had been watching the clock. It took us a little longer to see what was sitting there in the fourth line.")
    base=y-113
    for i,v in enumerate(R['old']['ordered']):
        x=53+i*9.1
        best=v==R['old']['best']
        rect(x,base,5.5,84*v/3392,GREEN if best else '#B3C6C9')
        if best:
            text(x+2.75,base+93,f'Plan {i+1}',10,B,GREEN,'center')
    line(51,base,561,base,GREY)
    y=note(base-17,'The score of each plan, in the order the machine tried them. The two dark bars mark the highest score. A point is one instruction the plan could save in the work we recorded.')
    y=story(y-14,"A processor is the part of a computer that carries out instructions. We built a working model of one inside a laptop. We gave it a program that looks for short runs of instructions it can turn into a single new one.")
    y=story(y-10,"We ran the same search twice. When the program could use its first shortcut to choose a second, it finished 1,408 clock ticks earlier, a saving of 6.10%. Both runs chose the same plan.")
    y=story(y-10,"Then we asked how many of those ticks either search needed to spend.")
    jump(51,90,'The experiment   2',2)
    jump(226,90,'The stamp puzzle   3',3)
    jump(413,90,'Methods and proofs   9',9)
    if y<101:raise ValueError(('first',y))
    end(y,'Read the original log and replay the two searches','README.md')


def stop():
    page(2,'The experiment','How soon could it have known?')
    y=story(657,"Each plan had room for three shortcuts. The program had eight to choose from. To make a plan, it picked three and counted how much work they would save together.")
    y=story(y-10,"Here is what each shortcut could save on its own. The letters follow the order in which the program met them.")
    for i,v in enumerate(R['old']['single']):
        x=51+64*i
        on=i in (0,1,5)
        rect(x,y-66,61,55,PALE if on else '#F4F5F5')
        text(x+30.5,y-30,'ABCDEFGH'[i],10,B,GREEN if on else GREY,'center')
        text(x+30.5,y-54,f'{v:,}',17,T,GREEN if on else INK,'center')
    y=story(y-95,"Take the three biggest numbers. There are several ways to pick the last one. Plan four chose A, B and F.")
    text(306,y-20,'3,347  +  30  +  15  =  3,392',23,T,GREEN,'center')
    y=story(y-53,"Two shortcuts sometimes save the very same step. You can cross it off only once. That makes the sum a ceiling. A plan can fall short of it, but no plan can go higher.")
    y=story(y-10,"Plan four reached the ceiling. That was enough to settle the question, even with fifty-two plans still on the list.")
    y=section(y-16,'What it cost to find out')
    y=story(y,"We built two versions of a new program. One checked every plan. The other paid for adding up those three numbers and stopped if it reached their sum. Both ran in software with the score log off.")
    rows=[]
    for name,k in [('The original list','old0'),('A list with overlapping shortcuts','overlap0')]:
        a,b=R['pilot'][k]
        rows.append([name,f'{a:,}',f'{b:,}',f'{abs(a-b):,} '+('fewer' if a>b else 'more')])
    y=table(y-1,['Clock ticks','Try every plan','Check the sum','Difference'],rows,[196,104,112,98],24,10.3)
    y=story(y-24,"On the second list no plan could reach the ceiling. The program checked them all and paid for the extra arithmetic besides.")
    end(y,'Inspect both versions, including the runs with the score log on',NEW+'/README.md')


def cat():
    page(3,'A pencil experiment','One more cat')
    y=story(655,"Suppose you have a box of rubber stamps, one for each letter of the alphabet. Your job is to print nine little cards.")
    for i,(label,n) in enumerate([('CAT',4),('CAR',3),('CAN',2)]):
        for j in range(n):
            x=52+j*103
            b=y-47-41*i
            rect(x,b,94,35,'#F1F5F3')
            text(x+27,b+10,label[:2],20,M,GREEN)
            text(x+51,b+10,label[2],20,M)
        text(559,b+11,f'{n} copies',11,H,GREY,'right')
    y=story(y-159,"That will take 27 presses. You can have one new stamp made. It can carry two letters or three. What would you put on it?")
    y=story(y-10,"CAT is tempting. There are four cats, more than anything else. Each one would take a single press where it used to take three. That saves eight presses.")
    y=story(y-10,"Now put a finger over the last letter of every card.")
    y=story(y-10,"What’s left is CA, nine times. A stamp for CA saves just one press at a time. But it saves one on every card. The job takes 18 presses instead of 19.")
    y=story(y-10,"Add one more cat. The whole word saves ten presses. The two letters save ten, too. One card has taken away the advantage of sharing.")
    y=section(y-16,'Where the stamps meet the machine')
    y=story(y,"In our simplest model a letter stands for an instruction. A card is a short job, and its number of copies tells us how often the job runs. A new stamp stands for one shortcut the processor can learn. Each costs one place in the box.")
    y=story(y-9,"Counting presses lets us ask a precise question. Timing a processor takes a separate experiment. A single instruction can take several ticks.")
    end(y,'See the exact rule for unequal numbers of copies', 'WEIGHTED.md')


def replacements():
    page(4,'Three letters','What if the box is already full?')
    y=story(655,"This time you have room for three new stamps. Start with the three whole words you print most often.")
    for i,(words,n) in enumerate([('CAT    CAR    CAN',9),('DOG    DOT    DOE',5),('PEN    PET    PEA',5)]):
        b=y-39-i*34
        text(65,b,words,17,M)
        text(292,b+1,f'{n} copies of each',12,H,GREY)
        text(548,b+1,'shared pair   '+words[:2],11,B,GREEN,'right')
    y=story(y-138,"CAT, CAR and CAN save two presses apiece on 27 cards. That’s 54 presses saved. Allow one shared pair and two whole words. The best you can do is 51. With two shared pairs and any whole word you can get to 52. Try CA, DO and PEN.")
    y=story(y-10,"Now give up all three whole words.")
    y=story(y-10,"CA saves 27 presses. DO saves 15. PE saves 15. Together they save 57. If you insist on making a gain at every step, you will put the old stamps back in the box and never see the better plan.")
    y=section(y-17,'How far must we be willing to look?')
    y=story(y,"In this example no pair of letters occurs in more than three different words. A hundred copies of CAT would still count as just one word for this purpose.")
    y=story(y-10,"We found a general rule. Suppose your words are all three letters long. Count how many different words contain each pair of neighbors, in order. Write down the largest count.")
    y=story(y-10,"If you started with the most useful whole words and a better plan exists, you never have to replace more stamps than that number to get a gain. You may have to replace exactly that many. The example above makes you do it.")
    y=story(y-10,"The proof rests on a small fact you can see in CAT. You can use CA or AT. You can’t use both. Each would need the A.")
    end(y,'Read the exchange proof and check the family of tight examples',NEW+'/PROOF.md')


def square():
    page(5,'Four letters','A box of sixteen stamps')
    y=story(655,"Add a fourth letter and there is room for two stamps side by side. That small change breaks the rule.")
    top=y-5
    for i,pair in enumerate(['AB','CD','EF','GH']):
        yy=top-53-30*i
        text(65,yy,pair,12,M,GREEN)
        for j,last in enumerate(['IJ','KL','MN','OP']):
            x=95+63*j
            if not i:text(x+30,top-21,last,12,M,GREEN,'center')
            rect(x,yy-8,60,28,'#F7E6D9' if not i+j else PALE)
            text(x+30,yy+1,pair+last,13,M,INK,'center')
    para(top-28,"Each row starts with the same two letters. Each column ends with the same two. Print six of every card except the shaded one. Print five of that one.",367,191,12.4,16,H,GREY)
    y=story(top-182,"There are 95 cards here. Now add eight other four-letter words, four copies of each, using fresh letters. They share no pairs with one another or with the square.")
    y=story(y-9,"Fill the box with the sixteen whole words in the square. Each takes one press. For the 32 other cards you still need four presses apiece.")
    y=table(y-1,['In the box','Square','Other cards','Total presses'],
            [['16 whole words','95','128','223'],['8 pairs and 8 other words','190','32','222']],[211,80,102,117],24,10.8)
    y=story(y-25,"The second plan uses AB, CD, EF, GH and the four column stamps, leaving eight places for the other words. The reward for all that trouble is one press.")
    y=story(y-10,"Here is the part that surprised us. Keep even one of the original sixteen stamps and you cannot save that press. Every original stamp has to go.")
    y=story(y-10,"We can make examples like this as large as we please. Every pair still appears in at most four words. The proof on page 12 explains what holds them together.")
    end(y,'Check the arithmetic for every subset of row and column stamps',NEW+'/distance.json')



def peak():
    page(6,'One change at a time','The price of one press')
    y=story(655,"Suppose the stamp maker will trade with you. Bring back an old stamp and take home a new one. One trade a day. Every evening you have to print the cards for the next morning.")
    y=story(y-10,"You start at 223 presses. You know how to finish at 222. How hard will the hardest evening be?")
    b=y-163
    counts=[223]+[r['presses'] for r in BOX['path']]
    for v in [222,230,240,245]:
        yy=b+5.1*(v-222)
        line(91,yy,543,yy)
        text(81,yy-3,v,10,H,GREY,'right')
    previous=None
    for j,v in enumerate(counts):
        x=94+28*j
        yy=b+5.1*(v-222)
        if previous:line(*previous,x,yy,GREEN,1.9)
        dot(x,yy,3.4,RUST if v==245 else GREEN)
        if not j%2:text(x,b-17,j,10,H,GREY,'center')
        previous=x,yy
    text(316,b-36,'Stamps traded',10,H,GREY,'center')
    text(318,b+131,'245 presses',11,B,RUST,'center')
    y=story(b-68,"Here is one way through. On the first day, trade ABIJ for a stamp for one of the other words. You lose fifteen presses on the five copies of ABIJ and save twelve on the other cards. That evening takes 226 presses.")
    y=story(y-9,"By the sixth evening you’re up to 245. Perhaps you could have chosen better. We tried to find a gentler way.")
    y=story(y-9,"Count how many of the eight row and column stamps you own. You start with none and end with eight. Even if you trade back and forth, there must be an evening when you own exactly four.")
    y=story(y-9,"With four of them, the very best box takes 245 presses. The line above never goes higher. So the answer is exact. To save one press a day in the end, you have to spend 22 extra on the hardest day.")
    y=note(y-9,"We counted every possible choice of 16 stamps from 120 by grouping boxes with the same shared pairs. Only one box beats 223. You can follow these 16 trades in the interactive example linked below.")
    end(y,'Download the stamp puzzle and step through all sixteen trades',URL+'/blob/main/turning/desk.html')


def again():
    page(7,'Back at the processor','The second shortcut gets a turn')
    y=story(656,"The stamp puzzle tells us what can happen in a model. We wanted to see what happened in our program. We gave the version that knew when to stop a new list. This time the list came from the program itself. As it looked up numbers and added scores, it ran the same little stretches of code over and over. Our laptop counted them.")
    y=story(y-10,"One particular pair of instructions ran 37,103 times on our test job. The program chose to make that pair a single instruction. We built it into the model.")
    y=story(y-10,"Then we saved the machine at the instant before its next search. We let it run twice from that point. Once it had to do the old steps. Once it could use its new instruction. We counted the ticks until each run finished.")
    y=section(y-15,'The time needed to choose the next instruction')
    rows=[]
    for i,name in [(1,'Use the first to choose the second'),(2,'Use the second to choose the third')]:
        a,b=STEPS[i]['search']
        rows.append([name,f'{a:,}',f'{b:,}',f'{a-b}'])
    y=table(y,['What changed','Off','On','Ticks saved'],rows,[249,77,77,107],26,10.8)
    y=story(y-26,"For the second comparison we left the first shortcut on in both runs. That way the second had to earn its own keep.")
    y=story(y-10,"It did. The machine used the second instruction forty times before it announced its choice of a third. It saved 160 more ticks on that search.")
    y=section(y-15,'What the new instructions did on the job')
    y=story(y,"Before we ran the test we asked each addition to cut at least 1% from the time for a whole job and for the same job with its short sequences reversed. The first saved about 8.38%. The second saved 0.82%. The third saved less than one hundredth of one percent.")
    y=story(y-9,"We were getting a quicker answer to a question we had been asking over and over. We still had to find out whether it paid to ask it again.")
    end(y,'Read the rule we recorded before these runs',NEW+'/PROTOCOL.md')


def once():
    page(8,'The comparison that decided it','What the first plan held')
    y=story(655,"We went back to the first search of the new program. It had been asked to choose three instructions. Our rules allowed it to install just one. The two we left out were still there in the record.")
    y=story(y-9,"They were the very two the machine would choose in the next two searches, in the same order.")
    y=story(y-9,"We put all three in at once. We compared the finished programs down to the last bit. They were identical.")
    y=section(y-16,'How much work went into choosing them?')
    for i,(label,n) in enumerate([('Three searches, with upgrades',R['staged']),
                                  ('One search, before any upgrade',STEPS[0]['software']),
                                  ('One pass through six counts',STEPS[0]['direct'])]):
        b=y-18-i*32
        text(52,b,label,11,H)
        rect(230,b-2,235*n/R['staged'],12,[GREY,GREEN,RUST][i])
        text(559,b,f'{n:,} ticks',11,B,INK,'right')
    y=story(y-117,"Why is the last bar so short? On this list no pair of instructions belonged to two different groups. The laptop checked that fact and supplied the counts. A smaller program could read them once and take the three biggest savings for whole groups. It needed 835 ticks.")
    y=story(y-10,"These counts leave out the laptop’s work. Charging for the extra builds would make the longer route more expensive still.")
    y=story(y-10,"One program on one simulated processor gives us little ground for saying what other machines will do. But we know what happened to this one. Each of its first two inventions helped it look for the next. The first search alone had already supplied every instruction we built.")
    y=story(y-10,"We began by wondering how fast a machine could learn to do its own work. The fourth line of an old list taught us to ask which work it could leave undone.")
    end(y,'Check the two finished programs and every recorded search',NEW+'/results.json')


def methods():
    page(9,'How to check the experiments','One checkpoint, two futures')
    y=para(660,"Our laptop runs a model of a small RISC-V processor called PicoRV32. The laptop identifies legal instruction sequences, counts their uses, builds the circuits and checks the answers. The program inside the model ranks plans. It receives no winning plan. All cycle counts below come from simulation.")
    y=section(y-9,'The original fork on page 1')
    y=para(y,"The first custom operation doubled a number, cleared its two low bits and added a second number. It replaced code at two places. We saved the processor state and kept that circuit present in both runs. One path did the arithmetic in software. The other used the circuit 172 times by the last score and 176 times in all. The software path used it zero times. All 56 ordered scores agreed.")
    y=table(y-4,['Recorded event','Software','With circuit','Ticks saved'],
            [['First item reported','22,485','21,109','1,376'],['Successor reported','22,852','21,452','1,400'],
             ['Selection finished','23,085','21,677','1,408']],[215,95,105,95],21,10.1)
    y=para(y-20,"The chosen successor computes eight times one input plus the other, familiar address arithmetic [6]. Installed at five places, it cut the full job from 2,179,692 to 2,166,304 cycles. The reversed version fell from 2,179,761 to 2,166,373. Both saved 0.614%. Both runs missed the 1% requirement. There was no common discovery deadline. The stopping experiment on page 2 came after we had read these logs.")
    y=section(y-10,'A separate program on pages 7 and 8')
    rows=[]
    for i,s in enumerate(STEPS):
        rows.append([['Original','First','Second','Third'][i],f"{s['strict'][1]:,}",f"{s['mirror'][1]:,}",f"{s['logic']:,}",f"{s['mhz']:.2f}"])
    y=table(y,['Last addition','Job cycles','Reversed','Logic cells','Min MHz'],rows,[115,105,104,99,87],20,10.2)
    y=para(y-19,"The new program checked the ceiling without recording intermediate scores. Its first shortcut shifts right by one bit and masks the result. The next multiplies by 16 and adds. The last inverts the high bit, isolates it and adds two. Each row includes all preceding additions. The whole model met 25 MHz in all three layouts. Page 16 gives the hardware limits.")
    y=para(y-6,"Three searches without these circuits took 21,251 cycles in total. Using them took 20,655. For the final search alone, keeping only the first took 7,380, using both took 7,220 and disabling both took 7,664. Comparing the last two counts alone would credit the second circuit for work the first did.")
    end(y,'Inspect the new logs, proofs and checkpoints',NEW+'/README.md')


def solver():
    page(10,'Checking the software','The cost of crossing things off')
    y=para(658,"Choose three stamps for fifteen distinct three-letter words. We asked several programs to find the best score. Each answer had to match a separate check of all plans.")
    y=section(y-10,'A rule cheap enough to use')
    y=para(y,"Cross off any pair that appears in only one or two different words. Even if both need it, a stamp for the more frequent word saves at least as much. In the first 80 problems we also used the frequency rule on page 13. We tried surviving pairs in groups and filled the remaining places with whole words. This beat a program that looked up the scores of every plan by a factor of 66.51 at the median.")
    y=para(y-6,"That opponent had to finish the list. We gave the next one a way out. It kept the best score so far and skipped whole groups of plans whenever even their most generous possible score could only tie it. This is called branch and bound.")
    labels=[('01','Simple count','Branch and bound'),('12','Sort by frequency','Simple count'),
            ('03','Check a price','Branch and bound'),('04','Fill remaining slots','Branch and bound')]
    rows=[]
    for code,cand,reference in labels:
        d=A['prune']['0'][code]
        rows.append([cand,reference,str(d['wins'])+'/80',f"{d['median']:.3f}x",f"{d['min']:.3f}x"])
    y=table(y-5,['Method','Compared with','Faster','Median','Worst'],rows,[132,143,70,82,83],23,10.1)
    y=note(y-16,"A second set of 80 problems. Divide the other program’s cycles by the method’s cycles. A ratio above one favors the method. Each row includes the cost of its own checks.")
    y=para(y-10,"The simple count won 77 times. All three losses came from problems with just three letters to choose from. In the worst, n3i2, both programs scored eleven. Counting cost 19,451 cycles. The other program used 18,887.")
    y=para(y-6,"Sorting by frequency lets us eliminate more pairs (page 13). It beat the simple count just three times. On n8i13 both methods could stop as soon as they saw the top three choices. Sorting still took time. The bill went from 9,951 cycles to 13,603. Checking a price instead took 8,906.")
    y=section(y-9,'Why the first comparison was so large')
    y=para(y,"On the original test problem, scoring everything cost 2,326,932 cycles. Table lookup cut that to 486,385. A check using left and right pairs needed 38,639. Adding the simple count to branch and bound brought the cost to 23,026. The programs do different work. These differences cannot be attributed to a new circuit.")
    y=note(y-7,"At 3, 5, 8 and 16 letters (20 cases each, half with equal counts), median ratios were 1.027, 1.309, 1.181 and 1.213. Both sets used a simulated core with no custom operations.")
    end(y,'Review the generator, all losses and the comparison rules','PRUNING.md')


def clocks():
    page(11,'Changing the program','How long is a tick?')
    y=para(658,"Five faster programs seemed to have no use for the old shortcut. We had missed a trick. Give it seven at both inputs. Out comes 56 + 7, or nine times seven. Letting the inputs share a register and accepting either order of addition saved 960 cycles per program over eight jobs. The simple count went from 112,305 to 111,345.")
    y=para(y-6,"For that program we asked the original designer to pick replacements. Planning fell from 10,389 cycles to 9,701 with the old hardware on. A direct scan of the six independent counts took 787. The chosen circuits multiply by four or sixteen before adding. We call these shifts of two or four bits.")
    labels=[('inherited','Old hardware'),('replacement','Chosen shifts 2, 4'),('two_fixed','Fixed shifts 2, 4'),('three','Fixed shifts 1, 2, 3'),('four','Fixed shifts 1 to 4'),('active','Fixed shifts 2 to 4')]
    rows=[]
    for k,label in labels:
        v=design[k]
        rows.append([label,f"{v['cycles']:,}",f"{(1-v['cycles']/v['base']):.2%}",f"{v['logic']:,}",f"{min(v['original']):.2f}"])
    y=table(y-1,['Design','Cycles','Saved','Logic cells','Min MHz'],rows,[165,92,75,90,88],20,10.1)
    y=note(y-16,"The same 20 new tasks took 281,236 cycles in software. Each design used 509 flip-flops, 16 memory blocks and no multipliers. Clock estimates are minima over three initial layouts. We added the fixed 2, 4 and 2 to 4 controls after seeing which operations ran.")
    y=section(y-10,'Twelve more ways to lay out the circuits')
    y=para(y,"At 25 million ticks per second the four-shift design wins. But a signal may take longer to travel across one layout than another. We divided each cycle count by that layout’s estimated clock rate, then divided the time for four shifts by the time for the chosen two. Above one, the chosen two finish sooner.")
    ratios=design['four']['ratio']
    base=y-61
    line(69,base,550,base,GREY)
    for i,v in enumerate(ratios):
        x=87+i*40
        yy=base+240*(v-1)
        col=RUST if v<1 else GREEN
        line(x,base,x,yy,col,1.6)
        dot(x,yy,3.4,col)
        text(x,yy+(8 if v>1 else -14),f'{v:.3f}',8.8,B,col,'center')
        text(x,base-37,str(101+i),9,H,GREY,'center')
    text(64,base-3,'1',9,H,GREY,'right')
    y=para(base-57,"The chosen two won ten of twelve estimates, losing on layouts 103 and 109. The median ratio was 1.043. A fixed copy tied them every time. Three active shifts took less space than two.")
    end(y,'Check all placement seeds, timing estimates and adverse layouts','ROUTES.md')


def proof():
    page(12,'Mathematical notes','Why the box must be emptied')
    y=para(656,"On page 5 a spare whole word is worth twelve presses saved. Think of twelve as the price of a place in the box. Circle the row and column stamps you want. Every circle costs twelve. How much can the square repay?")
    y=para(y-6,"An ordinary word such as CDKL has six copies. Its whole stamp saves eighteen. Give that stamp up, use one circled pair six times and spend the freed place on a spare. You have eighteen again. With both pairs you gain six. The five-copy word can add at most two more to the calculation.")
    y=para(y-6,"Share the cost of a circle equally among its four squares. That’s three per square. A square with both ends circled earns six and owes six. A square with just one end circled earns nothing extra and owes three. If we circle some labels but leave others out, at least one square has just one end circled. Even the five-copy word can’t make up the difference.")
    y=para(y-6,"With every label circled we get the one-press gain. Leave out a spare and we lose twelve. Restoring a stamp from the square earns at most six more. The only way to win is to replace all sixteen.")
    y=section(y-9,'From this square to arbitrarily large boxes')
    y=para(y,"Draw a dot for each row or column and connect the two labels of each word. The argument needs a connected graph with four edges per dot. We can make one of any even size from eight up. With N dots, put half on each side and join each left dot to the corresponding right dot and its next three neighbors, wrapping around. Add N spares and allow 2N slots. Each pair occurs in at most four words. All 2N slots must change.")
    y=section(y-9,'Why the argument for three letters is different')
    y=para(y,"Start from the best whole words. In a better plan assign each printed word to its one purchased stamp, if any. Group each new stamp with the old stamps it displaces on its assigned words. Count a dropped stamp assigned nowhere as a loss of its own. Groups concern separate words, so their gains add.")
    y=para(y-6,"A group dropping r old stamps to buy one frees r - 1 places when r is at least one. Fill those with groups that buy one and drop none. Pair lone losses the same way. Each balanced exchange changes at most d places, where d is the largest number of words containing a given pair. Since the total gain is positive, at least one exchange improves the plan.")
    y=note(y-6,"The binary census checked 393,216 weighted word lists and budgets. Exactly 265 needed three swaps to improve. The linked proof gives tight examples at every d from three up and a four-letter family with a gain of 1/24 of the private score at large distance.")
    y=para(y-6,"AB and IJ can both claim ABIJ. Our grouping would charge the same old stamp twice. For the peak on page 6, four labels give at most four intersections. They can repay at most 24 of the 48 presses owed. Allow two more for ABIJ and the shortfall is still 22.")
    end(y,'See all proofs, the corrected count of spare words and the limits of the result',NEW+'/PROOF.md')


def onset():
    page(13,'Mathematical notes','When does a shared pair help?')
    y=para(657,"Return to three letters. For each pair, sort the copy counts of the different words that contain it, smallest first. If a count falls below the sum of those before it, some box size rewards sharing. If no pair passes that test, whole words alone can match the best score at every size. On page 3, four is less than two plus three. Five is not.")
    y=para(y-6,"To prove the first part, call the count x. Buy every whole word heavier than x. The next whole word saves at most 2x. The pair saves more than 2x among the remaining words. Conversely, if the test fails everywhere, remove a pair and look only at words that lose a saving. Buying the heaviest of these words covers the entire loss, since its count is at least the sum of all the rest. Repeat.")
    y=para(y-6,"With equal counts a pair needs a third distinct word. If each pair occurs in at most three words and the X groups of three have no words in common, the exact gain at k slots among n words of unit weight is")
    text(306,y-5,'min( k, X, floor((n - k) / 2) ).',15,T,GREEN,'center')
    y=note(y-26,"Across 21,108 small collections we checked 101,836 budgets. Dropping the conditions led to 177 formula errors. The weighted test also passed all 65,535 nonempty binary collections with counts from one to three.")
    y=section(y-10,'How often do three words meet?')
    y=para(y,"Draw n distinct words uniformly from an alphabet of q letters. The horizontal scale c is n divided by q to the power 4/3. The green line predicts the chance that some box size rewards sharing as q grows.")
    series=[]
    for q,col in [(8,RUST),(512,BLUE)]:
        series.append(([(v['c'],v['observed']['frequency'],*v['observed']['wilson95']) for v in A['scale'] if v['q']==q],col))
    base=y-144
    plot(88,base,260,127,1.5,1,[0,.5,.75,1,1.25,1.5],[0,.25,.5,.75,1],lambda x:1-math.exp(-4*x**3/3),series,lambda x:f'{100*x:.0f}%')
    text(220,base-30,'Scale c',9,H,GREY,'center')
    for j,(s,col) in enumerate([('Large alphabet limit',GREEN),('512 letters',BLUE),('8 letters',RUST)]):
        dot(382,base+120-j*17,3,col);text(393,base+117-j*17,s,10,B,col)
    para(base+58,"At c = 1 the limit is 73.64%. We saw 72.4% for 512 letters and 53.2% for eight. Sampling independent pair positions instead gave 71.75% for 512 letters.",377,184,10.5,13,H,GREY)
    y=note(base-51,"Each point uses 2,000 draws. Bars show pointwise 95% Wilson intervals. We used 70,000 draws across seven alphabets and five scales. The limit is 1 - exp(-4c³/3). The two pairs in a word share a letter. The proof accounts for the resulting dependence.")
    y=note(y-5,"For any three rows there are eight ways to select a left or right pair. With independent rows, each match across all three has probability 1/q^4. The expected count tends to 4c³/3. Events that share rows require the separate bounds in the proof [3].")
    end(y,'Check the disjoint-group formula, the Poisson approximation and its error bounds','ONSET.md')


def unequal():
    page(14,'Mathematical notes','How often? How much?')
    y=para(656,"Would you choose a box size that helped as often as possible, or one that saved the most work on average? The answers can differ. In a random model with unequal weights, sharing wins most often near 28 places per hundred words. The largest average saving comes earlier, near 20.")
    y=para(y-6,"We drew 4,000 lists of 10,000 words from 1,000 letters. Each list faced eleven box sizes. Blue dots are observations. Green curves are predictions for the limit as the alphabet grows at scale c = 1.")
    rows=A['weighted']['1000']['cells']
    base=y-167
    for j,maximum in [(3,.4),(4,.12)]:
        x=85+253*(j-3)
        text(x,base+148,'Chance of any gain at this size' if j==3 else 'Mean gain in weight units',10,B)
        series=[(v['x'],v['observed'],*v['interval']) if j==3 else
                (v['x'],v['mean'],v['mean']-1.96*v['se'],v['mean']+1.96*v['se']) for v in rows]
        plot(x,base,207,128,1,maximum,[0,.25,.5,.75,1],[0,maximum/2,maximum],
             lambda a:1-math.exp(-4*theory(a,3)/3) if j==3 else 4*theory(a,4)/3,
             [(series,BLUE)],lambda t:f'{t:.0%}' if j==3 else f'{t:.2f}')
        text(x+103,base-30,'Slots divided by words',9,H,GREY,'center')
    y=note(base-51,"The formulas use independent uniform weights between zero and one. Tests used a uniform grid of 2^30 positive values up to one. Bars are pointwise Wilson intervals or 1.96 standard errors. Curves extend the interior limits to the edges. Actual gain is zero at both endpoints.")
    y=section(y-10,'How the calculation works')
    y=para(y,"Charge a price p for each stamp. On a word of weight w a whole stamp offers net value max(2w - p, 0). If a pair already covers it, the value becomes w + max(w - p, 0). The difference is the most that this word can contribute to paying for the pair.")
    y=para(y-5,"Set p to twice the k-th largest weight. For each pair add up those differences and subtract p. The sum of the positive remainders bounds the gain at k slots. A zero tells us that whole words alone are enough. For 100, 101 and 110, one copy each, two slots give a positive bound and no gain.")
    y=para(y-5,"In the growing alphabet limit the groups of three rarely overlap. Small changes in the number of places can be absorbed by words near the cutoff price. The resulting curves peak at 0.2828 and 0.1974. The eleven measured sizes are too far apart to locate either peak that precisely.")
    y=para(y-5,"Across all possible sizes, 48.675% of the lists benefited somewhere. The limiting prediction is 48.658%. Yet at a fraction of 0.20 the average saving was only 0.1022 weight units over the entire list. As a share of total work the gain tends to zero.")
    end(y,'Read the derivation of the two curves and the exact peak calculations','WEIGHTED.md')


def greedy():
    page(15,'Mathematical notes','The most tempting stamp')
    y=para(656,"Look at the four letters in a word such as SAND. If you own AN, the job takes three presses. Adding SA alone or ND alone still leaves three presses. Add both and you can print the word in two. You can put AN aside every time you print. You cannot get back the place it occupies in the box.")
    y=para(y-6,"A greedy planner buys whichever stamp saves the most additional presses today. It can always change how it uses its stamps. In a test with fifteen three-letter words, we scored all 2,925 plans. Just one saved 102 presses. The greedy choices saved 75. Each choice won its round outright.")
    y=section(y-10,'How far can that rule fall behind?')
    y=para(y,"Let k be the number of places. The table gives lower bounds on the fraction of the best possible saving that greedy earns. The last column gives the limiting worst cases across budgets. The proof allows ties to go against the planner.")
    y=table(y-3,['Longest word','Lower bound at k slots','Limit'],
        [['Two','Exact','100%'],['Three','1 - (1 - 1/k) to power k','63.21%'],
         ['Four, k at least 2','[1 - (1 - 2/k) to power k] / 2','43.23%']],[150,260,100],23,10.5)
    y=para(y-22,"A three-letter word has two possible savings. Either pair earns the first. The whole word earns both. If G is the current score and g the best next gain, the best k stamps together cover the gap to the optimum. So the gap is at most k times g. Applying that inequality at each step gives the three-letter bound [1, 2].")
    y=para(y-6,"For four letters the proof instead bounds the optimum by 2G + kg. A stamp in the middle can interfere with two others. A family built around this obstruction approaches the limit. With 90,000 words and 600 places we measured 43.92%, or 44.05% after removing ties with the outer pairs. Related compression work already has this limiting constant [4, 5].")
    y=para(y-6,"A separate construction lets each end take four possible letters. After buying all the middle pairs, we needed 17 more places before buying both ends together beat buying triples. Only 15 were left.")
    y=section(y-10,'What a compiler can do to the puzzle')
    y=para(y,"On the fifteen-word job the best stamps cut running time from 2,379 to 1,971 ticks. Then we let software join neighboring bit operations across the edges of the words. The longer program took 838 ticks on its own, 838 with the greedy choices and 834 with the best ones. Of the 408 ticks we had saved, four remained.")
    end(y,'Read the charging proof, matching examples and lookahead calculation','FOUR.md')


def sources():
    page(16,'Costs, limits and references','What it takes to repeat the work')
    y=section(657,'A bill for the change on page 11')
    y=para(y,"At 25 MHz the chosen pair saves 3,404 cycles per batch of twenty jobs over the old hardware. Each batch saves 136.16 millionths of a second. We measured 5.372 seconds to check the logic, test a deliberate fault, build the circuit description and lay it out once. Add one guest search and the saving pays that bill after 39,457 batches. Charge all three layouts and it takes 87,129. The faster fixed set of three active shifts leaves no saving to repay the cost.")
    y=para(y-6,"This estimate assumes no delay for switching hardware. It omits extraction, transport, board setup and the laptop’s simulation time. A native scan on the laptop took a median 8.07 nanoseconds per call across 21 blocks of 500,000 repetitions. Block averages fell from 16.57 toward 7.22. The guest scan projects to 31.48 microseconds at 25 MHz. Input and output handling differed. No board or energy measurements were made.")
    y=section(y-9,'What we checked')
    y=para(y,"An Apple M4 Pro laptop with 24 GiB and macOS 26.7.4 ran the study. Our 32 KiB PicoRV32 model uses PCPI for new instructions. Each full ECP5 25K design had limits of 2,400 logic cells, 650 flip-flops, 16 memory blocks and no DSPs. We used CABGA381, speed grade 6 and unconstrained pins.")
    y=para(y-6,"A logic solver checked each new unit against the original instructions for all inputs. We also flipped a bit and required a failure. The running model checked operands, results and counters. These tests leave overall processor correctness open. More layouts of a design give no new family of processors.")
    y=para(y-6,"The project owner set the question. An AI assistant wrote the programs, arguments, analysis and prose. A fresh checkout reproduced the work on the same laptop. Independent review and tests on unrelated programs remain open. Earlier work already studies reuse [7] and swaps in coverage problems [8]. We make no claim of priority.")
    y=section(y-8,'Selected sources')
    refs=[
        ('[1] Nemhauser, Wolsey and Fisher (1978). Maximizing submodular set functions.','https://doi.org/10.1007/BF01588971'),
        ('[2] Lim et al. (NeurIPS 2025). A Partition Cover Approach to Tokenization.','https://arxiv.org/abs/2501.06246'),
        ('[3] Arratia, Goldstein and Gordon. Poisson Approximation and the Chen-Stein Method.','https://dornsife.usc.edu/larry-goldstein/wp-content/uploads/sites/221/2023/06/pacs-1.pdf'),
        ('[4] Ion et al. Preprint v1, section 5.3. Exchange bounds for direct tokenisation.','https://arxiv.org/pdf/2611.12348'),
        ('[5] Baliga, Xie and Byju. Preprint v3, Appendix A. Tight greedy BPE bound.','https://arxiv.org/pdf/2611.08671v3'),
        ('[6] RISC-V unprivileged ISA. Zba address generation operations.','https://docs.riscv.org/reference/isa/unpriv/b-st-ext.html'),
        ('[7] Bonzini and Pozzi. Recurrence-aware instruction set selection, section IV.','https://www.inf.usi.ch/faculty/pozzi/papers/tvlsi08.pdf'),
        ('[8] Kerkkamp and Aardal (2016). Swap local search for maximum coverage.', 'https://doi.org/10.1016/j.orl.2016.03.001')]
    for label,url in refs:
        text(51,y,label,9.6,H,BLUE,link=url);y-=15.7

    end(y,'Rebuild with make shared-paper. Find the tools, commands, sources and data here.','reproduction.md')


if __name__=='__main__':
    OUT.parent.mkdir(exist_ok=True,parents=True)
    c=canvas.Canvas(str(OUT),pagesize=(612,792),invariant=True,pageCompression=1)
    c.setTitle('The fourth plan | Can a processor help design its own successor?')
    c.setAuthor('Recursive hardware research project')
    for fn in [first,stop,cat,replacements,square,peak,again,once,methods,solver,clocks,proof,onset,unequal,greedy,sources]:fn()
    c.save()
