"""Six choices left. Render with ReportLab after the offline evidence audit."""
import json,lzma
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from tools.record import require
from .study import BASE,read
from .costs import table
from .demo import payload

out=Path('output/pdf/six.pdf')
out.parent.mkdir(exist_ok=True,parents=True)
c=Canvas(str(out),pagesize=(612,792),invariant=1)
c.setTitle('Six choices left | What a processor gained and lost by redesigning its circuits')
c.setAuthor('Recursive hardware research project')
ink='#132F32';green='#116455';rust='#A24128';gray='#425F60'
paper='#FBF9F0';tint='#E2EDE6';line='#BBCAC3'
H='Helvetica';B='Helvetica-Bold';P='Times-Roman';I='Times-Italic';T='Times-Bold'
repo='https://github.com/CheickDiakite-yikes/recursive-hardware/tree/main/rewire'
r=read(BASE/'analysis.json');econ=read(BASE/'costs.json');avg=econ['mean_complete']
s1=read(BASE/'screen.json');s2=read(BASE/'dual.json');s3=read(BASE/'probe.json')
d=payload();w=d['example'];f=d['fork'];hist=table('histories')
tr=table('transitions');twin=read(BASE/'attack.json');native=read(BASE/'native.json')
require((r['images'],len(tr),econ['calls'],econ['tries'])==(57,17,1144,222),'scope')
require([s1['declared'],s2['declared'],s3['rescued'],s3['possible']]==[8,18,33,33],'follow-ups')
require([w['index'],w['choices'],w['bit']]==[7,[[3,96],[96]],3],'counterexample')
require(all(x['residual']=='0' for x in tr),'persistent cost')
require(len(json.loads(lzma.decompress((BASE/'unused.xz').read_bytes())))==9,'one bit')

def tx(x,y,s,size=12,font=H,col=ink,align='left'):
    c.setFillColor(HexColor(col));c.setFont(font,size)
    width=c.stringWidth(s,font,size)
    start=x-{'left':0,'center':.5,'right':1}[align]*width
    require(start>=24 and start+width<=589 and 0<y<784,'overflow '+s)
    c.drawString(start,792-y,s)

def box(x,y,w,h,color):
    c.setFillColor(HexColor(color));c.rect(x,792-y-h,w,h,stroke=0,fill=1)

def para(y,s,sz=15,font=P,col=ink,x=50,width=512,until=738):
    for row in simpleSplit(s,font,sz,width):
        tx(x,y,row,sz,font,col);y+=sz*1.245
    require(y-sz*1.245<until,'flow '+str(y)+' '+s[:40])
    return y

def start(n,tag,title,sz=35):
    box(0,0,612,792,paper);box(50,33,512,2,ink)
    tx(50,54,'RECURSIVE HARDWARE    /    RESEARCH NOTE',9,B,green)
    tx(562,54,tag.upper(),9,B,ink,'right')
    tx(50,109,title,sz,P)
    box(50,744,512,.8,line)
    tx(50,764,'21 DEC 2026     /     EXPLORATORY     /     RTL SIMULATION',8.4,B,gray)
    tx(481,764,'Code and data',9,B,green,'right')
    c.linkURL(repo,(395,20,484,40));tx(562,764,f'{n}   /   10',10,B,ink,'right')

def head(y,s):tx(50,y,s,18,T)
def tag(x,y,s):tx(x,y,s.upper(),9,B,green)
def grid(x,y,graph,step):
    box(x,y,step*32,step*32,'#E3E9E1')
    for i,row in enumerate(graph):
        for j in range(32):
            if row>>j&1:box(x+j*step,y+i*step,step-.2,step-.2,green)

def rows(y,positions,data,dh=26):
    for ri,row in enumerate(data):
        box(50,y+7,512,.5,line)
        for j,(x,s) in enumerate(zip(positions,row)):
            tx(x,y,str(s),10 if not ri else 12,B if not ri else H,green if not ri else ink,'right' if j else 'left')
        y+=dh

def end():c.showPage()

start(1,'The finding','Six choices left',48)
para(147,'The third circuit took eight and a half seconds to build. We checked the wires and asked our program to prepare the next question. There was no next question.',18,I,gray,until=220)
para(245,'We had asked a simulated processor to design the connections it would use to design its successor. Each time it chose a map of roads between 32 places. Every search needed 24 maps different enough to tell apart. On this occasion, even if we tried every legal setting of the switches, the machine could draw only six.',until=333)
for k,g in enumerate(d['graphs']):
    x=50+87*k;grid(x,355,g,2.4)
    tx(x+38,451,str(sum(z.bit_count() for z in g))+' links',10,B,ink,'center')
para(477,'The six maps in the stalled history. A green square marks a trip the new circuit can make in one step. The first map takes you nowhere.',11,H,gray,until=507)
head(538,'It did get faster. Who paid for the time?')
para(566,f"Five of six histories finished all four jobs. In those five, the new circuits saved an average of {avg['guest_saved']/25:.0f} millionths of a second on the processor. Making and loading them left us {avg['penalty_s']:.2f} seconds behind the strongest fixed machine we tried.",until=635)
para(651,'We could explain every cycle saved during the later searches. Each time the machine followed two roads, it waited one cycle less. That small saving repeated. We found no evidence that the savings themselves grew from one generation to the next.',until=730)
end()

start(2,'The test','Twenty-one wrong guesses')
para(143,'In history 2, the processor had twelve clues. Each said where you could get from one starting point in two steps. The unknowns were the switches at the halfway points. The processor tried the settings in order. It stopped testing a guess as soon as one clue disagreed.',until=215)
for n,score in enumerate(d['trial']):
    h=6+4.9*score
    box(50+n*23.45,299-h,19,h,green if score==12 else rust)
tx(50,319,'First guess',10,B,rust);tx(562,319,'Guess 22 passed all twelve clues',10,B,green,'right')
para(344,'Height shows how many clues agreed. Even a guess that missed the first clue has a small mark.',10.8,H,gray,until=366)
head(391,'Start again from the same instant')
para(418,'We saved the processor state before the first guess. We ran the same search three ways from that file. A separate fixed machine could store any map we gave it. It got the same clues, guesses, memory, clock and hardware allowance.',until=491)
rows(501,[50,395,561],[['Path','Starting state','Cycles to emit'],['New wiring, two steps at once','Saved','{:,}'.format(int(f['new']))],
    ['New wiring, one step at a time','Saved',f"{d['single']:,}"],['Lookup in ordinary memory','Saved',f"{int(f['software']):,}"],
    ['Programmable machine','Matched job',f"{int(f['fixed']):,}"]],23)
para(634,f"Every path chose setting {int(f['gate']):,} and wrote the same 32 rows. The new wiring saved {f['calls']} cycles over the programmable machine. A computer outside the simulation turned those rows into the third circuit. This is the circuit whose six possible successors appear on the first page.",until=732)
end()

start(3,'The bill','One cycle at a time')
para(144,'We followed the same six histories down two paths. One kept the programmable circuit. The other built a new circuit after each of the first three answers. The last search never started in history 2. We kept the bill for its third circuit.',until=215)
data=[['Circuit used','Searches','Cycles saved (%)','95% interval','Unexplained']]
for k,stage in r['transitions'].items():
    p,lo,hi=stage['effect']
    data.append([['First','Second','Third'][int(k)-1],stage['n'],f'{100*p:.2f}',f'{100*lo:.2f} to {100*hi:.2f}','0 cycles'])
rows(240,[50,210,336,456,562],data)
para(350,'We measure through the last row written, relative to the fixed machine. Each interval resamples entire available histories. Five or six histories tell us little about the wider world.',11,H,gray,until=400)
para(420,f"The processor tried {econ['tries']} answers across {len(tr)} later searches. It made {econ['calls']:,} two-step calls and saved {econ['calls']:,} cycles. Both machines accepted the same answers. Over all four jobs, most of the savings came from skipping the work of loading tables at startup.",until=501)
head(525,'Average time for a complete history')
for j,(s,k) in enumerate([('Keep the circuit','static_s'),('Rebuild three times','wired_s')]):
    y=549+j*34;tx(50,y+12,s,11,B);box(178,y,285*avg[k]/avg['wired_s'],15,green if j==0 else rust)
    tx(562,y+12,f"{avg[k]:.3f} s",12,B,ink,'right')
para(632,f"Give the redesigned machine a generous head start. Let every job finish instantly. Let loading be free. Even the cheapest first rebuild we measured took {econ['first_route_min_s']:.2f} seconds with one placement. The longest fixed workload took {1000*econ['fixed_max_s']:.2f} milliseconds after the shared build. Speed alone could never close that gap on this schedule.",until=737)
end()

start(4,'The proof','What can never come back?')
para(145,'Imagine two switch settings that let you make exactly the same trips, from every starting point. Today they agree. Tomorrow, after a rebuild, could they disagree?',17,I,gray,until=210)
para(228,'Write A for a map. Write M for a row of switches. Read the letters from left to right. A M A means take one step on A, let the open switches pass the signal, then take another step on A. Suppose the processor chooses setting S. Its next map is B = A S A.',until=306)
box(50,328,512,104,tint)
tag(65,350,'Unfold one trip on the new map')
tx(66,386,'B M B   =   (A S A) M (A S A)   =   (A S)',19,P)
tx(396,386,'(A M A)',19,T,green);tx(478,386,'(S A)',19,P)
tx(66,413,'The middle is the old two-step trip. The two ends stay fixed.',12,H,gray)
para(467,'Now replace M by a setting that gives the same old trip. The middle stays the same. The ends do too. So the whole trip agrees. Repeat the argument after any number of rebuilds. Two settings that have become indistinguishable on every input stay that way.',until=550)
head(570,'Two ways to get this wrong')
para(599,'A later machine can still make a map that an earlier machine could never draw. The limit concerns how many different maps are within reach at one time. It also matters that we checked every starting point. Switches that agree on twelve clues can part ways tomorrow.',until=681)
para(702,'This argument uses the particular rule B = A S A and a fixed family of allowed settings. We checked 33,032 small cases and found counterexamples to both stronger claims.',11,H,gray,until=738)
end()

start(5,'The follow-up','A bad map or a bad question?')
para(144,'We taught the processor a rule for declining a build. It asks how many different maps the next circuit could produce. It can answer before it sees a single clue about the next task.',until=210)
para(227,'For any trip, list the middle points that could make it possible. Take these little lists and combine them, keeping each distinct union once. With enough spare switches, counting those unions gives the number of possible maps. A known symmetry of these tables lets us count with very little memory [1].',until=318)
rows(343,[50,342,457,562],[['Same 252 histories','Dead ends found','False stops','Method'],
    ['Count active points','11','0','Bound'],['Count different sets of trips','13','0','Bound'],
    ['Count unions of little lists','18','0','Exact*']])
para(455,'* The processor counted on 61 graphs with at most nine active points. It stopped counting at 24 maps and declined to judge 191 graphs with more active points. Checking every failure confirmed 18 impossible graphs. The check itself cost 8,634 extra cycles on average across all 252.',11,H,gray,until=514)
head(543,'Some failures belonged to us')
para(573,'Thirteen more searches stalled even though enough different maps existed. We had picked the starting points at random. Many of them told us the same thing. We tried picking the next starting point that separated the most maps still in the running.',until=651)
para(673,'A better question can reveal a difference already there. It cannot put a missing road back on the map.',17,I,green,until=733)
end()

start(6,'Fresh histories','The questions we changed')
para(145,f"We set the rule down before drawing {s3['n']} more histories. Ten stopped before they reached the comparison. We held on to the original 2,000 switch settings for each stalled fourth search. We let the host computer choose different starting points. It still had just twelve clues.",until=224)
x=50
for n,col in [(432,green),(33,'#C49A3C'),(37,rust)]:
    width=512*n/s3['eligible'];box(x,248,width-.8,22,col);x+=width
for j,(n,col,label) in enumerate([(432,green,'had a fourth task from the original clues.'),
        (33,'#906615','gained one after we chose the clues again.'),(37,rust,'still lacked enough choices among the 2,000 draws.')]):
    y=307+32*j
    box(50,y-11,10,10,col);tx(107,y,str(n),14,B,col,'right');tx(121,y,label,15,P)
para(412,f"The host made {s3['after']} tasks instead of {s3['original']}. All {s3['rescued']} recovered tasks passed on the simulated processor. The longest took {s3['max_cycles']:,} cycles out of 400,000. Choosing the new clues cost the host {s3['extra_s']:.3f} seconds in total. The change raised the share of available fourth tasks by {100*s3['gain'][0]:.2f} percentage points. A 95% interval runs from {100*s3['gain'][1]:.2f} to {100*s3['gain'][2]:.2f} points.",until=514)
head(542,'The one case that still had room')
para(570,'Of the 37 remaining failures, 36 could never offer 24 maps. History 241 was different. It had 41 possible maps. Only 19 had turned up in the original draws. No choice of questions could show us a twentieth map in a pile of nineteen.',until=650)
para(672,'We changed the way a benchmark makes questions. None of the recovered tasks counts toward the original comparison of processors. The new tasks had no previous winner to preserve.',12,H,gray,until=736)
end()

q=read(BASE/'retries.json')
start(7,'A challenge to the result','What if we simply asked again?')
para(146,'Our new method got a second chance. The old one got a single try. How much of our success came from choosing the right questions, and how much came from the chance to ask again?',17,I,gray,until=211)
para(235,f"We counted all {q['total']:,} ways to choose twelve starting points for each of the 33 recovered tasks. From those counts we calculated how many tasks we would expect to recover by picking twelve at random again.",until=305)
rows(333,[50,560],[['Extra opportunities on the same draws','Tasks recovered out of 33'],
    ['One random set',f"{q['random_one']:.2f} expected"],['Up to four random sets',f"{q['random_four']:.2f} expected"],
    ['Up to 83 random sets',f"{q['random_83']:.2f} expected"],['Choose points one at a time','33 observed']])
para(471,'Choosing points deliberately took 2,751 scores of candidate sets. The last random policy allows 2,739. A score need not take the same time in both methods. This comparison came after the experiment.',11,H,gray,until=521)
head(556,'A case we could have solved in five')
para(585,'In history 107, five groups of starting points mattered. We had to use at least one point from each group. Nothing else was needed.',until=630)
for k,group in enumerate(q['case107']):
    x=50+104*k;box(x,644,96,28,tint)
    tx(x+48,663,' or '.join(map(str,group)),11,B,green,'center')
para(700,'Our method took seven. Asking again worked. We have little evidence that our particular way of choosing questions earned its keep.',14,I,green,until=738)
end()

start(8,'The other experiment','One bit changes the answer')
para(145,'In an earlier experiment we asked whether a winning program needed an invention from the generation before. We had shown that the total time could be identical with or without that need. An extra timestamp told the two cases apart in all 32 pairs. So we tried again.',until=222)
para(245,'This time we allowed two programs to give the same answer. Program 96 uses the third invention and wins on the first try. Program 3 can do the same job without it. We changed one bit in a table used by program 3 and absent from program 96.',until=320)
rows(350,[50,417,562],[['History 7, scalar program','Original','One bit changed'],
    ['Program chosen','96','96'],['Cycles to write the answer',f"{w['timing']:,}",f"{w['timing']:,}"],
    ['Programs giving the full answer','3 and 96','96'],['Third invention required?','No','Yes']])
para(489,'We were wrong about one thing. We thought the machine would never read the other option. It read every option while getting ready. Across nine pairs and twelve programs, the times and addresses still matched. The values it read gave the change away.',until=572)
para(596,'To know what the winner used, follow the work. To know what the winner needed, look at what else could have done it.',16,I,green,until=640)
box(50,654,512,.6,line)
para(675,'Methods and data   /   Six histories, three placements each. Times combine measured host builds, assumed transfer and simulated execution at 25 MHz. No board was programmed. The linked record gives every trial, failed build check, proof, cost assumption, reference and reproduction command. Prepared with automated research and coding assistance. Pending independent review.',10.3,H,gray,until=737)
end()

start(9,'Appendix A   /   hardware','What we counted')
para(140,'A PicoRV32 program chose a mask from 24 candidates using twelve input-output pairs. It emitted all 32 rows. The host supplied the task, translated the rows into two layers of logic with switches between them, then verified, synthesized, placed and routed the whole processor. The programmable rival used eight writable lookup banks and waited one cycle for the second step. Both started with that rival. The fixed menu included software and single-step paths. We have no proof of a global optimum.',13,until=260)
head(276,'Matched histories at 25 MHz')
data=[['History','Jobs','Fixed cycles','Rebuilt cycles','Extra seconds']]
for h in hist:
    data.append([h['lineage'],h['jobs'],f"{int(h['fixed']):,}",f"{int(h['wired']):,}",f"{float(h['penalty_s']):.3f}"])
rows(306,[50,155,282,417,562],data,20)
p,lo,hi=r['observed_prefix_penalty_s']
para(456,f"All observed jobs count here, including the unused build in history 2. The mean penalty was {p:.2f} seconds (paired 95% interval {lo:.2f} to {hi:.2f}). We resampled histories 10,000 times. The five complete histories in the main text answer a conditional question.",12.5,until=517)
para(536,f"Each side had 400,000 cycles per job and 120 seconds of design tools beyond shared setup. Each job paid for cold memory loading, setup, readback, 128 service calls, search, emission and exit. For the five complete histories the three rebuilds averaged {avg['setup_s']:.3f} seconds for translation, proof, synthesis, routing and packing. Transfer at an assumed 10 MB/s plus 10 ms per restart adds {1000*avg['configuration_s']:.1f} ms. Including external trace validation changes the gap to {avg['with_validation_s']:.3f} seconds.",12.5,until=640)
para(659,'The Mac measured build time. RTL simulation counted processor cycles. Device time is projected. Simulator and benchmark preparation time, labor, electrical power and board behavior fall outside the deployment model. On the same warmed tasks, native C on the M4 Pro took a median 0.56 microseconds per job, excluding external verification and transfer.',11,H,gray,until=738)
end()

start(10,'Appendix B   /   reproducibility','How to check the result')
head(146,'Hardware and failure checks')
para(171,'All 19 designs fit the same ECP5-25F budget of 2,400 logic cells, 650 registers, 16 memory blocks and zero multipliers. Rebuilt designs used 1,688 to 1,790 cells versus 2,227 for the fixed design. Each had three placements. An independent equation checked each new extension on all operands. Deliberate errors produced counterexamples. The fixed controller passed base and induction checks. These proofs cover the extensions. The processor as a whole was tested in simulation.',13,until=285)
head(305,'Separate samples')
para(329,'The original freeze preceded the six histories. Two subsequent sets of 256 histories tested refusal rules. In the first, the simple bound caught 8 of 17 structural failures among 251 eligible cases. The second supplied the 252 cases on page 5. In a third sample of 512, the host computed the histories. The guest ran each recovered task. Recovery among eligible failures was 33 of 33 (95% Wilson interval 89.6% to 100%). A different population may behave differently.',13,until=437)
head(458,'Reproduction and reading')
para(482,'Run make rewire-all to audit archived decisions and counts. Run make rewire-live TAG=fresh for the processor builds with local tools installed. The paper uses the original measured build times. The repository includes the exact commands, source hashes and separate records of the later experiments.',12.5,until=549)
refs=[
('1   Bui-Xuan, Telle and Vatshelle. Boolean-width of graphs. Definition 2 (2011).','https://www-npa.lip6.fr/~buixuan/files/BTV_boolw.pdf#page=5'),
('2   Davidson et al. Dynamic circuit specialization in RTL. Section 3.2.2 (2015).','https://backoffice.biblio.ugent.be/download/5939326/5939648#page=10'),
('3   GraphLily. Graph linear algebra on HBM-equipped FPGAs. Tables II and IV (2021).','https://www.csl.cornell.edu/~zhiruz/pdfs/graphlily-iccad2021.pdf#page=6'),
('4   Agrawal and Horgan. Dynamic Program Slicing. Introduction (1990).','https://www.cs.purdue.edu/homes/xyzhang/spring07/Papers/p246-agrawal.pdf#page=1')]
for k,(title,url) in enumerate(refs):
    y=575+21*k
    tx(50,y,title,10.6,H,green);c.linkURL(url,(50,792-y-3,558,792-y+12))
para(679,'Prior work already motivates charging for specialization [2] and comparing programmable graph engines [3]. Tracking the computations behind one result [4] differs from checking every available way to make it. We claim no priority for those ideas.',11,H,gray,until=737)
end()
c.save()
print(out)
