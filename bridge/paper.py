"""Render the illustrated technical note from verified tables with ReportLab 4.4.10."""
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

from .audit import audit
from .check import cost_fn
from .verify import load

data=audit()
out=Path("output/pdf/one-slot.pdf")
out.parent.mkdir(exist_ok=True,parents=True)
c=Canvas(str(out),pagesize=(612,792),invariant=1)
c.setTitle("One empty slot | When a better dictionary has to get worse")
c.setAuthor("Recursive hardware research project")
ink="#192D33"
leaf="#155D4C"
brick="#A33F24"
grey="#435D62"
pale="#E4EDE7"
paper="#FBF9F2"
line="#B9CBC4"
sand="#F7E7DA"
H="Helvetica"
B="Helvetica-Bold"
P="Times-Roman"
I="Times-Italic"
T="Times-Bold"
M="Courier-Bold"
root="https://github.com/CheickDiakite-yikes/recursive-hardware"
folder=root+"/tree/main/bridge/"
margin=49
width=514
folio=0


def txt(x,y,s,font=P,sz=14,col=ink,align="left"):
    s=str(s)
    w=c.stringWidth(s,font,sz)
    start=x-(w if align=="right" else w/2 if align=="center" else 0)
    if start<34 or start+w>578 or y>767:
        raise ValueError((folio,x,y,s))
    c.setFont(font,sz)
    c.setFillColor(HexColor(col))
    c.drawString(start,792-y,s)


def rect(x,y,w,h,color):
    c.setFillColor(HexColor(color))
    c.rect(x,792-y-h,w,h,stroke=0,fill=1)


def rule(x,y,x1,y1,col=line,stroke=0.65):
    c.setLineWidth(stroke)
    c.setStrokeColor(HexColor(col))
    c.line(x,792-y,x1,792-y1)


def para(y,s,sz=14,lead=18.2,font=P,col=ink,x=margin,w=width):
    lines=simpleSplit(s,font,sz,w)
    for row in lines:
        txt(x,y,row,font,sz,col)
        y+=lead
    return y


def link(x,y,s,url,sz=10):
    txt(x,y,s,B,sz,leaf)
    w=c.stringWidth(s,B,sz)
    c.linkURL(url,(x,792-y-3,x+w,792-y+sz),relative=0,thickness=0)
    rule(x,y+2,x+w,y+2,leaf,0.45)
    return x+w+18


def page(section,title,subtitle="",large=False):
    global folio
    if folio:
        c.showPage()
    folio+=1
    c.bookmarkPage(str(folio))
    c.addOutlineEntry(title,str(folio))
    rect(0,0,612,792,paper)
    txt(49,36,"RECURSIVE HARDWARE     /     TECHNICAL NOTE",B,9,leaf)
    txt(563,36,section.upper(),B,9,leaf,"right")
    rule(49,49,563,49)
    txt(49,112 if large else 99,title,T,51 if large else 32)
    if subtitle:
        end=para(143 if large else 127,subtitle,18 if large else 16.2,21,I,leaf)
        return end+13
    return 132


def end(y,links):
    print(folio,"text ends near",round(y))
    if y>716:
        raise ValueError(("too long",folio,y))
    x=49
    for s,href in links:
        x=link(x,722,s,href if href.startswith("https") else folder+href)
    rule(49,738,563,738)
    txt(49,756,"ONE EMPTY SLOT     /     21 DECEMBER 2026     /     DRAFT FOR REVIEW",B,8.5,grey)
    txt(563,756,"%02d   /   09"%folio,B,9,grey,"right")


def table(y,headers,rows,widths,high=(),mono=False,rh=24,sz=11.8):
    if sum(widths)!=514:
        raise ValueError(widths)
    for i,row in enumerate([headers]+rows):
        if not i or i in high:
            rect(49,y,514,rh,leaf if not i else pale)
        x=49
        for j,(item,w) in enumerate(zip(row,widths,strict=True)):
            f=B if not i or i in high else M if mono and not j else H
            size=10.0 if not i else sz
            if c.stringWidth(str(item),f,size)>w-12:
                raise ValueError(("wide",item,w))
            txt(x+8 if not j else x+w-8,y+rh/2+4,item,f,size,
                paper if not i else leaf if i in high else ink,"right" if j else "left")
            x+=w
        y+=rh
        rule(49,y,563,y)
    return y+22


def sub(y,s):
    txt(49,y+3,s,T,18,leaf)
    return y+24


def cap(y,s):
    return para(y,s,11.1,14.4,H,grey)


def banner(y,heading,detail):
    rows=simpleSplit(detail,P,14.3,481)
    ht=44+18*len(rows)
    rect(49,y,514,ht,pale)
    txt(65,y+21,heading,B,10,leaf)
    para(y+43,detail,14.3,18,P,ink,65,481)
    return y+ht+19


y=page("01    /    The question","One empty slot","When a better dictionary has to get worse",True)
y=para(y,"The barrel shifter needed 62 presses. We knew how to do the same job in 60. Between the two answers stood a number larger than either of them.",17.5,22.5)+8
y=para(y,"Imagine a printer with space for four stamps. Each stamp prints a short string in one press. A single letter always costs one press, too. Change one stamp at a time and count what it costs to print the whole job after each change.",15,19.5)+6
y=para(y,"For one small piece of a public circuit, every route to a cheaper printing must pass through a cost of at least 65. Borrow a slot, use it, and give it back. The same final answer is within reach without ever going above 62.",15,19.5)+3
top=y
for j,(label,route,col) in enumerate(zip(["FOUR SLOTS","BORROW ONE"],data["tours"],[brick,leaf])):
    yy=top+33+j*58
    txt(49,yy+3,label,B,10,col)
    pts=[196+327*i/(len(route)-1) for i in range(len(route))]
    rule(pts[0],yy,pts[-1],yy,col,1.3)
    for x,(value,ds) in zip(pts,route):
        c.setFillColor(HexColor(col))
        c.circle(x,792-yy,20,stroke=0,fill=1)
        txt(x,yy+6,value,T,18,paper,"center")
y=cap(top+136,"Each circle is the cost of a complete printing. The green route gives up some of its early savings as it goes. Its last step returns the spare.")+10
y=para(y,"We found this example only after our first experiment came up empty. The explanation for the escape turned out to be more general than the example. For four-letter words, a spare always suffices to install a chosen, equally good or better dictionary that changes up to four whole entries.",14.6,18.5)+6
y=para(y,"There is a bill for the extra steps. In simulation, sending every intermediate printing took over three times as long as sending the final answers directly. This study measures space during a change. Recursive speedup remains unproved.",14.6,18.5)
end(y,[("Open the evidence",""),("Try the barrel shifter offline",root+"/raw/refs/heads/main/bridge/one-slot.html"),("Read the proof","STAGING.md")])

y=page("02    /    An exact case","What changed in the box?","An audit of all 31,465 four-stamp dictionaries for one block.")
y=para(y,"The job is to write 32 small lookup tables from a barrel shifter, a circuit that shifts a row of bits by a chosen distance. Each pair of hex digits below is one byte. Four bytes make one word. Each word must be printed separately.")+5
rows=[]
for w,n in data["words"]:
    unit=cost_fn([bytes.fromhex(w)])
    rows.append([w,n,*[n*unit(frozenset(bytes.fromhex(s) for s in d)) for v,d in data["tours"][0]]])
sums=[sum(r[i] for r in rows) for i in range(1,5)]
assert sums==[32,62,65,60]
y=table(y,["Word","Copies","Start","First swap","Second swap"],rows+[["Total",*sums]],
        [122,70,92,110,120],(9,),True,21.5)
y=para(y,"We take out 3ff53ff5. Its five copies now need 20 presses. Putting in 00700070 saves 12 on a different row. We have lost three presses in all. Then we take out f53ff53f. One short stamp, 3ff53f, now serves both alternating words. Each needs one extra byte, on opposite ends.")+5
y=sub(y,"Could we have gone around?")
y=para(y,"There are 31 possible stamps. We priced every set of four, including pieces that help only one word. Join sets that differ by one swap. A limit of 64 leaves just seven sets reachable from the start. The best costs 62. At 65 we reach 91, including a 60. This proves the minimum peak, even allowing long detours.")+5
y=cap(y,"EPFL bar, block 13 counted from zero. Tables 416 through 447 in mapper order. We fixed the four most frequent whole words first, breaking equal counts by byte order.")
end(y,[("Inspect the prices","certificates.json"),("Independent search","check.py"),("Rebuild this example","demo.py")])

y=page("03    /    External workloads","The first test found no barrier","For every one of the 1,347 improvable blocks, we found a path to the optimum that never cost more than the preceding step.")
y=para(y,"We chose the 20 ordinary arithmetic and control circuits in EPFL’s public benchmark suite before mapping them. Berkeley ABC turned them into 134,927 tables with two to five inputs. We repeated the smaller tables to fill four bytes. Yosys checked their contents. We supplied the printer, the four slots and the update rules.")+5
y=table(y,["Best answer","Already there","1 change","2 changes","3 changes","4 changes"],
    [["16 tables","7,078","1,080","229","37","1"]],[103,105,70,78,78,80],rh=24)
y=cap(y,"Columns count the fewest replacements to reach any strict improvement. The last column is a memory-controller block. Four changes were necessary. Three flat steps led to a win.")+10
y=para(y,"After seeing zero forced losses in 8,425 blocks, we specified a second test. We kept the same circuits, grouped more tables together and read the five address bits in either their original or reversed order. Both readings preserve the information.")+4
y=table(y,["Tables per block","Blocks","Original losses","Reversed losses","In both"],
    [[32,"4,208",11,6,0],[64,"2,100",6,8,0],[128,"1,046",5,3,0]],
    [123,72,123,123,73],rh=22)
y=para(y,"At 32 and 128 tables, each of the 120 possible common address orders leaves at least one obstruction somewhere in the suite. Yet for each particular block, at least one of just two readings works. At 64, six orders avoid every obstruction. We verified one representative by checking all 2,100 blocks.")+5
y=cap(y,"These are counts for this mapping and these boundaries. Overlapping blocks, address orders and related circuits do not supply independent evidence about other workloads.")
end(y,[("Initial freeze","PROTOCOL.md"),("Later questions","FOLLOWUP.md"),("Address orders","PINS.md"),("EPFL source","https://github.com/lsils/benchmarks/tree/82d8cc6910419298e713a46644ed59fd3df53038")])

y=page("04    /    A constructive result","Why one spare is enough","A good destination can be chosen before we decide how to get there.")
y=para(y,"Start with any collection of whole four-letter words. Choose any equally good or better dictionary of the same size. If at most four entries change, one spare slot lets us install it without exceeding the starting cost. The alphabet, weights and total number of slots are arbitrary.")+4
y=para(y,"Leave shared entries alone. Add one new stamp. Then swap old for new until all the new stamps are in. Give the last unwanted stamp back. Order matters.")+5
y=sub(y,"The proof in brief")
y=para(y,"Choose one best final printing per word. Call its extra cost on outgoing word i, compared with having the whole word, d(i). Sort these costs from low to high. On words outside the starting box the new stamps save B in total. Since our destination is no worse, B covers the sum of the d values.")+4
y=para(y,"Each outgoing word can use at most two new stamps in a printing. Their combined credit is at most twice d(i). A missing piece can always be spelled out. At each step we only have to cover the d values of the words removed so far, plus their missing credits.")+4
y=para(y,"With four changes there are two tests. For the first removal, any division of the incoming stamps into two pairs has an affordable pair. For the second removal, at least one stamp can wait until last. If two can wait, split them between the pairs. If only one can wait, the two-credit limit guarantees an affordable pair among the other three. The linked proof gives the inequalities, including ties.")+5
y=banner(y,"A SEPARATE COMPUTER CHECK","For five and six changes we grouped the possible credits into 173 and 665 cases. Two solvers ruled out an obstruction in every case. Their encodings differ. Both rely on the same mathematical reduction.")
y=cap(y,"We also tested the four-change construction on 84,160 priced cases. It installed the chosen optimum in all 18,233 cases where an entry changed, including 202 complete replacements. These counts depend on which optimum the solver returned.")
end(y,[("Full proof","STAGING.md"),("Constructive algorithm","stage.py"),("Solver encodings","stage_solver.py"),("Case counts","install.json")])

y=page("05    /    A boundary","Why six letters are different","How many stamps might you have to replace before you can save even one press?")
y=para(y,"Fill the box with the most frequent whole words. A pair’s support counts distinct words containing those adjacent letters. A million copies of one word count as one.")+4
y=para(y,"With support at most two, these are the worst cases. Zero means no gain is possible.")+5
y=table(y,["Letters per word","3","4","5","6","7"],
        [["Replacements needed",0,2,2,6,2]],[194,64,64,64,64,64],(1,),rh=26,sz=13)
y=sub(y,"The eight words that force six")
y=table(y,["Copies of each","Words","In the initial six?"],
        [[11,"ABCDEF    DEFGHI    JKLMNO    MNOPQR","Yes"],[9,"ABCABC    GHIGHI","Yes"],[8,"JKLJKL    PQRPQR","No"]],
        [104,297,113],rh=22)
y=para(y,"Use ABC, DEF, GHI, JKL, MNO and PQR. Every word takes two presses. Grouping all 622,614,630 dictionaries by shared and private pieces gives the best costs at each distance, from zero through six.")-1
txt(306,y+19,"158       159       160       161       158       159       156",T,18,leaf,"center")
y+=46
y=para(y,"The upper bound uses a forest. Join two words when they share a useful piece in the final printing. A cycle spends enough slots to buy its words whole. After that simplification, counting the leaves bounds the number of changes. At length L we get at most (L - 2) squared, independent of box size.")+4
y=para(y,"Allow a pair to occur in three words. For every fixed length of at least four, there are weighted examples of arbitrarily large boxes that must be replaced in full. The alphabet grows. For four-letter words with equal weights, five replacements always suffice, whatever the support.",13.7,17.8)
end(y,[("Length proof and examples","LENGTH.md"),("Equal weights and prizes","PROOF.md"),("Exact counts","math.json")])

y=page("06    /    A limit","When a fresh start fails","Give the designer an empty box and let it buy the stamp that saves the most presses at each step.")
y=para(y,"Greedy buying beat the original in 37 of 39 cases with either tie rule. But in block 125 of the logarithm circuit, all ten greedy endings cost 87 against a start of 83. A route through 84 reaches 82.")+6
y=sub(y,"Can every greedy choice be forced into the same trap?")
y=para(y,"Yes. Give each vertex of a graph three incident edges. Give vertices and edges their own letters. For vertex A touching edge E, write AAEE. Also write EEEE for each edge. Weights make whole words the best buy at every step, however ties are broken.")+5
y=para(y,"A partly changed box leaves some words with just one of their two useful pieces. We choose a graph in which every cut through half the vertices separates many neighbors. Counting the resulting losses puts a floor under the cost of any route, including routes that backtrack.")+5
y=table(y,["Two distinct 1,440-slot jobs","Start","Loss at least","Best saving"],
        [["Only one better box","1,791,999","391","1"],["A proportional gain","1,791,520","145","480"]],[210,103,103,98],rh=24)
y=para(y,"Those are lower bounds on the worst step along a path. The second job’s reward is only about 0.027% of its starting cost. In the first job every entry must go. In fact, if every improvement requires all k entries to change, its gain can be at most 2 / [3(k - 1)] of what the starting box saved over single letters.")+6
y=para(y,"For an infinite family with k slots, m insertions allowed per move and q extra slots, any route staying under the initial ceiling has a limit.",13.8,17.5)
txt(306,y+15,"1,200 q   must be at least   0.7 max(0, k / 9 - m + 1)",T,16,leaf,"center")
y=cap(y+40,"A constant number of spares cannot suffice at fixed write width. These abstract examples require growing alphabets. They do not describe the EPFL sample.")
end(y,[("Graph construction","HARD.md"),("Integer certificate","hardened.json"),("Greedy controls","rivals.json"),("Graph existence","https://arxiv.org/pdf/1304.4132#page=9")])

y=page("07    /    Implementation","Where the spare fits","The fifth stamp has to live somewhere. We paid for it out of the words it shortened.")
y=para(y,"A stamp takes 32 data bits and two bits for its length. Nine bits can name a single byte or any of five stamps. The first length has an unused code, 11. We let it announce five records. Ordinary four-stamp frames stay unchanged. The fifth stamp and its announcement cost 36 bits, exactly four presses.")+5
y=para(y,"We can also store all the original bytes. That option removes two of the 39 barriers. One job is already as small as this format allows. The other can fall back to raw bytes on the way to a win.")+5
y=para(y,"For the remaining 37, we found sequences in which no complete frame needs more bits than its starting frame. In the barrel shifter, even the two frames holding five stamps fit.")+4
lengths=load("readers")["cases"][0][-1]
y=table(y,["Barrel shifter","Start","Add","Replace","Return"],
    [["Presses",62,50,55,60],["Complete bits",*lengths]],[150,91,91,91,91],(2,),rh=23)
y=sub(y,"Space at one moment and time spent on the way")
for label,count,color in [("Send every update",192054,brick),("Send the answer",61527,leaf)]:
    txt(49,y,label,B,11.3,ink)
    rect(166,y-10,287*count/192054,11,color)
    txt(563,y,f"{count:,} ticks",B,11.3,color,"right")
    y+=25
y=cap(y,"All 37 jobs combined. One tick per accepted bit and one reset per frame. We start after the shared initial state. Sending 118 updates costs 191,936 bits. Sending 37 final frames costs 61,490 bits. No pauses in this comparison.")+9
y=para(y,"The reader gets a complete new frame at each step. A host finds the sequence and rewrites the data. The ceiling bounds the size of a single stored frame. An in-place writer may need extra memory, and a machine allowed to install a complete answer at once can skip every intermediate frame.",14.1,18.3)
end(y,[("Bit test and format","PACKED.md"),("Individual sequences","packed.json"),("Reader circuit","stager.v"),("Test bench","framed.cpp")])

y=page("08    /    Engineering controls","The alternatives matter","Which circuit gets to choose its own address order?")
y=para(y,"For each 32-table block, we solved for the best four stamps. A single address order for all circuits needed 384,258 bytes. Choosing between ordinary and reversed order saved 471 bytes after paying one flag per block. Avoiding all press barriers gave back 18 of those bytes.")+5
s=load("storage")
p=load("counts")["totals"]["primary"]
y=table(y,["Storage model, including tails","Bytes across 20 circuits"],
    [[label,f"{value:,}"] for label,value in [
    ("Four raw bytes per table",p["raw_bytes"]),("Best single order across the suite",s["best_fixed"]),
    ("Two orders with a flag on every block",s["choose"]),("Two orders, avoiding every barrier",s["avoid"]),
    ("Best single order per circuit, free choice",s["best_per_design"]),
    ("Native widths, widths supplied",p["native_bytes"]),("zlib level 9 on each complete circuit",p["zlib_bytes"])]],
    [322,192],(5,),rh=21.5)
y=para(y,"One order per circuit wins by 1,564 bytes. Charge five bits for that choice and it takes 382,233 bytes. Picking the best pair per circuit with ten header bits and block flags takes 381,759. A fixed machine could do either. Whole-stream compression has different access costs.")+3
y=sub(y,"Two matched pairs of readers")
y=table(y,["Standalone design","Logic","Registers","Routed MHz for seeds 7, 19, 41"],
    [[label,r[0]["TRELLIS_COMB"],r[0]["TRELLIS_FF"],"   /   ".join(f'{t["mhz"]:.2f}' for t in r)]
     for label,r in [("One order",load("live")["fixed"]),("Two orders",load("live")["select"]),
                     ("Four slots",load("readers")["four"]),("Spare enabled",load("readers")["five"])]],
    [140,65,81,228],rh=20.5,sz=11)
y=cap(y,"All 12 ECP5-25k routes met 25 MHz. Logic counts TRELLIS_COMB. Each used nine RAM write cells, 38 I/O cells and no block RAM or DSP. Placement estimates and simulated ticks cannot establish board speed, power use or an end-to-end win.")
end(y,[("Storage ledger","storage.json"),("Rival designs","rivals.json"),("Routes and failures","receipts"),("Engineering limits","REVIEW.md")])

y=page("09    /    Reproducibility","What earned our confidence","One circuit changed a single answer. The checker caught it.")
y=para(y,"We inverted one truth-table bit driving output zero of the barrel shifter. With a shift of zero, one network returned a final bit of one and the other returned zero. A malformed token and a wrong expected byte also failed their checks.")+5
y=para(y,"The two-order reader reproduced 134,656 tables with and without pauses. Another 271 traveled as raw tails. We rebuilt all 20 networks from the barrier-avoiding readback and those tails. ABC proved 19 equivalent to the original circuits for all inputs.")+5
y=para(y,"The hypotenuse circuit timed out twice. For that case a separate checker propagated local truth tables through the original graph, matching signed signals all the way to the 128 outputs. This worked for 17 circuits overall. ABC covers the three that local matching could not resolve.")+4
y=sub(y,"Reproduce the result")
y=para(y,"Use the repository revision linked below. The full offline run needs Python 3.10 or later and a C++17 compiler. Separate targets rebuild the hardware, solve the weighted cases and check the public inputs. The 16-table test was fixed before mapping. The larger blocks, new proofs and readers followed inspection.",13.9,17.8)+2
txt(49,y+2,"make bridge-full TAG=replay1",M,12,leaf)
y=cap(y+23,"Run from a clean checkout with an unused tag. The evidence index records the commands, tool versions, original failures and scope of each result.")+8
y=sub(y,"Sources and assistance")
y=para(y,"Amarú, Gaillardon and De Micheli supplied the public EPFL suite under its repository license. Prior work includes dictionary selection, configuration compression, input permutations and reconfiguration under cost limits. The large-graph argument uses Theorem 5.5 of Marcus, Spielman and Srivastava. We make no priority claim.",13.4,17.1)+4
y=para(y,"Codex carried out the analysis, code and writing. Gemini Neon Extra High proposed the forest argument and six-letter example and challenged the work. Automated review leaves a need for independent human scrutiny. We did not run a physical FPGA.",13.4,17.1)
end(y,[("Evidence index",""),("Exact experiment revision",root+"/tree/9be2549d56e59858cfb954cc1c92bb81c6c31cbf"),("Prior work",root+"/blob/main/research/prior_art.md"),("License","EPFL-LICENSE"),("Fault","receipts/counterexample.txt")])
c.save()
print(out)
