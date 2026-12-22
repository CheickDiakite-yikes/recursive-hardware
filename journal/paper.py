"""Journal manuscript. Rebuild entirely from the checkout with ReportLab."""
from fractions import Fraction
from statistics import median
from pathlib import Path
import json
import sys

from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas
from edgepulse.press import Press, R, T, I, F, H, M, width
from tools.record import require
from .compare import HERE, NEW, PRICES, OUT, DATA

DEST = Path('output/pdf/when.pdf')
TITLE = 'When is a faster circuit worth the wait?'
INK, MID, BLUE, GREEN, RUST = '#102B3C','#3D5666','#184EA1','#006453','#A03618'
SEA, SKY, SAND, HAIR, WHITE = '#DEF2EB','#E9F1FB','#FDEAE0','#B5C9CF','#FFFFFF'
LEFT,RIGHT,COL,END = 54,318,240,558


def load(p):
    return json.loads(p.read_bytes())


D = load(DATA)
STUDY = load(OUT)['cases']
COLD = [STUDY[k]['scenarios']['cold'] for k in NEW]
CERT = load(HERE/'intervals.json')
COMMON = CERT['common']
GAME = load(HERE/'decision.json')['cases']
PRICE = load(PRICES)
ISSUES = []


class Paper(Press):
    def __init__(self,filename):
        self.c = Canvas(str(filename),pagesize=(612,792),invariant=1,pdfVersion=(1,7))
        self.c.setAuthor('Anonymous')
        self.c.setCreator('ReportLab')
        self.c.setTitle(TITLE)
        self.c.setSubject('Computer architecture and the cost of changing a processor during design')
        self.n = 0

    def start(self,name,section):
        if self.n:
            self.c.showPage()
        self.n+=1
        self.c.bookmarkPage(str(self.n))
        self.c.addOutlineEntry(name,str(self.n))
        if self.n==1:
            self.text(LEFT,82,'SHORT COMMUNICATION     /     COMPUTER ARCHITECTURE',F,9,BLUE)
            self.text(END,82,'Research manuscript',I,10,MID,'right')
            self.rule(LEFT,91,END,91,HAIR)
            self.text(306,122,TITLE,T,min(20.2,503/width(TITLE,T,1)),INK,'center')
        else:
            self.text(LEFT,82,section.upper(),F,9,BLUE)
            self.text(END,82,'When is a faster circuit worth the wait?',I,10,MID,'right')
            self.rule(LEFT,91,END,91,HAIR)
            self.text(LEFT,115,name,T,17,INK,limit=504)
        self.text(306,717,self.n,R,10,MID,'center')

    def column(self,x,y,*items,until=700,w=COL):
        for item in items:
            if isinstance(item,(int,float)):
                y+=item
                continue
            if item.startswith('#'):
                self.text(x,y+2,item[1:],T,12.2,BLUE,limit=w)
                y+=19
                continue
            if item.startswith('='):
                self.text(x+w/2,y+1,item[1:],T,10.4,INK,'center',limit=w)
                y+=18
                continue
            mt = item.startswith('~')
            style = I if mt else R
            lines = simpleSplit(item.lstrip('~'),style,10,w)
            # Avoid a single short word alone at the foot of a paragraph.
            if len(lines)>1 and width(lines[-1],style,10)<42:
                a,b = lines[-2].rsplit(' ',1)
                if width(b+' '+lines[-1],style,10)<w-2:
                    lines[-2],lines[-1] = a,b+' '+lines[-1]
            for line in lines:
                self.text(x,y,line,style,10,MID if mt else INK,limit=w)
                y+=12
            y+=6
        if y-18>until:
            ISSUES.append((self.n,x,round(y-18),until,items[-1][-25:]))
        if '--layout' in sys.argv:
            print('col',self.n,x,'bottom',y-18,'of',until)
        return y

    def fig(self,y,label,msg,until=698):
        self.rule(LEFT,y-12,END,y-12,HAIR)
        self.text(LEFT,y,label,F,9,BLUE)
        self.column(LEFT+62,y,'~'+msg,until=until,w=442)

    def tab(self,x,y,heads,rows,ends,dy=17):
        w = ends[-1]
        self.rule(x,y-13,x+w,y-13,INK,.9)
        for j,row in enumerate([heads]+list(rows)):
            if j==1:
                self.rule(x,y-12,x+w,y-12,HAIR)
            for i,t in enumerate(row):
                face = (F if j==0 else T if i==0 else R)
                z = 9.0 if not j else 10
                available = (ends[i]-(ends[i-1] if i else 0))-5
                self.text(x+(ends[i]-2 if i else 2),y,t,face,z,BLUE if j==0 else INK,
                          'right' if i else 'left',limit=available)
            y+=dy
        self.rule(x,y-dy+5,x+w,y-dy+5,HAIR)
        return y

    def grid(self,x,y,word,scale=6,col=BLUE):
        for k in range(64):
            self.box(x+k%8*scale,y+k//8*scale,scale-0.8,scale-0.8,
                     col if (word>>k)&1 else '#E4EBEF',.55)

    def arrow(self,x,y,u,col=BLUE):
        self.rule(x,y,u,y,col,1.25)
        for d in (-3,3):
            self.rule(u-4,y+d,u,y,col,1.25)

    def finish(self):
        self.c.save()
        if ISSUES:
            print('copy outside assigned region',ISSUES)
            if '--layout' not in sys.argv:
                raise ValueError(ISSUES)


def opening(p):
    p.start(TITLE,'')
    p.column(LEFT,149,
        '#Abstract',
        'A simulated processor chose rules for reading handwriting. Adding each of the first three rules to its circuit saved 66,662 ticks on the next search, about 2.67 milliseconds. Building each circuit took seconds. Recognition missed its target.',
        'We timed 40 builds and priced 34 schedules. With 32 drawings per round, simple wiring won from a cold start. When both were ready, a programmable rival won. Larger jobs expose a cost of building too soon. A useful circuit today can slow the work done while its replacement is built. We give two jobs with identical present and total demand that require opposite decisions now. This holds even at equal build prices. Allowing an extra switch removes the conflict. These are projections with one processor and overlapping work.',
        until=386)
    p.column(RIGHT,149,
        '#1   An upgrade with a short life',
        'Imagine a scanner reading a stack of forms. It pauses from time to time to study examples with the correct digits marked. After each lesson it picks another rule. The scanner can apply the new rule in software today, or wait for a circuit that applies it faster.',
        'There is a reason to wait. The very same rule helps the scanner test its next idea. But the circuit takes time to build, and the next lesson may soon leave it a rule behind. A pile of forms that arrives tomorrow may be too late to repay a change made today.',
        'The QiMeng team showed how to learn processor logic from examples [1]. Our project began by checking one of their output bits. Here we use a different processor to ask when to install a change it helped select. The scanner illustrates the decision. We timed circuit builds on a laptop and simulated the processor.',
        until=386)
    p.text(LEFT,410,'The same extra reading, one decision later',T,13,INK)
    for i in range(3):
        p.text(255+118*i,435,'After choice '+str(i+1),F,9,MID,'center')
    for j,(txt,sub,col,fill) in enumerate([('Build after choice 2','Start with simple wiring',GREEN,SEA),
                                            ('Stay programmable','Start with a flexible circuit',BLUE,SKY)]):
        y=460+j*53
        p.text(LEFT,y,txt,T,10,INK)
        p.text(LEFT,y+14,sub,R,9.5,MID)
        for i in range(3):
            x=255+118*i
            p.box(x-56,y-14,112,36,fill if i==j+1 else '#F2F5F6',3)
            if i==j+1:
                p.text(x,y,'100,000',F,11,col,'center')
                p.text(x,y+13,'extra batches',H,9,col,'center')
            else:
                p.text(x,y+7,'No extra work',H,9,MID,'center')
    p.fig(559,'Figure 1','Projected winners when no circuit is ready and building stops reading. Each batch has 32 drawings. Both jobs include four searches and the usual reading in each round. Section 8 relaxes the stop.',591)
    p.column(LEFT,607,
        'Each row represents 3.2 million extra drawings. A buyer who knows only that total cannot pick the right starting machine for both jobs. The timing of the work changes which circuit can use it.')
    p.column(RIGHT,607,
        'If reading continues through construction, both jobs favor rebuilding. Section 10 asks a harder question. Suppose the same stack is on the desk right now. Can tomorrow’s work change what to build today?')

    p.text(LEFT,694,'Keywords',T,10,BLUE)
    p.text(109,694,'Processor design, reconfiguration, FPGA, scheduling, specialization',R,10,INK)


def task(p):
    p.start('2   How a rule helps choose the next one','Experiment')
    p.column(LEFT,141,
        'Handwriting lets us check speed against something a clock cannot tell us. Each practice drawing has an intended digit. A faster method can still make more mistakes.',
        'We turned each drawing into an eight-by-eight grid of dark and light squares. For each digit, a reference grid shows the squares dark in at least half its fitting examples. For a new drawing the processor counts differences from each of the ten references. The lowest score wins. A tie goes to the smaller digit.',
        'The new rules look at pairs of squares. Suppose one square differs from the reference and its partner agrees. The rule adds one penalty point. If both differ, or both agree, it adds nothing. We offered eight ways to form the pairs. Each rule uses all 64 squares once.',
        until=337)
    p.column(RIGHT,141,
        'In each round the processor first reads 32 drawings without answers. It then tests every unused rule on a separate group of 128 labeled practice drawings. It adds the rule that gets the most right, breaking ties by the lower rule number. The four rounds score 8, 7, 6 and 5 candidates.',
        'For example, on the first Optical practice set, rule 2 got 91 right. Rule 3 got 90. In round two every candidate had to keep rule 2. The circuit for rule 2 could therefore do part of the scoring for all seven candidates. Rule 1 won that round with 89 correct on a different set of drawings.',
        'We built reuse into the task. The processor chose the connections. We supplied the menu and required four choices, even if a new rule hurt accuracy.',
        until=337)
    p.text(LEFT,362,'Each round has two jobs, with different drawings',T,12.5,INK)
    word = int(load(HERE/'inputs/batches.json')['pen_optical']['service'][0][0],16)
    p.grid(LEFT,378,word,7.5)
    p.arrow(124,408,149)
    for idx,(mid,title,line2,line3,col,fill) in enumerate([
            (225,'Read','Score ten possible','digits. Keep one.',BLUE,SKY),
            (439,'Search','Try a new rule alongside','every rule already chosen.',GREEN,SEA)]):
        w = 142 if not idx else 204
        p.box(mid-w/2,378,w,60,fill,4)
        p.text(mid,395,title,T,11,col,'center')
        p.text(mid,411,line2,R,10,INK,'center')
        p.text(mid,424,line3,R,10,INK,'center')
    p.text(316,412,'+',T,16,MID,'center')
    p.fig(462,'Figure 2','The first pen drawing in the timing test appears at left. Only the 32 unmarked drawings go through the reading step. The search uses separate, labeled examples and reuses the same scoring rule.',496)
    p.column(LEFT,518,
        '#The exact calculation',
        'Let a and b hold the top and bottom halves of the mismatch grid. Bit i in a pairs with bit i XOR k in b for rule k, numbered 0 to 7. XOR is one when two bits differ. Each selected rule adds the count of unequal pairs to the original number of mismatches. All scores fit in one byte, since 64 + 4 × 32 = 192.',
        'We used two existing sets of reference pictures and practice data [2, 3]. The four choices were 2, 1, 0, 5 on Optical and 0, 3, 5, 6 on Semeion. All schedules had to produce the same answers, scores and choices within each history.')
    p.column(RIGHT,518,
        '#Did accuracy improve?',
        'In the earlier accuracy test the Optical reader went from 1,395 to 1,397 correct out of 1,797. It lost one correct answer on a separate validation set, from 128 to 127 of 152. The Semeion reader fell from 230 to 216 of 312.',
        'We had required a gain over the original reader on every set and a result within two percentage points of a selector given all four practice sets together. The loss on two sets already fails that test. We keep the choices fixed here to study the cost of making them. A faster way to reach them cannot change that verdict.')

def protocol(p):
    p.start('3   The machines and the bill','Methods')
    p.column(LEFT,141,
        '#One program, two kinds of processor',
        'Both use a PicoRV32 processor with a port for custom instructions. The simple version counts differences. A new wired version also scores the rules selected so far. Software supplies any rule chosen since the last build. A programmable version, P, can apply any four or fewer rules by changing a setting. Each read waits one extra tick. Two calls return the current score and eight layer counts, four at a time. Software scores the additions.',
        'One 10,541-byte RV32I program served both ports. In nine earlier batches, keeping the digit separate favored wired. Packing the score in the top byte favored P, which returns it there. Of three layouts tested on both we fixed the fastest per port, separate for wired and packed for P. Both use ten comparisons per drawing.',
        'We require the target processor to do the work. A host computer builds and checks its choices. Running the job on the host is outside this comparison. We simulated whole processors with Verilator. No physical board ran.',
        '#The same job on every path',
        'We start with simple wiring or P. After each of the first three choices we can keep the machine, switch to P, or build the circuit for all rules chosen so far. We keep the same processor running across rounds unless it changes. A return to P reuses its file. Only the chosen rule set carries across a switch.',
        'Under these rules there are 34 schedules. Write one symbol per round. A number gives the count of rules already in the wiring. In 0022 the machine builds after the second choice and keeps that circuit. In PP2P it returns to P for the last round. The search still applies all prior rules, even on 0000.',
        '#How much work we timed',
        'We ran every continuous segment needed by these schedules, plus individual rounds with older wiring. For each history, 26 segments ran with one, two and three copies of the resident batch in each gap. Round one always read one batch. We assembled the bills from these launches. Each segment ends with the last choice, any required setting checks and program exit.')
    p.column(RIGHT,141,
        '#What enters a price',
        'The machine is built from scratch in our main comparison. One charge compiles the shared program. For each distinct circuit we time generation, proof, a faulty version, traffic tests, synthesis, placement, routing and packing. We transfer a file on every installation at an assumed 10 million bytes per second. A separate interface loads 32 KiB in 8,193 simulated ticks on each launch.',
        'The job runs in sequence on one device. We divide simulated ticks by 25 million per second. This counts setup, software for missing rules, rejections, prediction stores, stalls and three readbacks per new setting on P. We never add time spent running the simulator to the cost of using the chip.',
        'We stop after all four choices. If a customer also requires the final circuit, all plans pay for the same file, transfer and memory load. We add the earlier measured final build once. Any later work on that identical machine cancels in a comparison.',
        '#How variable is a build?',
        'An Apple M4 Pro with 24 GiB ran five shuffled blocks. Each block prepared eight circuits, one at a time, with layout seed 7. Every file matched its archived counterpart byte for byte. We use the eight prices from the same block together. The five timings show variation on one computer. Other activity, cache state and temperature were uncontrolled.',
        'All designs targeted the same ECP5-25K, package CABGA381, speed grade 6. We required the router to report at least 25 MHz, at most 2,400 combinational cells, 650 registers, 16 memory blocks and no dedicated arithmetic blocks. The limits apply to one processor at a time.',
        '#What remains outside the bill',
        'Resident drawings need no input transfer. We omit power and labor. Ignoring queue and reset delays can favor switching. Stopping all reading during construction penalizes it. Sections 8–10 relax that restriction. A board test would be needed to establish actual elapsed time.')


def measured(p):
    p.start('4   A faster search still lost the short job','Results    /    Measured work and projected time')
    p.column(LEFT,141,
        '#The time saved on one search',
        'We compared a machine with every chosen rule wired in to one missing just the newest rule. Both saw the same examples and tested every remaining candidate in order. We timed from the last reading marker to the next choice, after preparing the rule lists. The missing rule cost 66,662 ticks at each of the three steps, about 2.67 milliseconds at 25 MHz.',
        'The saving also appeared on blank drawings with every label set to zero. Every rule then scored perfectly. The processor skipped work even when it had no useful distinction to learn.',
        until=301)
    p.column(RIGHT,141,
        '#The time spent on the whole job',
        'The programmable circuit can score several additions together. On the Optical history, it took 1,099,651 ticks for the full job. Rebuilding at every opportunity took 4,239,642 guest ticks before we charged for the builds. The quicker way to test one rule had lost to the machine that could test several at once.',
        'The first build changes that comparison again. Starting with no machine, preparing the simple circuit cost a median 5.54 seconds. Preparing P cost 12.73 seconds. We had given the extra circuitry too little work to earn the difference.',
        until=301)
    p.text(LEFT,324,'Where the time went on the Optical job',T,12.4,INK)
    rows = COLD[0]
    data = [('Simple throughout','0000'),('Programmable','PPPP'),('Build after two','0022'),('Build each time','0123')]
    for v in range(0,51,10):
        x=166+v*6.3
        p.rule(x,352,x,440,HAIR,.45)
        p.text(x,346,v,H,9,MID,'center')
    p.text(END,346,'seconds',H,9,MID,'right')
    for i,(name,k) in enumerate(data):
        y=365+22*i
        prices = [b['costs'][k]['total_s'] for b in rows]
        a,b,c = min(prices),median(prices),max(prices)
        col = GREEN if not i else BLUE
        p.text(LEFT,y,name,T,10,INK)
        p.box(166,y-7,b*6.3,8,SEA if not i else SKY)
        p.rule(166+6.3*a,y-3,166+6.3*c,y-3,col,1.2)
        for x in (a,c):
            p.rule(166+x*6.3,y-6,166+x*6.3,y,col,1.1)
        p.dot(166+6.3*b,y-3,3,col)
        p.text(END,y,f'{b:.2f}',T,10.5,col,'right')
    p.fig(462,'Figure 3','Dots mark median projected times from a cold start. Whiskers span the five observed blocks of build prices. The job reads 128 drawings and tests 26 candidates in four rounds.',496)
    p.column(LEFT,516,'#A check that gives rebuilding every break',
        'Set all guest work, firmware and file transfers to zero for any plan that builds early. Even its circuit builds alone cost at least 5.94 seconds more than leaving the simple machine in place with its entire bill. This holds in all ten comparisons. A faster search alone cannot close that gap.',
        'When both starting machines were ready, P won instead. On Optical it needed 44.0 milliseconds of guest time against 187.5 for simple wiring. Each still pays the same 393 milliseconds for a fresh compile. That common charge has no effect on the winner.')
    p.column(RIGHT,516,'#What if we need the finished circuit?',
        'On Semeion the median cold totals were 6.13 seconds for simple wiring, 13.18 for P and 50.85 for rebuilding after every choice. The cheapest early build changed from the second choice to the first across price blocks. It never won the short job.',
        'Requiring the same final wired machine adds 50.73 seconds on Optical or 10.22 on Semeion to every path. If a customer only wants the decisions, we can leave this step out altogether. We compare both ways because the two customers are buying different things.')


def arrivals(p):
    p.start('5   Why the arrival time matters','Results    /    Work between choices')
    p.column(LEFT,141,
        '#What an extra batch costs',
        'Reading one more batch of 32 drawings is a different job from choosing another rule. We measured its cost by adding a second batch, then a third. Both increments matched in every segment. They include the loop overhead of 11 ticks on a current or programmable circuit and 25 with missing rules.',
        'Each batch must be read before the next lesson, using the rules chosen so far. In gap two the two-rule circuit beats P. In gap three it must compute the third rule in software. That extra work erases its lead.',
        until=291)
    p.text(RIGHT,143,'Table 1.  Extra ticks per Optical batch',T,11,INK)
    c = D['cases']['pen_optical']['slopes']
    rows = []
    for txt,h in [('Simple',0),('Two rules',2),('Current',None),('Programmable','P')]:
        def t(g):
            if h==2 and g<2:
                return '—'
            k = f's-{g}-1' if h=='P' else f'w-{g}-{h or 0 if h is not None else g}-1'
            return f'{c[k]:,}'
        rows.append([txt,*(t(g) for g in range(1,4))])
    p.tab(RIGHT,171,['Wiring','Gap 1','Gap 2','Gap 3'],rows,[86,137,189,240])
    p.column(RIGHT,261,'~Gap 2 is the work between choices two and three. The two-rule circuit is unavailable before choice two. “Current” means replacing the circuit after each choice.',until=300)
    p.text(LEFT,323,'A change that pays in one gap can lose in the next',T,12.4,INK)
    p.text(END,323,'Optical   /   First price block   /   Projected seconds',I,9.5,MID,'right')
    b = COLD[0][0]['costs']
    lines = []
    for g in (1,2):
        def amt(k):
            return b[k]['total_s']+b[k]['extra_us'][g]*.1
        k = '0022' if g==1 else '0003'
        lines.append(['After choice '+str(g+1),f'{amt("0022"):.2f}',f'{amt("PPPP"):.2f}',f'{amt("0003"):.2f}',
                      'Build after two' if g==1 else 'Stay programmable'])
    p.tab(LEFT,350,['100,000 extra batches','Build after two','Stay on P','Build after three','Best of 34'],lines,[114,207,272,369,504],18)
    p.fig(412,'Table 2','For the first row, plan 0022 starts at 15.85 seconds. Add 100,000 batches at 17,358 ticks each, divided by 25 million ticks per second. The extra 69.43 seconds bring the total to 85.28.',446)
    p.column(LEFT,467,
        '#How we priced a longer job',
        'Call the short-job cost of plan p its starting bill A. Let q₁, q₂ and q₃ count extra batches in the three gaps. Write b₁, b₂ and b₃ for the measured extra seconds per batch on that plan. Our model is',
        '=T = A + b₁q₁ + b₂q₂ + b₃q₃.',
        'We assume constant time per extra resident batch. A plan wins if its T is smallest among all 34. We compare the same volume on every plan, with no charge for predicting it.',
        'Spreading demand evenly gives yet another answer. On Optical, the first early build became competitive at 182,644 to 208,024 extra batches per gap across the five price blocks. On Semeion it took 136,557 to 175,826 per gap. These are amounts of extra work, never observations of customer demand.')
    p.column(RIGHT,467,
        '#Can the program run that job?',
        'The first program allowed at most three batches per gap. We changed it to accept a count for each round. After checking four plans, we ran every segment on both histories. Two longer jobs added 103, 59 and 17 batches or 13, 47 and 101 across the three gaps.',
        'All 34 plans matched the predicted increments from the new base. The base moved by −3,415 to +220 ticks. Substituting these measured prices moves both endpoints in Section 6 up by three batches, to 84,835 and 603,747. The original table remains our primary calculation.',
        'We never ran 100,000 extra batches. Such a job would also invite caching repeated answers. The model requires the processor to score every request again. The next pages ask what can be proved if that cost model holds.')

def proof(p):
    p.start('6   How far can the same amount of work mislead us?', 'Analysis    /    Exact bounds under the model')
    p.column(LEFT,141,
        '#Whether to build early',
        'Can the same total N of extra batches favor building early under one split among gaps and waiting under another? Both splits must work for both readers in all five price blocks. An early build installs any of the first three choices. Waiting allows a switch from simple wiring to P. Some early plans also start on P, so this differs from choosing a starting machine.',
        'In the serial model the answer is yes precisely for the integers from 84,832 through 603,744. We found this range after inspecting the data.',
        until=308)
    p.column(RIGHT,141,
        '#Why fewer batches cannot suffice',
        'For each early plan, subtract the starting bill of a waiting rival. Divide any positive difference by the largest saving per batch against that rival in any gap. Round up. Even with perfect timing, the plan needs at least that many batches to catch up.',
        'Take the largest such bound over the five waiting rivals, then the smallest over the 29 early plans. Optical price block five alone requires 84,832. At that count, putting everything in gap two makes 0022 cheapest in all ten comparisons. Its gap-two rate is minimal, so it stays ahead as that count rises.',
        until=308)
    p.text(LEFT,334,'Two ways to spend any total in the interval',T,12.4,INK)
    lo,hi = COMMON['first'],COMMON['last']
    def x(n):
        return 172+(n-lo)*380/(hi-lo)
    p.text(LEFT,359,'Build after two',T,10,GREEN)
    p.text(LEFT,390,'Stay on P',T,10,BLUE)
    p.box(x(lo),347,380,15,SEA,2)
    p.text(362,358,'All extra batches in gap 2',F,9,GREEN,'center')
    p.box(172,378,380,15,SKY,2)
    last=lo
    for stop,tag in [(100000,'3'),(236556,'Gap 1'),(385175,'Gap 2'),(hi,'Gap 3')]:
        p.rule(x(last),378,x(last),393,BLUE)
        if tag=='3':
            p.text(151,390,'Gap 3',H,9,BLUE,'right')
            p.arrow(154,386,178,BLUE)
        else:
            p.text((x(last)+x(stop))/2,389,tag,F,9,BLUE,'center')
        last=stop
    for t in (lo,236556,385175,hi):
        p.text(x(t),409,f'{t:,}',R,9.6,MID,'right' if t==hi else 'center')
    p.fig(434,'Figure 4','Start the lower strip with 84,832 extras in gap 3. Add each new batch to the gap marked on the strip, keeping earlier batches in place. The first short segment ends at 100,000.',462)
    p.column(LEFT,487,
        '#How to check every integer',
        'Follow the lower strip through these five allocations in order. Each triple lists extras in gaps 1, 2 and 3.',
        '=(0, 0, 84,832)   →   (0, 0, 100,000)',
        '=(136,556, 0, 100,000)',
        '=(136,556, 148,619, 100,000)',
        '=(136,556, 148,619, 318,569)',
        'At each point P beats all 33 rivals throughout all ten price comparisons. Between two consecutive points only one count changes. Each rival costs more than P at both ends. Its extra cost varies linearly between them and stays positive. Each step adds one batch, skipping no total.')
    p.column(RIGHT,487,
        '#Why a larger common example fails',
        'Above 9,584 batches the same rate bound eliminates every waiting plan except P. P must match P1PP in Semeion block five and PP2P in block four. Thus q₁ ≤ 136,556 and q₂ ≤ 148,619. Comparing P to 0123 in Optical block four gives, in nanoseconds,',
        '=47,120q₁ + 47,240q₂ + 48,040q₃',
        '=≤ 28,759,335,506.',
        'Table 1 gives the first coefficient. Each tick costs 40 ns, so (18,547 − 17,369) × 40 = 47,120. Set q₃ = N − q₁ − q₂ and use both caps. Rounding down gives N ≤ 603,744. The last win is just 466 ns. Only the arithmetic is that precise.')


def policy(p):
    p.start('7   The cost of choosing before the work arrives','Implications    /    Decisions under uncertainty')
    p.column(LEFT,141,
        '#What the processor knows',
        'Give a designer every price, all future rules and the total of 100,000 extra batches. It must choose a starting machine. Then reveal which gap gets the work and let it pick the cheapest continuation.',
        'If the extra work comes in gap two, starting with P costs an extra x seconds. If it comes in gap three, starting simple costs an extra y. These are differences between the best schedules for each starting machine. They allow the designer to change machines later.',
        until=289)
    p.column(RIGHT,141,
        '#Even a private coin toss has a price',
        'Choose simple wiring with probability r. For arrivals fixed independently of the toss, the two expected penalties are (1 − r)x and ry. The smallest possible worst penalty occurs where they meet, at r = x/(x + y). It equals xy/(x + y).',
        'For Optical block five, x is 0.717 seconds and y is 5.593 seconds. Even the best mixture loses about 0.635 seconds in expectation for the less favorable arrival time. This is a two-job calculation. It requires no assumption about which job is more common.',
        until=289)
    p.text(LEFT,316,'The same drawings put the result to a harder test',T,12.2,INK)
    div = load(HERE/'diverse/results.json')['cases']
    for j,k in enumerate(NEW):
        x=LEFT+j*264
        p.text(x,338,['Optical reader','Semeion reader'][j],T,10.4,BLUE)
        for i in (1,2,3):
            y=340+i*20
            p.text(x,y,'Gap '+str(i),R,10,INK)
            vs = [v['P_minus_W'] for v in div[k][str(i)]['batches']]
            p.rule(x+42,y-3,x+164,y-3,HAIR)
            for m in sorted(set(vs)):
                for dy in range(vs.count(m)):
                    p.dot(x+42+(m-1160)*1.52,y-3-4*dy,2,GREEN)
            p.text(x+236,y,f'{min(vs):,}–{max(vs):,}',T,10,INK,'right')
    p.fig(425,'Figure 5','Each dot is the number of ticks saved by a fully current circuit over P for one extra batch. Each line runs from 1,160 to 1,240 ticks. The printed numbers give the observed range.',457)
    p.column(LEFT,481,
        '#Hold the handwriting fixed too',
        'The first comparison reused each gap’s own drawings. That left a possible explanation. Perhaps the second set happened to suit one reader. We collected 12 more batches. We timed each batch at each stage and on every available circuit, including older wiring.',
        'We then priced the same batch as the extra work in either gap. Across both histories, all five price blocks and all 12 batches, 0022 won in gap two and P won in gap three. Their smallest leads were 0.645 and 4.328 seconds. These 120 comparisons share the same two searches and the same five price blocks.',
        'Changing the gap also changes the rules in use. The predictions need only agree across plans within a job. We make no claim that the two jobs produce identical labels.')
    p.column(RIGHT,481,
        '#Where the reversal disappears',
        'We repeated the price calculation assuming the chosen starting circuit was already installed. P won both jobs. It also won both when the other starting file was available in storage. A claim about when to build needs to say what is already on the shelf.',
        'With the original batches and cold starts, the reversal survived separate checks. We changed file transfer to 1 or 100 MB/s or made it instantaneous. We included host orchestration around the timed tools. We also tried each circuit’s estimated clock for three layouts, keeping file sizes and build prices fixed.',
        'Software can also change the answer. In Optical block five, saving P 180 ticks per extra gap-two batch would give it the win. Saving 179 would leave the winner unchanged. This sensitivity holds the other prices fixed.')


def starting(p):
    p.start('8   Which machine should we start with?', 'Analysis    /    Two different decisions')
    p.column(LEFT,141,
        '#A different answer at 5,000 batches',
        'A company buying its first machine faces a different decision from one considering an upgrade. At 5,000 extra batches, putting all the extra work in gap one favors simple wiring throughout. Moving it to gap three favors P throughout. Neither plan builds early.',
        'In fact, two allocations can force opposite starts across all ten price tables precisely for totals from 4,273 through 5,612 and every total from 84,832 onward. The second range has no upper end under the linear model.',
        'The supplement proves both ranges. For the second, put all extra work in gap two to force 0022. Move just 10,000 batches from there to gap three and every winner starts on P. The fraction moved can grow arbitrarily small.',
        until=346)
    p.text(LEFT,365,'Table 3.  Time to build each circuit',T,11,INK)
    stats = load(HERE/'mechanism.json')['builds']
    keys = [('Simple','wired-00'),('P','serial'), ('Optical 1','wired-04'), ('Optical 2','wired-06'),
            ('Optical 3','wired-07'), ('Semeion 1','wired-01'), ('Semeion 2','wired-09'), ('Semeion 3','wired-29')]
    rows = [[name, *(f'{stats[k][field]:.2f}' for field in ('low','median','high'))] for name,k in keys]
    p.tab(LEFT,393,['Circuit','Low','Median','High'],rows,[80,128,190,240])
    p.column(LEFT,555,
        '~Seconds on one Mac, five builds per circuit, layout seed 7. A number gives the count of rules wired in.',
        '#Why the third circuit costs more',
        'Most of the jump came from synthesis, where software turns a design into logic. From circuit 2 to 3 its median rose from 4.73 to 12.53 seconds on Optical and from 3.72 to 23.62 on Semeion. Earlier layouts with seeds 7, 19 and 41 also put the second build below 10 seconds and the third above 15.5. Those layouts shared synthesis work.')
    p.column(RIGHT,141,
        '#What drives the reversal?',
        'We set every plan’s original guest time to zero, including the searches. We kept build costs, file transfers, firmware and extra reading. Both winners in Figure 1 survived in all ten tables. Their narrowest leads were 0.848 and 4.325 seconds respectively. The reading rates and the price of a circuit suffice to produce the reversal.',
        'Prices matter. Across individual pairs of reader and price block, the earliest possible win for any early build ranges from 5,336 to 84,832 extras. The last possible win for waiting ranges from 606,143 to 873,189. These ranges show how much the thresholds move even on one host.',
        '#If the old machine keeps working',
        'In our primary experiment the machine stops while the next file is built. We challenged that assumption. Suppose the host starts building as a burst of N batches arrives. The old processor reads m of them with all the latest rules, supplying missing rules in software. The new processor takes the rest.',
        'Let B be the file build time and u and v the batch times before and after the switch. Replace the serial charge B + Nv by the least value of',
        '=max(B, mu) + (N − m)v.',
        'Try zero, N and the integers on either side of B/u within the range. The cost is linear between those points. Transfer and loading still interrupt service. We assume no extra coordination cost, no work on future files and no overlap with search.',
        'Now a 100,000-batch burst in gap three favors PPP3 in all ten tables. In Optical block one P handles 26,445 batches while the file is built. The projected total falls to 85.53 seconds, beating P alone by 3.49 seconds. For a gap-two burst, 0022 wins nine times and PP2P once.',
        'The starting ranges require a serial schedule. We have no board measurements of concurrent work.')


def ready(p):
    p.start('9   What survives when both machines are ready?', 'Result    /    Reading during construction')
    p.column(LEFT,141,
        '#A moving threshold',
        'Suppose both starting circuits are free. The old machine can keep reading during some fraction a of a build. At zero it must stop. At one it can work the entire time. Can moving the same stack of drawings still change whether to upgrade?',
        'Yes, in this model. For each a, take any whole number of extra batches in the range below. Put them all in gap two and every winning plan builds circuit 2. Put them all in gap three and staying on P wins. The wrong decision costs over 30 milliseconds.',
        until=299)
    p.column(RIGHT,141,
        '#What has to hold',
        'We use microseconds. Let P take 740 to 850 per batch. Older wiring takes at least as long. Current wiring saves 46 to 50. Each batch can differ. All measured gap-two and gap-three rates fit these bounds, even adding up to 100 for moving a batch equally on both machines.',
        'Circuit 3 is current in gap three. Its higher price drives this result. Both programs meet the price bounds below. We allow one change per gap. We assume free pauses between batches. Neither program implements such a controller. Transfers still stop reading.',
        until=299)
    p.text(LEFT,313,'How much extra work makes the timing decisive?',T,12.4,INK)
    p.text(LEFT,335,'Fraction of build open to reading',F,9,MID)
    p.text(END-4,335,'Extra batches in the comparison',F,9,MID,'right')
    for row,(key,low,high) in enumerate([('None',230000,300000),('Half',123250,158750),('All',16500,17500)]):
        y=354+21*row
        p.text(LEFT,y,key,T,10,BLUE)
        for i in range(2):
            p.box(106+57*i,y-8,54,9,GREEN if i<row else '#E1E9ED',1)
        p.text(END-4,y,f'{low:,}   to   {high:,}',T,10.5,INK,'right')
    p.fig(424,'Figure 6','For N extra batches the lower end is 230,000 − 213,500a. The upper end is 300,000 − 282,500a. Green shows time available to read during construction. Other totals can also work.',459)
    p.column(LEFT,481,
        '#Why building wins in gap two',
        'On the base job P beats every rival by over 30,000 microseconds. A plan that skips the current circuit has no new build in this gap to hide. It cannot gain on P. It suffices to beat P with one upgrade.',
        'Take PP2P. Building costs B ≤ 10 million. Its other costs above P are at most 80,000. Let P read until it covers aB, finishing the last batch. That uses at most aB/740 + 1 batches. Each remaining batch saves at least 46. So the lead over P is at least',
        '=46(N − aB/740 − 1) − (1 − a)B − 80,000.',
        'Use the largest B and smallest N in the range. The bound is linear in a. At zero it exceeds 499,000 and at one it exceeds 57,000. That proves the claim between them too.')
    p.column(RIGHT,481,
        '#Why waiting wins in gap three',
        'Every plan installing circuit 3 costs at least its build B more than P on the base job. B is at least 15.5 million. Reading m batches during the switch can recover at most the smaller of aB and 850m. The rest can save at most 50(N − m).',
        'This upper bound on savings peaks at m = aB/850, even allowing fractions. Subtract it from B. The lead for P is at least',
        '=(1 − a)B − 50(N − aB/850).',
        'Use the smallest B and largest N. At zero we get 500,000. At one we get over 36,000. Again the bound varies linearly. Different degrees of overlap can require different workloads.')


def foresight(p):
    p.start('10   Can tomorrow’s work change today’s choice?', 'Counterexample    /    What the designer knows')
    p.column(LEFT,141,
        '#The same queue today',
        'Start on P. The processor has chosen its first rule. It has 50,000 extra batches to read now and another 100,000 promised later. It knows the whole price list. It can keep reading through a build. Should it build circuit 1 now?',
        'The answer depends on when the next stack arrives. We used the original Pen batches and rates. We checked all 13 plans that start on P. The same winners hold across all 34 plans if both starting files are ready.',
        until=288)
    p.column(RIGHT,141,
        '#Why an upgrade can get in the way',
        'A circuit can be quick today and slow tomorrow. After the next decision, circuit 1 has to apply a missing rule in software. P can use the new rule immediately. If another build starts then, P can finish more of the waiting work during construction.',
        'If that stack comes a round later, there is time to use circuit 1 today and switch back to P before the next busy period. This is why the two jobs call for different action now.',
        until=288)
    p.text(LEFT,309,'The cheapest schedule changes before the two jobs diverge',T,12.4,INK)
    for j,label in enumerate(['Job','Gap 1   /   Now','Gap 2','Gap 3','Best plan']):
        p.text([LEFT,187,300,415,550][j],331,label,F,9,MID,['left','center','center','center','right'][j])
    for row,(job,action,plan) in enumerate([('Earlier','Keep P','PP2P'),('Later','Build 1','P1P3')]):
        y=352+42*row
        p.text(LEFT,y+6,job,T,10,INK)
        for i,(mid,txt) in enumerate(zip([187,300,415],['50,000', '0' if row else '100,000', '100,000' if row else '0'])):
            col,fill=(GREEN,SEA) if plan[i+1]!='P' else (BLUE,SKY)
            p.box(mid-53,y-11,106,36,fill,2)
            p.text(mid,y+2,txt,T,10,INK,'center')
            verb=action if i==0 else ('Use P' if plan[i+1]=='P' else 'Build '+str(i+1))
            p.text(mid,y+16,verb,F,9,col,'center')
        p.text(550,y+8,plan,T,11,INK,'right')
    p.fig(446,'Figure 7','Numbers count extra batches. Keep P if the next stack arrives in gap two. Replace P now if it arrives in gap three. Both jobs still need one basic batch and a search per round.',477)
    p.column(LEFT,502,
        '#What a wrong decision costs',
        'Allow the best continuation after either first decision. Building now costs at least 1.68 extra seconds in the earlier job. Waiting now costs at least 1.19 extra seconds in the later one. These are the smallest penalties in ten comparisons, rounded down.',
        'Let each build take any time from 5 to 32 seconds, even the same time for all three. Assume 99.5% to 100% overlap. For both programs the penalties still exceed 0.50 and 0.10 seconds. In each busy gap the best fractional split costs Nv + B(1 − av/u). Rounding up or down adds at most v(1 − v/u) if we take the better split. Add that allowance for each busy build on the winning path. The resulting bound is linear in each price and a separately. We checked every corner.')
    p.column(RIGHT,502,
        '#How to make the conflict disappear',
        'With no reading during construction, P wins both jobs. With full overlap, allow an extra switch. A wired machine may reload P just for the build. We charge its transfer and 8,193 loading ticks and assume no other startup cost. The best plans now build circuit 1 in both jobs.',
        'One switch per gap is our rule. It is worth pricing a second switch before investing in a forecast.',
        '#A different reason in Section 9',
        'At 17,000 extras with full overlap, give circuits 2 and 3 the lower build price. Both jobs in Section 9 favor upgrades. At the higher price both stay on P. The example in Figure 7 survives equal prices.')


def deadline(p):
    p.start('11   Can a shortcut change the next choice?', 'Diagnostic    /    A shared starting state')
    p.column(LEFT,141,
        'A shortcut changed which rule led a search at a deadline. P had already finished by then. Here we time a search on an installed machine, excluding the cost of building it.',
        'We ran a separate version of the second search. It tried all seven remaining rules in numerical order, finishing all 128 examples for one rule before trying the next. After each complete trial it recorded the best rule so far. We kept the lower number on ties.',
        'We saved the processor state before the program read its mode. From that same state one run used the circuit for the first rule. The other computed that rule in software, using the older bit counter.',
        until=318)
    p.column(RIGHT,141,
        'Both paths made two custom calls per comparison. The software path prepared reusable terms for the inherited rule, then counted its mismatches together with those for the candidate. Both paid for loading, starting up and preparing data. We checked the complete score sequence, instruction operands and duplicate runs.',
        'We read each uninterrupted trace at every integer deadline through the last completed score. Until a candidate finishes, that run offers no rule. The example at 300,000 ticks was selected after examining the traces. The bars below show the full interval in which both runs had an answer and the answers differed on Optical.',
        until=318)
    p.text(LEFT,339,'Which rule was ahead when the clock stopped?',T,12.3,INK)
    def x(t):
        return 177+t/400000*375
    for t in range(0,400001,100000):
        p.rule(x(t),365,x(t),431,HAIR,.45)
        p.text(x(t),358,f'{t:,}',H,9,MID,'center' if t<400000 else 'right')
    for i,(title,t1,t2) in enumerate([('Use the circuit',146865,289124),('Compute the rule',187710,359921)]):
        y=372+32*i
        p.text(LEFT,y+14,title,T,10,INK)
        for a,b,tag,col,fill in [(0,t1,'No score yet',MID,'#EFF3F4'),(t1,t2,'Rule 0',BLUE,SKY),
                                 (t2,400000,'Rule 1',GREEN,SEA)]:
            p.box(x(a),y,x(b)-x(a)-.5,21,fill)
            p.text((x(a)+x(b))/2,y+14,tag,F,9,col,'center')
    p.rule(x(300000),364,x(300000),431,RUST,1.3)
    p.fig(454,'Figure 8','At 300,000 simulated ticks on Optical, the circuit gives rule 1 with 89 correct. Software gives rule 0 with 87. P’s grouped search finished by 286,470. These times exclude construction.',488)
    p.column(LEFT,509,
        '#All disagreements with two answers',
        'On Optical, deadlines from 289,124 through 359,920 ticks gave the two different choices shown above. On Semeion the circuit gave rule 2 against rule 1 from 293,008 through 360,043, then rule 3 against rule 2 from 438,280 through 535,267. On empty grids every rule tied. There were no disagreements once both had a score.',
        'Only the circuit had an answer for 40,845 ticks on Optical and 37,084 on each other test. The reverse never occurred. Both paths agreed at the end. We did not test each provisional choice on new handwriting.')
    p.column(RIGHT,509,
        '#A faster way to compare the rules',
        'The original program on P scored a group of candidates at once. In a separate single-round launch it had already emitted the final choice by 286,470 ticks on Optical and 290,114 on Semeion, even with the usual 32 drawings to read first.',
        'Those times precede the first disagreements. The circuit mattered when we held the search strategy fixed. A different strategy on P removed the need to settle for a partial result at those deadlines. These observations supply no evidence of a gain after rebuilding, or of gains growing across generations.')


def evidence(p):
    p.start('12   What another lab can check','Evidence    /    Reproduction and scope')
    p.column(LEFT,141,
        '#The data behind the drawings',
        'We used the UCI Optical, Semeion and Pen Digits collections [2–4], under CC BY 4.0. We marked an Optical square at a value of eight or more. For Semeion we marked each two-by-two block with two or more dark squares. We fitted the references using 3,000 Optical examples and 640 distinct Semeion grids.',
        'We kept the earlier four practice sets per reader. Both readers received the same new service requests from the Pen Digits test file. We discarded the labels, scaled the eight pen positions to a grid, rounded half ties upward and joined consecutive points. A line may bridge a pen lift. These inputs test timing alone.',
        'We excluded exact matches to 7,006 previous grids, including the references and the empty grid. We took the first 128 distinct eligible grids in file order, then the next 384 for the additional test. Near duplicates and overlap between writers remain possible.',
        '#What we fixed before the new timing',
        'We recorded the workload rule, methods, competitors and cost assumptions locally before the integrated runs. We already knew the earlier histories, quality results and isolated reading times. The mixed arrivals, overlap, bounds, later batches, longer program and coin toss are exploratory follow-ups.',
        'For the main test we used the two new service runs, the two earlier ones and a blank control. Each ran 26 segments at three repetition counts, giving 390 launches. The additional drawings required 288 more. The changed program used 64 launches, then 260 covering all plans. Each launch included a duplicate restore. These runs reuse two handwriting searches.',
        '#What was verified',
        'We checked the full order of predictions, candidate scores and choices against an independent scoring routine. A trace check also compares instruction addresses, operands, results and waits. We altered a setting, timing records, predictions and other fields. All 14 deliberate faults in the main replay were detected.')
    p.column(RIGHT,141,
        '#Hardware checks',
        'We used Zig to compile the guest and Verilator to simulate it. Yosys and nextpnr [5] synthesized and routed the processors. We checked the wired logic for all operands. For P we checked a single state transition, assuming the request remains stable through its wait when composing a read. These checks leave the complete processor and physical interface outside the proof.',
        'The additional checks of older wiring found an exact offset. One missing rule added 23,423 ticks per batch in 87 comparisons. Two added 35,775 in 58, and three added 51,039 in 29. This regularity concerns these binaries and traces.',
        '#What the supplement reproduces',
        'The supplement includes all 340 primary bills and rates. Reader A is Optical and B is Semeion. Unpack the files and run the following with Python 3.10 or later, without a network connection.',
        '=python3 -B check.py',
        'Each tick at the common clock costs 40 nanoseconds. A byte transferred at the main rate costs 100 nanoseconds. We round a host file price to the nearest nanosecond once and use integers for the primary inequalities. A second implementation rebuilt all 340 bills and checked the 40 one-dimensional cost curves.',
        'The supplement checks arithmetic on saved inputs. The project archive holds the raw traces, code and build receipts. New builds will give different prices.',
        '#Why the scope is narrow',
        'Every rule fits on P. A larger menu could make that impossible. Our fixed work also prevents earlier choices from changing which designs the processor has time to explore. We have no evidence of an accumulating advantage over the best general processor or of improved recognition.',
        'Each addition would have to earn a fresh gain on useful designs after its full cost. A single deadline comparison cannot establish compounding.')


REFS = [
    ('S. Cheng et al. Automated CPU design by learning from input-output examples. IJCAI, 2024, pp. 3843–3853.','10.24963/ijcai.2024/425'),
    ('E. Alpaydin and C. Kaynak. Optical Recognition of Handwritten Digits. UCI, 1998.','10.24432/C50P49'),
    ('Tactile Srl. Semeion Handwritten Digit. UCI, 1998.','10.24432/C5SC8V'),
    ('E. Alpaydin and F. Alimoglu. Pen-Based Recognition of Handwritten Digits. UCI, 1996.','10.24432/C5MG6K'),
    ('D. Shah et al. Yosys+nextpnr. An open source framework from Verilog to bitstream for commercial FPGAs. FCCM, 2019.','10.1109/FCCM.2019.00010'),
    ('R. Lysecky and F. Vahid. A study of the speedups and competitiveness of FPGA soft processor cores using dynamic hardware/software partitioning. DATE, 2005.','10.1109/DATE.2005.38'),
    ('Z. Vašíček and L. Sekanina. Hardware accelerators for Cartesian genetic programming. EuroGP, 2008.','10.1007/978-3-540-78671-9_20'),
    ('H. P. Huynh and T. Mitra. Runtime reconfiguration of custom instructions for real-time embedded systems. DATE, 2009.','10.1109/DATE.2009.5090906'),
    ('J. E. Sim, W.-F. Wong and J. Teich. Optimal placement-aware trace-based scheduling of hardware reconfigurations for FPGA accelerators. FCCM, 2009.','10.1109/FCCM.2009.49'),
    ('T. Davidson et al. Identification of dynamic circuit specialization opportunities in RTL code. ACM TRETS 8(1), 2015.','10.1145/2629640'),
    ('D. Wilson and G. Stitt. Seiba. An FPGA overlay-based approach to rapid application development. ReConFig, 2019.','10.1109/ReConFig48160.2019.8994693'),
    ('G. Valente et al. Leveraging traffic injection and quality-of-service to control the reconfiguration delay. Journal of Systems Architecture 168, 2025.','10.1016/j.sysarc.2025.103570'),
    ('A. Borodin, N. Linial and M. E. Saks. An optimal on-line algorithm for metrical task system. JACM 39(4), 1992.','10.1145/146585.146588')
]


def discussion(p):
    p.start('13   What the next experiment has to explain','Discussion    /    Prior work and conclusion')
    p.column(LEFT,141,
        '#The strongest objection',
        'Warp processing moves work into circuits [6]. Genetic engines speed program search [7]. Our circuit scores drawings and helps select its replacement.',
        'Huynh and Mitra studied custom instructions under deadlines [8]. Sim et al. scheduled reconfiguration on known traces [9]. Other work studies specialization [10, 11], contention [12] and online switching costs [13].',
        'Our contribution is a measured scheduling case. A fixed set of choices lets us distinguish the cost of an expensive build from the cost of using the old circuit during it.',until=327)
    p.column(RIGHT,141,
        '#The open problem',
        'What if a faster search changes which circuits the processor can find? A schedule chosen with the whole sequence in view may be impossible to follow. Its first choice may leave too little time to discover a circuit it needs later.',
        'Ask what the designer knew at each choice, what it delivered before the next change and which new circuits it could now reach. Compare with the best machine at hand.',
        '#Automated assistance',
        'Codex designed and ran tests, analyzed results, drew figures and drafted the text. Gemini critiqued the work. No human reader study was conducted.',until=327)
    address = 'https://github.com/CheickDiakite-yikes/recursive-hardware/tree/8f33a2f46d69a493a8feb2481026dbb764124295/journal'
    p.text(END,348,'Study code, data and verification scripts',F,9,BLUE,'right')
    p.c.linkURL(address,(382,441,558,454),relative=0,thickness=0)
    y = 371
    p.text(LEFT,348,'References',T,12.2,BLUE)
    p.rule(LEFT,355,END,355,HAIR)
    for j,(cite,doi) in enumerate(REFS,1):
        if j==8:
            require(y-16<698,('reference boundary',y-16))
            y=371
        x = (LEFT if j<=7 else RIGHT)+21
        p.text(x-21,y,f'[{j}]',T,9.5,MID)
        for line in simpleSplit(cite,R,10,218):
            p.text(x,y,line,R,10,INK)
            y+=12
        url = 'https://doi.org/'+doi
        u = p.text(x,y,url,R,min(10,218/width(url,R,1)),BLUE,limit=219)
        p.c.linkURL(url,(x,792-y-2,u,792-y+9),relative=0,thickness=0)
        y+=15
    if y-16>700:
        ISSUES.append(('references',y-17))


def build(path):
    p = Paper(path)
    for fn in (opening,task,protocol,measured,arrivals,proof,policy,starting,ready,foresight,deadline,evidence,discussion):
        fn(p)
    p.finish()


if __name__=='__main__':
    build(DEST)
