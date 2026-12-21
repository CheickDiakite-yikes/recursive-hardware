"""Vector working paper. Run make shared-paper after installing ReportLab."""
import json,math,statistics
from pathlib import Path
from reportlab.lib.colors import HexColor as color
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas
from .weighted import theory

INK='#132D40'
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
M='Courier'
URL='https://github.com/CheickDiakite-yikes/recursive-hardware'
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


def para(y,s,x=51,w=WIDTH,pt=11.7,lead=14.8,font=P,ink=INK):
    for row in simpleSplit(s,font,pt,w):
        text(x,y,row,pt,font,ink)
        y-=lead
    return y


def section(y,title):
    text(51,y,title,13,B,GREEN)
    return y-19


def page(n,topic,title):
    if n>1:c.showPage()
    c.bookmarkPage(str(n));c.addOutlineEntry(title,str(n))
    text(51,751,'RECURSIVE HARDWARE     /     RESEARCH REPORT',8.6,B,GREEN)
    text(561,751,topic.upper(),8.6,B,GREY,'right')
    line(51,741,561,741,INK,1)
    text(51,700,title,26,T)
    line(51,47,561,47)
    text(51,30,'21 DEC 2026    /    WORKING PAPER    /    NOT PEER REVIEWED',8,B,GREY)
    text(510,30,'Code and evidence',8,B,GREEN,'right',ROOT)
    text(561,30,f'{n:02d} / 09',8,B,INK,'right')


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
    return para(y,s,pt=9.2,lead=12.2,font=H,ink=GREY)


def end(y,name,ref):
    if y<61:raise ValueError(('overflow',name,y))
    text(51,58,name,8.6,B,GREEN,link=ROOT+'/'+ref)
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
    page(1,'Abstract','When does a shared instruction pay?')
    y=para(671,"A simulated processor used an instruction its own search program had selected. The next search finished 1,408 cycles earlier. Every candidate score was unchanged, the same successor was already in the initial plan, and its deployment gain fell below the precommitted 1% threshold.",pt=14,lead=17.7)
    y=section(y-11,'A stronger result came from the software control')
    y=para(y,"For independent three-operation blocks we characterize exactly when reuse can beat private fusion at any budget. With equal weights a pair needs a third distinct use. Unequal weights give a local test, a certificate for skipping search, and a prediction for how the entire benefit curve changes with the available slots.")
    y=para(y-6,"Removing pairs with fewer than three uses accelerated exact branch and bound in 77 of 80 fresh simulated workloads. A more elaborate filter usually lost. Allowing the compiler to bind two inputs to the same register recovered hardware use that a literal matcher missed.")
    text(51,455,'FIGURE 1     A shared checkpoint, two executions',9,B,GREEN)
    y0=375
    rect(51,y0,116,55,PALE)
    text(60,y0+34,'One checkpoint',10.5,B)
    text(60,y0+15,'8 types, 3 slots',9,H,GREY)
    for i,(v,name,col) in enumerate(zip(loop['cycles'],['Software','Enabled'],[GREY,GREEN])):
        yy=y0+42-29*i
        line(167,y0+27,189,yy,GREY)
        text(197,yy-3,name,9.4,B,col)
        rect(254,yy-6,190*v/max(loop['cycles']),12,col)
        text(454,yy-3,f'{v:,} cycles',9.4,B,col)
    y=note(354,"Same simulated PicoRV32 core with the extension physically present. Both arms scored 56 portfolios. The activation saved 6.10% of the software search time. The next operation saved 0.614% on deployment.")
    y=section(y-14,'Two endpoints give different hardware rankings')
    y=para(y,"On 20 new problems after a change of search algorithm, the two-operation replacement saved 2.06% of cycles versus software. A larger fixed set saved 2.92%. Under estimated per-design clocks the replacement beat the larger set on ten of twelve additional placements. A fixed implementation of the same two operations tied it throughout.")
    y=section(y-11,'What is established')
    y=para(y,"This is a one-lineage intervention and a separate theoretical study of a restricted compiler model. We have no demonstration of compounding, an autonomous change of algorithm, or a measured silicon speedup. The mathematical arguments are drafts. Reproduction used a fresh checkout on the same machine.")
    end(y,'Study map, protocol commitments and machine-readable claims','README.md')


def criterion():
    page(2,'Model and deterministic results','The third occurrence')
    y=para(673,"A block is a word of three sequential primitive register operations. The dictionary can buy a pair or a whole word at a price of one slot. The same definition can be used at every matching location, and the compiler may reparse freely. We maximize removed instructions. Repeated executions are represented by one positive weight. Equal syntax is the identity rule.")
    y=section(y-9,'The coupon representation')
    y=para(y,"Give word i two coupons of weight w(i). Either pair earns the first. Its full triple earns both. Overlapping pairs cannot be used together, even if the two pairs spell the same thing. The private baseline B(k) buys the k heaviest triples. The gain is OPT(k) minus B(k). This is exact coverage for blocks of length three [1, 2].")
    rect(51,453,510,68,PALE)
    for i,(t,v) in enumerate([('A B C',4),('A B D',3),('A B E',2)]):
        x=66+i*89
        text(x,494,t,15,M)
        line(x,489,x+28,489,GREEN,2)
        text(x,469,f'weight {v}',9,H,GREY)
    text(338,495,'Shared AB earns 9',11,B,GREEN)
    text(338,474,'Best private triple earns 8',10,H)
    y=section(429,'Proposition 1. An exact test for any improvement')
    y=para(y,"For each pair, sort its incident weights from lightest to heaviest. Sharing helps for at least one budget if and only if some weight is strictly smaller than the sum of its predecessors. The test includes equal weights and overlapping supports. With unit weights it reduces to three distinct words.")
    y=para(y-4,"Proof. If the test never fails for a pair, drop it and inspect the first coupons actually lost. The heaviest lost word has weight at least that of all the others combined. Its private triple restores at least the loss for one slot. If nothing was lost the slot can be left free. Repeat. Conversely, at a failing weight x buy every triple heavier than x. One more slot earns at most 2x privately. The offending pair earns more than 2x on the remaining words. This constructs a witness budget.")
    y=section(y-9,'Proposition 2. Simultaneous unit-weight curve')
    y=para(y,"For n words suppose at most three contain each pair, and the X supports of size three are disjoint. Then the exact surplus at every k from zero through n is")
    text(306,y-6,'min( k, X, floor((n - k) / 2) ).',14,T,GREEN,'center')
    y=para(y-27,"After elimination, t pairs gain at most t over the private rate. Only k - t words can earn second coupons, so gain is also at most n - k - t. Choose t equal to the displayed minimum. There are enough untouched words for k - t triples. This attains both constraints.")
    y=note(y-8,"Small exhaustive check. Across 21,108 distinct binary and ternary corpora, the incidence criterion passed 101,836 budget checks. Using the curve beyond its assumptions gave 177 errors. The general weighted test passed all 65,535 nonempty binary corpora with weights 1 through 3 on present words.")
    end(y,'Full argument, support counterexamples and finite probability bounds','ONSET.md')


def onset():
    page(3,'Sparse limit','Predicting the first useful reuse')
    y=para(674,"Draw n distinct words uniformly from q cubed possibilities. All weights are one. When n divided by q to the power 4/3 approaches c, the number of three-word pair collisions approaches a Poisson variable of mean 4c cubed / 3. The probability of a strict gain at some budget therefore approaches the green curve below.")
    text(51,593,'FIGURE 2     Frequency of strict gain at any budget',9,B,GREEN)
    series=[]
    for q,col in [(8,RUST),(512,BLUE)]:
        series.append(([(v['c'],v['observed']['frequency'],*v['observed']['wilson95']) for v in A['scale'] if v['q']==q],col))
    plot(87,398,303,164,1.5,1,[0,.5,.75,1,1.25,1.5],[0,.25,.5,.75,1],lambda x:1-math.exp(-4*x**3/3),series,lambda x:f'{100*x:.0f}%')
    text(244,367,'Workload scale c',9,H,GREY,'center')
    for j,(s,col) in enumerate([('Limit',GREEN),('512 symbols',BLUE),('8 symbols',RUST)]):
        dot(422,548-j*20,3,col);text(433,545-j*20,s,9.5,B,col)
    para(472,"2,000 trials per cell. Whiskers are pointwise 95% Wilson intervals. Five scales and seven alphabets give 70,000 sampled corpora.",416,145,9.3,12,H,GREY)
    y=section(337,'Why a birthday calculation needs a dependence check')
    y=para(y,"Any three distinct rows have eight choices of left or right pair. In independent rows a specified coincidence has probability q to the power -4. Two positions inside a word share one letter. Treating all 2n positions as independent draws would give the right leading mean without a proof of the law.")
    y=para(y-4,"Use a neighborhood of indicators sharing a row [3]. For two distinct events sharing one, two or three rows, the joint probabilities are bounded by q to powers -8, -6 and -5, respectively. At the stated scale their sums vanish. Repeated rows have probability at most n(n-1)/(2q cubed), which also vanishes. Conditioning on no repeats gives the specified sampling rule. With high probability the collision supports are disjoint, so a single draw governs the whole curve on page 2.")
    y=section(y-8,'Finite alphabets matter')
    y=para(y,"At c = 1 the limit is 73.64%. The 512-symbol estimate was 72.4% (1,448 of 2,000), versus 71.75% for independent pair positions. With eight symbols the observed frequency was 53.2%. The limiting law is a poor numerical substitute for this small case. No trials with irregular supports were excluded.")
    end(y,'Proof with explicit error terms and the full sampling grid','ONSET.md')


def unequal():
    page(4,'Variable execution counts','Frequency of a win and size of a win')
    y=para(675,"Give every word an independent uniform weight on (0,1). Let alpha be the fraction of slots per word. For interior fractions at c = 1, the model predicts that strict improvements are most frequent at alpha = 0.2828. The largest expected gain occurs earlier, at 0.1974. Neither number recommends an area budget.")
    text(51,611,'FIGURE 3     Green curves show interior limits. Blue points are fresh simulations.',9,B,GREEN)
    rows=A['weighted']['1000']['cells']
    for j,maximum in [(3,.4),(4,.12)]:
        x=84+254*(j-3)
        text(x,584,'Probability of gain' if j==3 else 'Mean gain in weight units',10,B)
        series=[(v['x'],v['observed'],*v['interval']) if j==3 else
                (v['x'],v['mean'],v['mean']-1.96*v['se'],v['mean']+1.96*v['se']) for v in rows]
        plot(x,443,207,126,1,maximum,[0,.25,.5,.75,1],[0,maximum/2,maximum],
             lambda a:1-math.exp(-4*theory(a,3)/3) if j==3 else 4*theory(a,4)/3,
             [(series,BLUE)],lambda t:f'{t:.0%}' if j==3 else f'{t:.2f}')
        text(x+103,414,'Fraction of slots per word',8.8,H,GREY,'center')
    y=note(395,"4,000 samples of 10,000 words each, 1,000 symbols. Each corpus supplies all eleven budgets. Intervals are pointwise Wilson or 1.96 standard errors. Integer weights were divided by 2 to the power 30. Values at 0 and 1 extend the interior curves. Actual endpoint surplus is zero. The grid cannot resolve the exact maximizers.")
    y=section(y-12,'Why a price can certify the answer')
    y=para(y,"At price p per definition, a private word of weight w contributes max(2w-p,0). If a pair already covers it, the value is w + max(w-p,0). The difference r is min(w, max(p-w,0)). At p equal to twice the k-th largest weight, sum the positive parts of (sum of r on each pair minus p). This upper-bounds the hard-budget surplus. Zero certifies optimality of the private plan. A positive bound can be loose.")
    y=para(y-5,"In the sparse limit, disjoint triples of incident words make the priced gains additive. At an interior slot fraction the private cutoff approaches 2(1-alpha). A bounded number of slot changes can be absorbed by private words arbitrarily near that cutoff. Thus the hard-budget and priced surplus have the same limit.")
    y=section(y-7,'A closed form with a small effect')
    y=para(y,"For i = 1, 2, 3, 4 take max(0, 1 - i x alpha) to power j. Multiply these four terms by 8, -12, 6 and -1 respectively. Divide their sum by j factorial to obtain L(j). With mean collision count lambda, the probability is 1 - exp(-lambda L(3)) and the mean is lambda L(4). At alpha = 0.20 the observed mean was only 0.1022 normalized operations. The relative gain tends to zero.")
    y=note(y-3,"At 1,000 symbols, 48.675% of corpora gained at some budget. The predicted limit is 48.658%. Individual budget gains and the event of a gain anywhere are different quantities. The any-budget event depends on the triangle inequality for three random weights.")
    end(y,'Marked limit, price argument, simplex integral and exact derivative checks','WEIGHTED.md')


def greedy():
    page(5,'Approximation guarantees','Where immediate gain breaks down')
    y=para(674,"Charge one slot per distinct definition. Reparse optimally after each addition. Greedy buys the largest true marginal gain. The score here is the weighted number of removed instructions. A 43% guarantee on savings is not a guarantee on elapsed time.")
    y=table(y-4,['Maximum block length','Guarantee on savings','Sharp limit'],
        [['Two','Exact','100%'],['Three','1 - (1 - 1/k) to power k','63.21%'],
         ['Four, k at least 2','[1 - (1 - 2/k) to power k] / 2','43.23%']],[178,230,102])
    y=section(y-23,'A change at four')
    y=para(y,"Coverage proves the three-operation bound [1]. For four operations let G be the current score and g the largest feasible gain. On any word worth at most two under the optimal plan, twice its current saving suffices unless that saving is zero. In that case the short optimal definitions pay the difference in their individual marginals. A repeated pair counts both disjoint uses.")
    y=para(y-5,"An exact full word earns three, and is unique to that word. Allow it one extra g. A current saving of one leaves at most one unpaid unit, available from a triple. At zero, a direct definition can earn three. In a grammar requiring two or three children, a short optimal child contributes at least one, and a primitive triple supplies the other two. Summing gives OPT at most 2G + kg. Iterating yields the bound above.")
    y=section(y-7,'Tightness and the price of a short horizon')
    y=para(y,"Take weighted blocks A X Y B. Many profitable middle pairs XY each obstruct two outer pairs. Either outer pair alone adds nothing after the middle is installed. Both together add one. A cyclic construction approaches the stated limit even with free re-parsing. It is closely related to prior worst cases for pair compression [4, 5]. In the literal 90,000-block check at 600 slots the ratio was 43.92%, or 44.05% after perturbing away ties with outer pairs.")
    y=para(y-4,"In a separate uniform construction, after all centers are bought the best additional value with b slots is the larger of br and floor(b squared / 4), where r counts choices at either outer position. At r = 4 the first strict advantage of planning the two sides together is at 17 additional slots. The original residual budget was only 15.")
    y=section(y-7,'On a processor the abstraction can disappear')
    y=para(y,"In the 15-word strict example, enumeration of all 2,925 plans gave a unique optimum of 102 removed instructions. Greedy saved 75 with three strict winners. The optimal loop fell from 2,379 to 1,971 cycles. But adjacent XORs combine if unrolling is allowed. Software then used 838 cycles versus 834 for the optimum and 838 for greedy. A larger program bought away nearly all the advantage.")
    end(y,'Complete constructions, charge argument and finite tests','FOUR.md')


def solver():
    page(6,'Controlled algorithm comparison','What survived stronger software?')
    y=para(673,"For each surviving subset of pairs, the best completion chooses the largest residual private gains. A covered word contributes one more coupon, an uncovered one contributes two. That exact solver beat exhaustive lookup on all 80 workloads in the first fresh panel, by 66.51 times at the median. Exhaustive lookup was a weak opponent.")
    y=section(y-10,'A second panel gave both sides early exits')
    y=para(y,"The comparison below uses 80 new 15-word tasks, three slots, four equally represented alphabet sizes, half unit weights and half integer weights. All procedures were checked against unrestricted enumeration. General branch and bound orders singleton values and stops when no remaining combination can improve the incumbent. The support test drops pairs touching fewer than three words.")
    labels=[('01','Support filter','Branch and bound'),('12','Weighted filter','Support filter'),
            ('03','Price test','Branch and bound'),('04','Residual solver','Branch and bound')]
    rows=[]
    for code,cand,reference in labels:
        d=A['prune']['0'][code]
        rows.append([cand,reference,str(d['wins'])+'/80',f"{d['median']:.3f}x",f"{d['min']:.3f}x"])
    y=table(y-6,['Method','Reference','Wins','Median','Worst'],rows,[130,151,66,82,81])
    y=note(y-15,"Ratio is reference cycles divided by method cycles on the same problem. Above one favors the method. The weighted filter and price test include their own overhead. Lower work counts can lose on branches or bookkeeping.")
    y=section(y-10,'The cheap filter transferred best across the panel')
    y=para(y,"Median ratios versus branch and bound were 1.027, 1.309, 1.181 and 1.213 at 3, 5, 8 and 16 symbols. The three losses occurred at three symbols. On the worst case, n3i2, the simpler reference spent 18,887 cycles and the support rule 19,451. Both earned eleven. The portfolio objective admits ties. In the first panel seven of 80 outputs differed while achieving the same value.")
    y=section(y-6,'Why the distinction matters for hardware')
    y=para(y,"The literal address calculation accelerated in the next experiment largely disappears from these faster implementations. On the original strict task the exhaustive guest spent 2,326,932 cycles, lookup 486,385 and an orientation certificate 38,639. Adding the support test to branch and bound reduced the cost to 23,026. These are distinct exact programs with different control flow. Only the paired fork on page 7 isolates hardware activation.")
    y=note(y-5,"All programs use a fixed RV32I target and a zero-extension core for these controls. Simulated guest time excludes host aggregation and independent verification. Absolute numbers depend on this compiler and memory model.")
    y=note(y-3,"Adverse mechanism. On n8i13 both the generic and support-filter methods exited at the disjoint top-three test. The full filter including sorting took 13,603 cycles versus 9,951 for the support rule. The price certificate took 8,906.")
    end(y,'Panel generator, solver controls and all per-task outcomes','PRUNING.md')


def fork():
    page(7,'Intervention','A real fork and a failed gate')
    y=para(673,"The Mac profiles and aggregates legal intervals, emits RTL and runs verification. The simulated guest constructs a dictionary, enumerates portfolios and emits scores. It does not receive the winner. The same compiled selector profiled its own address arithmetic. One definition replaced two static sites. We installed the highest standalone scorer within its best three-type portfolio.")
    rect(51,543,510,56,PALE)
    text(63,578,'FIRST     ((a << 1) & 0xfffffffc) + b',11,M,GREEN)
    text(63,557,'NEXT      b + (a << 3)',11,M,GREEN)
    text(550,578,'2 static sites',9.5,B,INK,'right')
    text(550,557,'5 static sites',9.5,B,INK,'right')
    y=para(522,"Forking from one saved state kept the first unit physically present. Only the chosen instruction path changed. The disabled path retired zero custom instructions. The enabled path retired 172 by the final candidate score and 176 overall. All ordered portfolio scores and proposals matched. The second operation implements familiar shift-add arithmetic [6].")
    y=table(y-5,['Stage','Software','Enabled','Saved cycles'],
      [['First portfolio item emitted','22,485','21,109','1,376'],['Selected successor emitted','22,852','21,452','1,400'],
       ['Selection complete','23,085','21,677','1,408']],[227,93,90,100])
    y=section(y-22,'No qualifying successor in this fork')
    y=para(y,"The child reduced strict-task cycles from 2,179,692 to 2,166,304. The mirror fell from 2,179,761 to 2,166,373. Both reductions are 0.614%, below the 1% gate. Both runs therefore failed to produce a qualifying design. The original portfolio already contained both operations. The recorded times above measure fixed work, without a common discovery deadline.")
    y=section(y-8,'A missed compiler mapping')
    y=para(y,"On eight other problems the literal matcher found no sites in five faster programs. But b + (a << 3) computes nine times a when both inputs read the same register. Matching addition in either order and allowing repeated operands recovered 960 cycles across eight tasks in each of the five. The support-filter program fell from 112,305 to 111,345 cycles. A claim that the old hardware was completely dead would have been false.")
    y=note(y-4,"The all-operand SAT contract covers the unit and combinational interface. The live simulator checks accepted operations, operands, retirement and counters. These checks do not prove unbounded core correctness. The low-bit mutation produced a counterexample replayed in Icarus.")
    end(y,'Fork protocol, causal boundary and the exact frozen gate','LOOP.md')


def timing():
    page(8,'Redesign versus fixed sets','The clock changes the ranking')
    y=para(674,"For the support-filter solver, all six eligible template types were independent pairs. The guest chose shifts 2 and 4 followed by addition. Its inherited acceleration shortened planning from 10,389 to 9,701 cycles. A direct guest scan of the aggregated counts chose the same functions in 787 cycles. The old operations were replaced, keeping the same hardware cap.")
    labels=[('inherited','Inherited pair'),('replacement','Selected shifts 2, 4'),('two_fixed','Fixed shifts 2, 4'),('three','Fixed shifts 1, 2, 3'),('four','Fixed shifts 1 to 4'),('active','Fixed shifts 2 to 4')]
    rows=[]
    for k,label in labels:
        v=design[k]
        rows.append([label,f"{v['cycles']:,}",f"{(1-v['cycles']/v['base']):.2%}",f"{v['logic']:,}",f"{min(v['original']):.2f}"])
    y=table(y-3,['Design','Cycles','Saving','Logic','Min MHz'],rows,[173,92,75,76,94],19)
    y=note(y-14,"20 new tasks. Unmodified support-filter software used 281,236 cycles. Logic counts TRELLIS_COMB on the whole ECP5 25K. Each design used 509 flip-flops, 16 RAMs and zero multipliers. Minimum frequency uses the three initial routes. All fit at 25 MHz. Fixed 2, 4 and 2 to 4 were post hoc controls.")
    text(51,370,'FIGURE 4     Estimated time of four shifts divided by time of two selected shifts',9,B,GREEN)
    ratios=design['four']['ratio']
    base=309
    line(71,base,548,base,GREY)
    for i,v in enumerate(ratios):
        x=86+i*40
        yy=base+235*(v-1)
        col=RUST if v<1 else GREEN
        line(x,base,x,yy,col,1.6)
        dot(x,yy,3.4,col)
        text(x,yy+(7 if v>1 else -13),f'{v:.3f}',7.7,B,col,'center')
        text(x,274,str(101+i),8,H,GREY,'center')
    text(64,306,'1',8,H,GREY,'right')
    y=note(252,"New placement seeds 101 to 112. Ratios over one favor the selected pair. Every ratio uses the same 20 tasks and each configuration's reported achievable clock. The common 25 MHz result still favors the larger fixed set.")
    y=para(y-7,"The median projected time ratio was 1.043. The two-shift solution lost on seeds 103 and 109. Its fixed two-shift counterpart tied it in all twelve placements. All three shifts actually used fit in 2,172 logic cells, fewer than the selected pair's 2,281. Definition count is an unreliable proxy for synthesized area.")
    y=para(y-4,"Replacing inherited hardware saves 3,404 cycles per panel at 25 MHz. Charging one selection and 5.372 seconds of observed implementation work gives 39,457 panels to break even under optimistic assumptions. Against the faster three active shifts at the common clock, extra setup has no finite payback.")
    y=note(y-3,"Adverse placement. At seed 103 the selected pair reached an estimated 78.90 MHz versus 80.23 for the larger set. At 109 the selected pair clocked slightly higher, but the extra cycles outweighed the difference.")
    end(y,'Placement commitment, every seed and schedule assumptions','ROUTES.md')


def references():
    page(9,'Reproducibility','What the measurements leave open')
    y=section(670,'Models and ledgers')
    y=para(y,"This is a single laptop study on an Apple M4 Pro with 24 GiB, macOS 26.7.4. Python, Zig, Verilator, Icarus, Yosys and nextpnr are pinned or versioned in the repository. The 32 KiB PicoRV32 system uses PCPI. ECP5 CABGA381 speed 6, 2,400 logic cells, 650 flip-flops, 16 memory blocks and zero DSPs were the common limits. Pins were unconstrained. Placement repetitions are not independent lineages.")
    y=para(y-6,"The illustrative schedule charges proof, deliberate-fault checking, synthesis, one route and the enabled guest plan. It assumes no reconfiguration delay. Pricing all three initial routes instead requires 87,129 panels. Cost excludes guest simulation on the host, extraction, transport and board setup. No board, energy measurement, or measured bitstream speed is available.")
    native=load('native/cost.json')
    y=para(y-6,f"The native six-item scan took a median {native['kernel']['median']:.2f} ns per repeated hot query on the host. The logged guest scan projects to {native['scan_us']:.2f} microseconds at 25 MHz. Memory and output handling differ. The native median spans 21 blocks of 500,000 calls. Times ranged from 7.22 to 16.57 ns and declined markedly over the run. This is not a stationary per-request latency.")
    y=section(y-8,'Reproduction and limitations')
    y=para(y,"Run make shared-all to audit the archives and make shared-live to build the parent and replay both arms with the fault control. Separate full targets rebuild each study. Scripts, integer seeds, deviations, source licenses, tool hashes, evidence files and an adversarial review are linked below. All work is exploratory. There was no blind confirmation or independent research team.")
    y=para(y-6,"The assistant developed the hypotheses, code, derivations, analysis and writing under the project owner's direction. The owner supplied the scientific objective. Direct proof review and independent execution remain needed. No priority or peer-review claim is made.")
    y=section(y-8,'Sources and closest objections')
    refs=[
        ('[1] Nemhauser, Wolsey and Fisher (1978). Maximizing submodular set functions.','https://doi.org/10.1007/BF01588971'),
        ('[2] Lim et al. (NeurIPS 2025). A Partition Cover Approach to Tokenization.','https://arxiv.org/abs/2501.06246'),
        ('[3] Arratia, Goldstein and Gordon. Poisson Approximation and the Chen-Stein Method.','https://dornsife.usc.edu/larry-goldstein/wp-content/uploads/sites/221/2023/06/pacs-1.pdf'),
        ('[4] Ion et al. Preprint v1, section 5.3. Exchange bounds for direct tokenisation.','https://arxiv.org/pdf/2611.12348'),
        ('[5] Baliga, Xie and Byju. Preprint v3, Appendix A. Tight greedy BPE bound.','https://arxiv.org/pdf/2611.08671v3'),
        ('[6] RISC-V unprivileged ISA. Zba address generation operations.','https://docs.riscv.org/reference/isa/unpriv/b-st-ext.html'),
        ('[7] Bonzini and Pozzi. Recurrence-aware instruction set selection, section IV.','https://www.inf.usi.ch/faculty/pozzi/papers/tvlsi08.pdf')]
    for label,url in refs:
        text(51,y,label,9.3,H,BLUE,link=url);y-=15
    y=note(y-3,"Prior work already treats reuse [7] and the same extremal constant in a different algorithm [5]. The more specific research questions here concern the exact weighted test, the full budget curve and its connection to an executed design program.")
    end(y,'Detailed source and reproducibility ledger','reproduction.md')


if __name__=='__main__':
    OUT.parent.mkdir(exist_ok=True,parents=True)
    c=canvas.Canvas(str(OUT),pagesize=(612,792),invariant=True,pageCompression=1)
    c.setTitle('When does a shared instruction pay?')
    c.setAuthor('Recursive hardware research project')
    for fn in [first,criterion,onset,unequal,greedy,solver,fork,timing,references]:fn()
    c.save()
