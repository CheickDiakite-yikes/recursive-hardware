"""Rebuild a compact, vector research note from independently checked measurements."""
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from .audit import audit

INK='#142B3D'
TEAL='#006959'
BLUE='#214F8C'
RED='#AC3B1D'
GRAY='#516373'
ICE='#E9EFF4'
MINT='#DEF1EA'
ROOT='https://github.com/CheickDiakite-yikes/recursive-hardware/tree/main/frontier'
B='Helvetica-Bold'
H='Helvetica'
R='Times-Roman'


def label(x,y,s,size=10,face=H,color=INK,right=False):
    c.setFont(face,size)
    c.setFillColor(HexColor(color))
    (c.drawRightString if right else c.drawString)(x,792-y,s)


def box(x,y,w,h,color):
    c.setFillColor(HexColor(color))
    c.rect(x,792-y-h,w,h,stroke=0,fill=1)


def link(x,y,title,url):
    label(x,y,title,9,B,TEAL)
    c.linkURL(url,(x,789-y,x+c.stringWidth(title,B,9),802-y),relative=0)


def page(n,title,line1,line2):
    if n>1:
        c.showPage()
    label(48,42,'BOUNDED HARDWARE SEARCH     /     '+title,9,B,TEAL)
    label(564,42,'WORKING PAPER     /     21 DEC 2026',9,B,GRAY,True)
    box(48,53,516,1,TEAL)
    label(48,88,line1,25,B)
    label(48,117,line2,25,B)
    box(48,744,516,1,INK)
    link(48,763,'Open the code, evidence and review',ROOT)
    label(564,763,'EXPLORATORY     /     %02d     OF     05'%n,9,B,GRAY,True)


def paragraph(y,s,end,x=48,width=516,size=12):
    for line in simpleSplit(s,R,size,width):
        label(x,y,line,size,R)
        y+=size*1.23
    assert y<=end, (s[:40],y,end)


def sub(y,s):
    label(48,y,s,14,B,TEAL)


def table(y,heads,rows,coords):
    for i,(x,s) in enumerate(zip(coords,heads)):
        label(x,y,s,9,B,TEAL,i>0)
    for j,row in enumerate(rows):
        yy=y+23*(j+1)
        if not j%2:
            box(48,yy-15,516,21,ICE)
        for i,(x,v) in enumerate(zip(coords,row)):
            s=f'{v:,}' if type(v)==int else v
            label(x,yy,s,10.5,B if i==0 else H,INK,i>0)


def generate(d):
    hw=d['hardware']
    a,b=hw['costs']
    rows=hw['rows']
    page(1,'RESULT','When can a processor plan','its own upgrades in advance?')
    paragraph(153,'A simulated RISC-V processor used its first new instruction to search for a fourth that incorporated it. Software on the original processor chose the same final rewrites in one planning pass. The intermediate circuits made each later search faster, yet staging the search cost more overall.',231,size=13)
    sub(247,'Guest cycles through the fourth choice')
    for j,(title,k) in enumerate([('Staged, disabled','inactive'),('Staged, enabled','staged'),('Static planner','static')]):
        yy=268+32*j
        label(48,yy+12,title,10,B)
        box(164,yy,307*b[k]/b['inactive'],15,[GRAY,BLUE,TEAL][j])
        label(564,yy+12,f'{b[k]:,}',11,B,INK,True)
    label(48,371,'All bars start at zero and include one profiling pass. Builds are charged separately.',9,H,GRAY)
    sub(404,'The narrower mathematical result')
    paragraph(429,'Suppose each rewrite combines two or three consecutive instructions at one site. A chain has one destination register. After the first word, each word reads its predecessor. A combined operation has at most two external register inputs. Fix execution frequencies. Under these rules, a greedy selector that breaks ties by earliest address maximizes removed dynamic instructions at every action budget.',518)
    paragraph(532,'An arbitrary tie rule still achieves at least three quarters of the optimum. A six-instruction example attains the bound exactly. Pages 2 and 3 give the argument. The rules intentionally exclude reuse at multiple sites for one charge, changing profiles and physical timing constraints.',603)
    box(48,620,516,92,MINT)
    label(62,643,'How much does early installation contribute?',12,B,TEAL)
    paragraph(664,f"Activation saved {b['inactive']-b['staged']:,} cycles over the identical staged process. Joint planning saved {b['staged']-b['static']:,} cycles over the accelerated process. Both final designs executed the fixed workload in {rows[4]['fixed']:,} cycles. The fourth step was added after a host forecast and is exploratory.",718,62,486,11.5)

    page(2,'ARGUMENT  1','The earliest tied move','is optimal at every budget')
    sub(153,'The grammar')
    paragraph(176,'Split at control boundaries, barriers, destination changes and breaks in data dependence. Each chain writes D and has one visit count f. Its head reads up to two external registers. Each later word reads D plus at most one other register, its label. With no other register the label is blank. Ignore immediates and the zero register. A legal block reads at most two external registers in total.',256)
    paragraph(265,'Folding a pair or triple costs one action and removes one or two dynamic words per visit. Keep its syntactic inputs, even when algebra could cancel one. A block reads its first input set union the later labels. Substitution of each register definition preserves that union. Every prefix of a legal block is legal. A suffix can fail this test when the original head did not read D.',342)
    sub(358,'Two quantities determine the answer')
    paragraph(381,'Final words partition the original chain into legal blocks. A block of length L needs at least ceil((L - 1)/2) actions. Folding from the left in triples followed by an optional pair attains this bound. For a partition let R count all removed words and T sum floor((L - 1)/2) over blocks. T bounds the number of triple moves for this partition.',455)
    sub(471,'Exchange the first legal triple into any partition')
    paragraph(494,'Let s start the earliest legal triple. Blocks starting before s have length at most two. If a pair straddles the left boundary, s must be blank. Otherwise the next label is blank or the same as at s, so this pair could extend to an earlier triple. Move s into the following block. A leading blank preserves its legality. The pair becomes a singleton. Neither R nor T falls.',570)
    paragraph(582,'A block now starts at s. If it is short, put the triple into a block of its own, shortening or swallowing the following blocks. Any remaining suffix begins after the head. The number of blocks cannot rise. At most one following block can lose a positive contribution to T, and it loses at most one. The new triple contributes one.',656)
    paragraph(671,'Contract the aligned triple. R drops by two and T by one. Expansion reverses this change for any residual partition. Induction leaves only pairs, where earliest-edge matching on a path is optimal. Thus the greedy construction maximizes both R and T simultaneously.',734)
    page(3,'ARGUMENT  2','A sharp guarantee when','ties are resolved arbitrarily')
    paragraph(151,'Write R and T for the maxima on one chain. The earliest rule makes T triple moves, then pairs. With k actions its gain divided by f is min(2k, k + T, R), an upper bound on every plan. No triple can appear after switching to pairs, since expansion would reveal a longer legal block and hence a legal triple prefix.',224)
    sub(236,'Why a greedy choice can cost at most a quarter')
    paragraph(259,'First, every complete sequence removes R words. Take the longest legal head prefix. In the remainder ignore blanks and count runs of identical labels. One block for the head plus one per run is minimal. A shorter head leaves every run present. A legal contraction either extends the head or combines blanks and a single label. It preserves this minimum, including when it contains the first forbidden label.',344)
    paragraph(353,'Second, an arbitrary triple reduces the remaining maximum T by at most two. Take a partition maximizing T. If the triple lies within a block, contraction costs only one unit. If it crosses blocks, trim the left and right blocks by at most two words each, losing at most one unit apiece. A swallowed middle singleton contributes zero. The exposed right suffix is legal because it begins after the head.',437)
    paragraph(447,'Consequently an arbitrary greedy run takes t at least T/2 triples. Its gain is min(2k, k + t, R) in units of f. For k at most T, k + t is at least 1.5k. For larger k it is at least three quarters of k + T. The caps preserve the ratio. Across chains, merge the nonincreasing lists of gains. This dominates giving those lists the same budgets the optimum assigned.',531)
    sub(551,'The six-word equality case')
    for j,(title,groups,col) in enumerate([('Earliest',[(0,3),(3,6)],TEAL),('Middle first',[(0,4),(4,5),(5,6)],RED)]):
        y=568+42*j
        label(48,y+15,title,10,B)
        for start,end in groups:
            box(151+start*50,y,50*(end-start)-3,23,col)
        for i,name in enumerate(['D','D','D + A','D','D + B','D']):
            label(161+i*50,y+15,name,9,B,'#FFFFFF')
        label(564,y+15,['4 removed','3 removed'][j],10,B,col,True)
    paragraph(664,f"Colored groups show final blocks. Each word reads and writes D. Taking words 2 through 4 first leaves no triple. In a {257}-iteration loop, the two policies removed {d['first']['saved']:,} and {d['center']['saved']:,} instructions. Their savings ratio is exactly 3/4. The time ratio also depends on loop overhead.",730)
    page(4,'MEASUREMENT','The fourth instruction','contains the first')
    paragraph(151,'A PicoRV32 guest scans a copy of its own compiled selector. The Mac reorders commuting integer operations with twelve adjacent swaps, counts retired PCs, relocates branches, emits RTL and runs the tools. The original and rescheduled selectors agree when given the same target. The target changed, so we measured its profile afresh and kept those weights fixed.',228)
    sub(243,'Cycles until the next decision on each current target')
    table(266,['Installed','Proposals','Disabled','Prior only','Enabled','Fixed task','Cells'],
          [[r['g'],r['choices'],r['disabled'],r['previous'],r['enabled'],r['fixed'],r['cells']] for r in rows],
          [50,188,267,344,414,498,561])
    label(48,403,'Compare within rows. Fixed task uses the original rescheduled image and uniform input weights.',9,H,GRAY)
    paragraph(433,'The first instruction returns zero for opcode 19 and an all-ones mask otherwise. Next come register extraction and a variable shift. The fourth gates a second operand with the first mask. During the search that chose it, the three inherited operations each retired 104 times. After installation the first opcode was no longer needed on its own.',508)
    sub(523,'Time to reach an equal-score solution')
    table(546,['Actions','Score','Disabled','Enabled','Static DP'],[[t[k] for k in ('k','score','inactive','staged','static')] for t in (a,b)],[50,187,315,431,561])
    paragraph(626,f"The static dynamic program considers original intervals of length up to 2k + 1 and charges their minimum action counts. It picked the same original spans at both horizons. Removing the unused decoder took the final design from {rows[4]['cells']:,} to {hw['flat_cells']:,} cells. Both cleared 25 MHz at three placements. With identical fixed-work cycles at that clock there is no saving per use to repay any extra staging cost.",726)
    page(5,'LIMITS AND REPRODUCTION','What could overturn','the result?')
    sub(151,'Look for a counterexample, then count the search space')
    paragraph(174,'Represent each new non-destination register by order of appearance, keeping the two distinct head operands ordered. The next position can be blank, repeat a label or introduce the next unused name. This gives an independent count of pattern representatives.',242)
    cs=d['census']
    table(258,['Length','Patterns','Pattern / budget','Possible tie losses'],[
        [tag]+[cs[key][k] for k in ('states','positive_budgets','losses')]
        for tag,key in [('1 to 10','dual'),('11 to 12','stress')]], [50,234,396,561])
    paragraph(331,'Python explored all contractions with memoization and checked an interval optimizer. C++ independently tracked surviving boundaries and tested a streaming implementation. Both agreed through length ten. Only C++ ran the longer test. A possible loss means some greedy tie order scores below optimum. These are finite checks of the arguments, with no statistical interpretation.',411)
    sub(425,'Separate the proof from the implementation')
    paragraph(449,'Yosys checked all operand values for the three surviving staged and compact instructions and the six-word example. A wrong shift field produced a counterexample replayed with Icarus. No proof covers the entire CPU or arbitrary software. The Mac ran Verilator and routed ECP5 25K cores with seeds 7, 19 and 41. All cycle counts are simulated. Build and placement times remain separate.',530)
    paragraph(542,'The evidence concerns one software selector, with no independent lineages or board test. Sharing a definition across sites, repricing the actions by area, or refreshing the profile can change the problem. A new experiment must let software represent the same compositions and charge the entire search. The project has no priority claim or external review.',612)
    sub(627,'Sources and materials')
    link(48,648,'Gforth selection, p. 4','https://www.complang.tuwien.ac.at/anton/euroforth/ef03/ertl-gregg03.pdf')
    link(206,648,'CHIPS, Section VI','https://www.doc.ic.ac.uk/~wl/papers/08/tcad08ka.pdf')
    link(360,648,'Pair encoding theory, Sections 1-3','https://arxiv.org/pdf/2411.08671')
    paragraph(673,'The linked repository includes both full arguments, precedents, costs and raw traces. Run make frontier-audit or make frontier-live. Cheick framed the research. Codex developed the argument, code and tests and drafted this report.',733,size=11.5)
    c.save()


if __name__=='__main__':
    Path('output/pdf').mkdir(parents=True,exist_ok=True)
    c=canvas.Canvas('output/pdf/frontier.pdf',pagesize=(612,792),invariant=1)
    c.setAuthor('Recursive hardware research project')
    c.setTitle('When can a processor plan its own upgrades in advance?')
    generate(audit())
