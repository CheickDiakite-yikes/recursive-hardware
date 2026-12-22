"""Illustrated research note. Reads the verified archives' derived tables offline."""
import json
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from tools.record import require,sha
from .probes import WORDS,table

root = Path('edgepulse')
def read(key):
    return json.loads((root/(key+'.json')).read_bytes())

base,comp,rep = map(read,('results','comparison','repeat'))
require(all(sha(root/p)==v for p,v in comp['digests'].items()),'rerun the audit')
D,E = base['data'],comp['data']
A,B = 'optical','semeion'
repo = 'https://github.com/CheickDiakite-yikes/recursive-hardware/'
src = repo+'tree/main/edgepulse/'
path = Path('output/pdf/pulse-ii.pdf')
path.parent.mkdir(exist_ok=True,parents=True)
c = Canvas(str(path),pagesize=(612,792),invariant=1,pdfVersion=(1,7))
c.setTitle('The blank page got faster, too | Pulse II')
c.setAuthor('Recursive hardware research project')
ink,muted,sea,rust,cream,light,rule,peach = ('#122f32','#485d5f','#056458','#a43e1d',
                                              '#fbfaf5','#e1efe9','#becdc8','#f7e8dc')
R,I,T,H,F,M = 'Times-Roman','Times-Italic','Times-Bold','Helvetica','Helvetica-Bold','Courier-Bold'

def box(x,y,w,h,color):
    c.setFillColor(HexColor(color))
    c.rect(x,792-y-h,w,h,stroke=0,fill=1)

def text(x,y,s,f=R,z=14,color=ink,right=False):
    s = str(s)
    w = c.stringWidth(s,f,z)
    if right:
        x -= w
    require(38<=x and x+w<=574 and y<775,(n,s,x,w,y))
    c.setFillColor(HexColor(color))
    c.setFont(f,z)
    c.drawString(x,792-y,s)
    return x+w

def para(y,s,limit,x=48,w=516,z=14,f=R,color=ink):
    for line in simpleSplit(s,f,z,w):
        require(y<=limit,(n,y,limit,line))
        text(x,y,line,f,z,color)
        y += z*1.3
    return y

def link(x,y,title,path,size=10):
    x2=text(x,y,title,F,size,sea)
    c.linkURL(path if '://' in path else src+path,(x,788-y,x2,792-y+size),relative=0,thickness=0)
    box(x,y+2,x2-x,.55,sea)
    return x2+20

def page(number,section,title):
    global n
    n=number
    if n>1:
        c.showPage()
    c.bookmarkPage('p'+str(n))
    c.addOutlineEntry(title,'p'+str(n))
    box(0,0,612,792,cream)
    text(48,36,'PULSE   /   II',F,10,sea)
    text(564,36,section.upper(),F,9,sea,True)
    box(48,48,516,1,ink)
    text(48,99,title,R,34)
    box(48,746,516,.6,rule)
    text(48,765,'EXPLORATORY TECHNICAL REPORT     /     22 DEC 2026',F,8.5,muted)
    text(564,765,str(n).zfill(2)+'    /    10',F,9,muted,True)

def grid(y,xs,labels,rows,h=26,hot=None):
    for i,(x,v) in enumerate(zip(xs,labels,strict=True)):
        text(x,y,v,F,9,muted,i>0)
    box(48,y+8,516,.8,ink)
    for j,row in enumerate(rows):
        if j==hot:
            box(48,y+9+h*j,516,h,light)
        for i,(x,v) in enumerate(zip(xs,row,strict=True)):
            text(x,y+h*(j+1),v,F if j==hot or i==0 else H,11,sea if j==hot else ink,i>0)
        box(48,y+8+h*(j+1),516,.45,rule)
    return y+len(rows)*h+8

def sub(y,s):
    text(48,y,s,T,19)

def fmt(x):
    return f'{x:,}'

page(1,'The finding','The blank page got faster, too')
para(136,'On the first page, there were digits written by hand. On the second, we took away the ink, the labels and even the differences between the ten templates the machine kept for comparison.',196,z=16)
para(220,'Each time we added a layer of wires, the next search saved exactly the same amount of work on both pages.',256,z=16)
box(48,278,516,115,ink)
for i,(k,label) in enumerate([(A,'OPTICAL DIGITS'),(B,'SEMEION'),('zero','ALL ZEROS')]):
    x=64+i*170
    text(x,301,label,F,9,'#afd8c8')
    vals=[s['delta'] for s in D[k]['marginals']]
    require(len(set(vals))==1,'equal increments')
    text(x,342,fmt(vals[0]),R,33,'#ffffff')
    text(x,369,'cycles at each of 3 steps',H,10,'#dcf0e8')
para(424,'The savings were real in the simulated processor. Hardwiring one more layer let the program skip a small loop. We could change the size of the saving by rewriting that loop. We could erase its value by giving the fixed processor a better program.',497)
sub(532,'A different machine won the race')
d=E[A]
para(561,f"Across four rounds on Optical Digits, the rebuilt machine took {d['wired_live_s']:.2f} seconds. One programmable design did the same work in {1000*d['serial_live_s']:.2f} milliseconds. Both chose the same four layers. Each model read two more test digits correctly than it had at the start. On the second collection of handwriting, both missed fourteen more.",651)
para(683,'These times combine measured Mac tool runs with simulated cycles priced at 25 MHz after startup. The fixed program came later. We tested no physical board.',721,z=12,f=I,color=muted)
link(48,735,'Try the offline experiment',repo+'raw/refs/heads/main/edgepulse/lab.html')
link(224,735,'Read the protocol','PROTOCOL.md')

page(2,'The experiment','One choice becomes a circuit')
para(132,'A drawing is a square of 64 black or white pixels. The machine compares it with one template for each digit. At first, the digit with the fewest mismatches wins. Now draw a wire between two positions. Charge one extra point if exactly one end is a mismatch.',196)
box(48,212,516,147,light)
for k in range(8):
    x=78+k*60
    for xor,col in [(2,'#80ada0'),(1,rust)]:
        b=78+(k^xor)*60
        c.setLineWidth(1.3 if xor==2 else 2)
        c.setStrokeColor(HexColor(col))
        c.bezier(x,792-250,x,792-277,b,792-285,b,792-312)
    for y in (237,325):
        c.setFillColor(HexColor(ink))
        c.circle(x,792-y,11,fill=1,stroke=0)
        text(x-3,y+4,k,F,10,'#ffffff')
text(65,351,'ONE ROW PAIR     /     first choice in green, second choice in orange',F,9,sea)
para(386,'Each layer adds 32 wires in four groups like this one. In layer k, an upper pixel i pairs with lower pixel i XOR k. For example, layer 1 swaps horizontal neighbors. A single ordinary weighted pixel count cannot express that interaction.',453)
sub(478,'Who chose the wires?')
para(505,'We supplied eight possible layers. A RISC-V program tried each unused one on 128 labeled drawings and kept the layer that made the most correct predictions. Ties went to the lower layer number. The Mac translated that choice into hardware and checked the result. Each round began with 32 separate classification requests.',595)
for j,k in enumerate((A,B,'zero')):
    y=622+28*j
    text(48,y,['Optical Digits','Semeion','Blank control'][j],F,11)
    for i,st in enumerate(D[k]['stages']):
        win=(st['start']^st['after']).bit_length()-1
        text(207+92*i,y,'Layer '+str(win),M,12,sea)
para(705,'Every round used a fresh window. The blank control repeated zeros, so every layer tied. The same search program ran on all three inputs.',735,z=11.8,f=I,color=muted)

page(3,'Attribution','What the new wires saved')
para(133,'We saved the processor just before it chose a path. It could use the new circuit, use the original counting operation, or do the work in software. Each branch gave us the same scores, in the same order, and the same winner.',196)
d=D[A]
text(48,223,'OPTICAL DIGITS    /    SIMULATED SEARCH CYCLES',F,10,sea)
rows=[]
for g in range(4):
    rows.append(['G'+str(g)+' to G'+str(g+1),fmt(d['rebuilt']['software'][g]),fmt(d['fixed']['wired']['search'][g]),
                 fmt(d['marginals'][g-1]['previous']) if g else 'n/a',fmt(d['rebuilt']['search'][g])])
grid(251,[48,225,337,448,560],['Search','Software','Original count','Keep prior','Newest'],rows,29,3)
para(406,'The prior circuit ran separately with the same data and accumulated choices. Compare across a row. Reading down the last column also counts the effect of having one fewer candidate left to test.',469,z=13,f=I,color=muted)
sub(491,'The first clue was the number 60')
para(518,'Each search compares 128 drawings with ten templates. The original loop spent 60 cycles per comparison on a missing layer. That explains all 76,800 cycles. We then let the older processor count two missing layers together. The measured advantage fell to 49,920 cycles at every step, including on the blank page.',595)
para(624,'Only one layer separated adjacent generations. There was no second layer to pack. In each of the three comparisons the older circuit gained 16,417 cycles and the newest lost 10,463. Together these shifts cut the margin by 35 percent.',691)
x=link(48,725,'Original program','guest.c')
x=link(x,725,'Packing challenge','paired.py')
link(x,725,'Saved traces','evidence.zip')

page(4,'Accounting','A bill the savings could not pay')
para(133,'The machine that changed its wiring saved about three milliseconds on each subsequent search. To earn those milliseconds, the Mac had to generate the design, prove it, fit it onto the chip and pack a new configuration file.',193)
text(48,220,'FOUR ROUNDS AFTER STARTUP    /    SECONDS',F,10,sea)
rows=[]
for k,label in ((A,'Optical Digits'),(B,'Semeion')):
    v=E[k]
    rows.append([label,f"{v['wired_target_s']:.4f}",f"{v['pack_only_s']:.3f}",f"{v['wired_live_s']:.2f}",f"{v['serial_live_s']:.5f}"])
grid(248,[48,228,346,451,560],['Input','Rebuilt CPU only','Packing alone','Rebuilt total','Fixed total'],rows,30)
para(345,'Give the rebuilt machine free computation, free proofs and free routing. Even the four file-packing jobs alone took longer than the entire programmed alternative. This conclusion applies to full, serial builds on this host.',410)
sub(446,'The rival got a second chance')
para(473,'In the original test, the fixed processor returned half the answers per call. On Optical, it finished in 179 ms. A new program compared four answers at once. That brought the same processor to 48 ms. We then gave it a second clock tick per read to deliver the whole score. It needed fewer instructions and finished in 44 ms.',554)
para(584,'Counting startup too, the Optical totals were %.2f s rebuilt and %.2f s fixed. The later comparison changes both hardware and software. The result above cannot isolate the effect of that extra clock tick.'%(E[A]['wired_cold_s'],E[A]['serial_cold_s']),655)
para(678,'Each changed processor reloads memory. The fourth receives its image without a fifth search. Physical transfers cost zero in this optimistic model. A faster configuration method or a longer service contract would require a new test.',729,z=12.2,f=I,color=muted)

page(5,'Evaluation','What two more correct answers hide')
para(133,'The score rose from 1,395 to 1,397. Only two drawings changed, you might think. The final Optical model got 44 right that the starting model missed. It also missed 42 that the first model had read correctly.',196)
text(48,222,'CORRECT PREDICTIONS    /    SAME DRAWINGS AT EVERY ROW',F,10,sea)
rows=[]
for i in range(5):
    a,b=[D[k]['quality']['stages'][i] for k in (A,B)]
    rows.append(['G'+str(i),a['validation']['correct'],fmt(a['test']['correct']),fmt(a['test']['fixed_correct']),
                 b['test']['correct'],b['test']['fixed_correct']])
grid(250,[48,191,287,364,472,560],['Step','Validation / 152','Optical / 1,797','Pooled','Semeion / 312','Pooled'],rows,26,4)
para(421,'The pooled rival saw all 512 design examples in advance. At each size it tried every possible set, including all 70 sets of four layers. We chose on design accuracy alone. This is a test of model quality with extra information, separate from the timing race.',494,z=13,f=I,color=muted)
sub(522,'The promise we made before the run')
para(549,'To count as a success, the final model had to beat the original on each evaluation and stay within two percentage points of the pooled choice. It fell short on validation and on Semeion. We kept both losses in the comparison.',619)
para(650,'The two collections had already been used in earlier studies. These are counts on particular drawings. We cannot turn them into a prediction for new writers.',697)
x=link(48,724,'Optical data and license',repo+'tree/main/pulse/data/README.md')
link(x,724,'Semeion data and license',repo+'tree/main/pulse/data/SEMEION.md')

page(6,'A diagnostic','One read, eight switches')
para(132,'Our first safety check asked how many switches were on. Turn the right switch off and the wrong one on, and the answer stays the same. We found a way to make the circuit tell us whether it got every switch right.',198)
sub(225,'When we know what we asked for')
para(252,'Let M be the eight requested bits, r their count and N the installed set. Feed the circuit one low word with M in its first byte and eight ones in its second. Put a one in the first position of the other word. The ordinary count h is r + 9. Each requested layer costs h - 2, because two ones meet. Every other layer costs h.',333)
box(48,353,516,84,light)
text(62,377,'If s requested switches went off and t others came on,',R,15)
text(62,410,'change in score = (t - s) h + 2s',M,15,sea)
para(465,'The change can be zero only if no switch moved. Even twice the number missing is less than h. No answer exceeds 137. Tripling the check lets a majority survive one wrong answer. Installation took 112 cycles with one read and 178 with three.',548)
sub(579,'We can also count exactly how many are wrong')
para(608,'Use only enough extra ones to make h equal nine. Removing a wanted switch now costs minus seven. Adding an unwanted one costs plus nine. The two changes have the same remainder after division by sixteen. Multiply the change by nine and keep its last four bits. That gives the number wrong, from zero to eight.',688)
para(707,'Nine possible distances need at least four bits. All 65,536 requested and installed pairs passed in circuit simulation. This separate test leaves the width of the processor bus unchanged.',733,z=11.5,f=I,color=muted)

page(7,'Recovery and replication','What if the setting is lost?')
para(132,'If the order is lost, how can we tell which switches are on? Send these four inputs. Read the score byte each time. Any two of these questions, answered truthfully, give a different pair of answers for every one of the 256 settings.',195)
grid(219,[48,283,559],['Read','Input in hexadecimal','Eight layer counts'],[
    [str(i+1),f'{w:016x}','  '.join(str(table(w)[1<<j]-w.bit_count()) for j in range(8))]
    for i,w in enumerate(WORDS)],23)
para(348,'With one false reply, the true setting still matches three. Two settings that both matched three would have to agree twice. We tested all 261,120 ways to change one byte. Two bad replies can fool the decoder.',408)
para(436,'Why can three reads fail? Even if exactly four switches are on, there are 70 settings. All layer counts have the same parity, so four sum to one of only 65 even numbers between 0 and 128. Two settings must agree on the first reply. Answer the next question as one setting and the last as the other. Either could be true with one lie, even if the questions depend on earlier replies.',540)
para(574,'This proof assumes a stable setting. The guest checks the requested setting. The Python decoder recovers unknown settings. Neither test protects against a persistently broken circuit.',632,z=13,f=I,color=muted)
box(48,650,516,.7,rule)
text(48,674,'REPRODUCTION    /    SAME MAC, CLEAN DIRECTORIES',F,9,sea)
r=rep['counts']
text(48,697,f"{r['checkpoints']} checkpoints, {r['transcripts']} traces, {r['firmware']} programs and {r['bitstreams']} bitstreams matched byte for byte.",R,13)
x=link(48,727,'Proof and prior art','PROBES.md')
x=link(x,727,'Methods and limitations','README.md')
x=link(x,727,'Internal review','REFEREE.md')
link(x,727,'Replay commands','README.md#reproduction')
page(8,'Evidence and limits','The space for all eight')
para(133,'We gave the machine eight choices. All eight fit into a single programmable design once it was allowed to spend a second clock tick on each read. That fact limits what this experiment can tell us about a more open search.',201)
text(48,223,'ROUTED WHOLE PROCESSOR    /    LOWEST CLOCK ESTIMATE OF THREE PLACEMENTS',F,9.3,sea)
def device(label,records):
    return [label,fmt(records[0]['TRELLIS_COMB']),records[0]['TRELLIS_FF'],
            '%.1f MHz'%min(x['mhz'] for x in records),
            'over' if records[0]['TRELLIS_COMB']>2400 else 'fits']
rows = [device(label,base['boards'][key]['routes']) for label,key in (
        ('Original count','wired-00'),('Optical G4','wired-27'),('Semeion G4','wired-69'),
        ('All at once','parallel-00'),('Two partial answers','split-00'))]
rows.append(device('Two-phase read',comp['serial_board']))
grid(250,[48,312,389,484,560],['Circuit','Logic cells','Registers','Clock','Budget'],rows,24,5)
para(430,'Limits were 2,400 combinational cells, 650 registers, 16 memory blocks and no multipliers. Each core used 16 blocks. All met 25 MHz in the routing model. These are estimates for an ECP5-25F with hypothetical pins.',487,z=12.5,f=I,color=muted)
sub(518,'Two ways we tried to break it')
para(546,'Keep the very first circuit for all four Optical searches. Now there really are pairs to pack. The new firmware saved 151,428 search cycles over four separate runs. That gain includes changes to the loop itself.',613)
para(633,'We also made the guest change a reply after the instruction returned. All 1,536 single-error decisions were correct. With setting 1 requested and 2 installed, the true score was 20. Two false replies of 18 made the checker accept the wrong setting.',702)
x=link(48,727,'Software fault test','fault.py')
x=link(x,727,'Routed processor','serial.py')
link(x,727,'Data and assistance','README.md#scope')

terminal, horizon = read('terminal'), read('horizon')
require(sha(root/'terminal.zip') == terminal['archive']
        and all(sha(root/k) == v for k,v in horizon['inputs'].items()),'follow-up evidence')
page(9,'Follow-up    /    Service','What if the orders keep coming?')
para(135,'Suppose the last design stays in use for years. Can the time it saves on each new drawing repay all the time we spent building it?',195,z=16)
para(206,'We gave both processors the same 128 Optical drawings again, this time with all four layers in place. We tried three ways of keeping track of the winning digit. All gave the same answers. A tiny change in how we wrote down the score switched the winner.',281)
text(48,300,'SIMULATED CYCLES FOR 128 DRAWINGS    /    LOWER IS BETTER',F,9.3,sea)
def terminal_rows(case):
    result=[]
    for key,name in [('pack4','Leave four bits for the digit'), ('pack24','Leave twenty-four bits'),
                     ('direct','Remember the digit separately')]:
        p=horizon['data'][case]['cycles'][key]
        result.append([name,fmt(p['wired']),fmt(p['serial']),
                       'Wired' if p['wired'] < p['serial'] else 'Programmable'])
    return result
grid(326,[48,320,442,561],['How we stored the answer','Wired','Programmable','Winner'],terminal_rows(A),27)
para(448,'The wired processor returns the score at the bottom of a register. The programmable one puts it at the top. Moving a number across the register can cost more than waiting one extra clock tick for the circuit.',517)
sub(550,'A small lead adds up slowly')
v=horizon['data'][A]
para(578,f"Picking the fastest program on each side after testing gives the wired processor a lead of {fmt(v['saving_per_batch_cycles'])} cycles per batch. At 25 MHz it would take {fmt(v['vs_fixed']['repeated']['batches'])} such batches to pay for four rebuilds against staying programmable. Use the second row on both, and the rebuilds never pay.",658)
para(673,'We measured one batch per method. This projection repeats its cost with data in memory and no new work between batches. It tells us nothing about accuracy on new handwriting.',714,z=12,f=I,color=muted)
x=link(48,727,'Service program','service.c')
x=link(x,727,'All three comparisons','horizon.json')
link(x,727,'Cost assumptions','TERMINAL.md')

page(10,'Follow-up    /    When to build','Build only the last one')
para(135,'There is a third way. Let the programmable processor make all four choices. As soon as it knows the last one, give that order to the builder.',195,z=16)
para(211,'We did this from scratch. We checked the two routes to the same machine. Every prediction, every candidate score and every choice along the way agreed. The files that program the final chip were identical, down to the last byte.',282)
text(48,308,'AFTER STARTUP    /    SECONDS TO THE FINAL MEMORY LOAD',F,9.3,sea)
prices=[terminal['data'][key]['schedules'][0] for key in (A,B)]
grid(336,[48,315,441,561],['Input','Build four times','Build once','Time saved'],
     [[label,*[f'{r[k]:.2f}' for k in ['repeated_s','once_s','lead_s']]]
      for label,r in zip(['Optical Digits','Semeion'],prices,strict=True)],30,0)
para(435,'We charged identical jobs the same recorded prices. The one-build route also paid to compile the wired program. Both paid to build and load the last circuit. With startup included, building once still won on both collections.',508,z=13,f=I,color=muted)
box(48,531,516,75,light)
text(64,561,'Now give both machines another million drawings.',T,17,sea)
text(64,585,'The same work costs the same on each. The lead stays where it was.',R,14)
para(624,'The programmable core must fit. Both paths start service on the same fully initialized final machine. We give physical transfers and downtime zero cost. The argument can fail if orders arrive between changes or a future job reuses a circuit only one side kept.',707)
x=link(48,727,'Build and verify','terminal.py')
x=link(x,727,'Every output and price','terminal.json')
link(x,727,'Boundary cases','TERMINAL.md')
c.save()
print(path)
