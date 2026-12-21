"""Generate the research note from the machine-checked tables."""
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from pathlib import Path
from .self_audit import audit

INK, TEAL, MUTE, RED, PALE = '#122D3B','#006D64','#455E6A','#AD401B','#E5F2ED'
ROOT = 'https://github.com/CheickDiakite-yikes/recursive-hardware/tree/main/bootstrap'
FONT, BOLD, SERIF = 'Helvetica','Helvetica-Bold','Times-Roman'


def text(x,y,s,size=10,font=FONT,color=INK,right=False):
    c.setFillColor(HexColor(color))
    c.setFont(font,size)
    (c.drawRightString if right else c.drawString)(x,792-y,s)


def bar(x,y,w,h,color):
    c.setFillColor(HexColor(color))
    c.rect(x,792-y-h,w,h,stroke=0,fill=1)


def para(y, s, size=12, width=510, x=51, limit=735):
    for line in simpleSplit(s,SERIF,size,width):
        text(x,y,line,size,SERIF)
        y += size*1.25
    assert y <= limit, (s[:20],y)
    return y


def sub(y,s):
    text(51,y,s,14,BOLD,TEAL)


def page(n, topic, a,b):
    if n>1:
        c.showPage()
    text(51,44,'HARDWARE FEEDBACK     /     '+topic,9,BOLD,TEAL)
    text(561,44,'21 DEC 2026      /      EXPLORATORY',9,BOLD,MUTE,True)
    bar(51,54,510,1,TEAL)
    text(51,92,a,26,BOLD)
    text(51,122,b,26,BOLD)
    bar(51,746,510,0.7,TEAL)
    text(51,763,'Code, raw traces and skeptical review',9,BOLD,TEAL)
    c.linkURL(ROOT,(50,24,260,41),relative=0)
    text(561,763,f'RESEARCH NOTE      /      {n:02d}',9,BOLD,MUTE,True)


def generate(data):
    main, small = data['studies']
    table = main['table']
    costs = main['costs']
    last = table[-1]
    page(1,'RESULT','Three hardware upgrades,','one predictable destination')
    para(159,'A simulated RISC-V processor mined its own instruction stream and used the resulting circuits while searching for further upgrades. Each circuit reduced the work of the next search. A one-pass software selector reached the same final executable in about a third of the design cycles.',13,limit=237)
    sub(252,'Guest cycles to select the same three instructions')
    for j,(k,title) in enumerate([('virtual','Software replay'),('staged','Staged hardware'),('fixed','One pass')]):
        y=276+34*j
        text(51,y+12,title,10,BOLD)
        bar(158,y,325*costs[k]/max(costs.values()),15,TEAL if k=='fixed' else MUTE)
        text(561,y+12,f"{costs[k]:,}",11,BOLD,INK,True)
    text(51,381,'Includes profiling and selection through choice three. Host builds and installation are separate.',10,FONT,MUTE)
    sub(421,'What changed at each step?')
    para(445,'The first circuit extracted the destination register field from an instruction. The second tested whether an input equals 19, the immediate ALU opcode. The third shifted one register by a field from another. The guest chose consecutive instructions in its own optimized program. No custom call sites were written into its source.',limit=520)
    delta=last['software']-last['enabled']
    para(531,f"On the final search, the original selector took {last['software']:,} cycles. The three-instruction version took {last['enabled']:,}, saving {delta:,} cycles ({100*delta/last['software']:.2f}%). The two programs produced exactly the same proposals, scores and decision. Mapping the same circuits to all equivalent sites further reduced the cost to {last['reuse']:,} cycles.",limit=610)
    bar(51,625,510,90,PALE)
    text(65,648,'What the experiment establishes',12,BOLD,TEAL)
    para(668,'The inherited circuits accelerated the selector. Neither their presence nor their execution was necessary to recover its choices. The one-pass control was built after inspecting the pilot. This is a counterexample to a claim of necessity in one setting.',11.5,480,65,718)
    page(2,'METHOD','Separate faster execution','from a change in discovery')
    sub(157,'One saved machine, two paths')
    para(181,'A PicoRV32 guest enumerates straight-line chains of two or three operations writing the same register. Each intermediate result must feed the next instruction. A chain has at most two live register inputs, no interior branch target and no memory or control operation. Its score is the first instruction’s execution count times the number of words removed. Earliest address breaks ties.',limit=254)
    para(264,'The Mac captures retirement counts, rewrites direct branches, emits Verilog and runs proofs, simulation and routing. Both paths share a saved hardware state and an immutable copy of the current target and profile. Dispatch precedes timing. Each row below uses a different target. Compare within rows.',limit=335)
    xs=[51,152,234,308,389,466,560]
    for x,h in zip(xs,['Installed','Proposals','Original','Prior','All active','Uses','All sites']):
        text(x,347,h,9,BOLD,TEAL,x!=51)
    for row in table:
        g=row['g']
        y=370+21*g
        if not g%2: bar(51,y-13,510,18,PALE)
        for x,k in zip(xs,['g','candidates','software','previous','enabled','hits','reuse']):
            text(x,y,f'{row[k]:,}',10,FONT,INK,x!=51)
    text(51,454,'Cycles to final emission. Uses counts retired custom instructions with one site per installed unit.',9,FONT,MUTE)
    sub(488,'Constructive software replay')
    para(512,'Run the original selector on the current target as data. To predict the profile of the rewritten selector, retain the first PC count of each contracted chain and discard the other counts. Run the original selector again with that projected profile. Apply the emitted rewrite and repeat. This reconstructed every count and decision across all four stages.',limit=585)
    para(598,'Why it works here. For fixed input and deterministic execution, each entry to an eligible chain executes all its words once. Equal register results and relocated direct branches preserve the next block. Induction over blocks preserves the retained counts. Applying this argument at each rewrite preserves the next choice. Timing-dependent inputs, traps, indirect control flow or changing external state can break the argument.',limit=682)
    para(699,'This reasoning is conditional. We checked the concrete runs and proved the generated units over all operands. We did not prove the whole compiler or core correct.',11,limit=740)
    page(3,'ROBUSTNESS','Equal scores conceal','different hardware costs')
    ties = data['ties']
    ok = [r for r in ties if r['fits']]
    lo,hi = min(r['cells'] for r in ties),max(r['cells'] for r in ties)
    para(156,f"Of 816 possible three-site choices, 20 tied for first. We routed all 20. Only {len(ok)} fit the cap. They range from {min(r['last'] for r in ok):,} to {max(r['last'] for r in ok):,} cycles on the same final search with every matching site used. The full set spans {lo:,} to {hi:,} logic cells.",limit=216)
    sub(225,'Whole-core logic cells by tied set')
    ordered=sorted(ties,key=lambda r:r['cells'])
    scale=122/(hi-2000)
    for j,r in enumerate(ordered):
        x=55+j*25
        h=(r['cells']-2000)*scale
        bar(x,371-h,17,h,TEAL if r['fits'] else RED)
        text(x,386,r['key'],8,FONT,MUTE)
    cap=371-400*scale
    bar(51,cap,510,0.9,INK)
    text(51,cap-6,'2,400 cap',9,BOLD)
    text(51,406,'Axis starts at 2,000. IDs index the six leading sites by address. Orange indicates rejection.',9,FONT,MUTE)
    sub(442,'What the clock and cost assumptions buy')
    base=table[0]
    delta=100*((last['enabled']/last['min_mhz'])/(last['software']/base['min_mhz'])-1)
    build=sum(data['ledger'][f'self-01/g{i}'][s]['seconds'] for i in (1,2) for s in ('synth','routing'))
    para(465,f"All main designs clear 25 MHz. Using each design's lowest reported frequency across three placements instead ({base['min_mhz']:.2f} and {last['min_mhz']:.2f} MHz), the three-site search projects to {delta:.2f}% longer than the original. This is an estimate across designs. The same-core fork holds frequency fixed.",limit=534)
    para(542,f"Staging saved {costs['virtual']-costs['staged']:,} guest cycles over software replay through the third choice. The Mac spent {build:.2f} seconds on the first two additional syntheses and six routes. These ledgers cover different work. Against one-pass selection both paths end with the same executable, so there is no per-use saving to recover extra setup.",limit=614)
    sub(631,'Scope and reproducibility')
    para(653,f"The size-optimized build reproduced the choices ({small['costs']['fixed']:,} one-pass vs. {small['costs']['staged']:,} staged cycles). Both builds share source. There is one algorithm, no independent sample, physical board, blinded deadline or evidence for open-ended improvement. Run make self-audit for the tables. The linked archive documents automation, comparators, related work and remaining tests.",11.5,limit=736)
    c.save()


if __name__ == '__main__':
    Path('output/pdf').mkdir(parents=True,exist_ok=True)
    c=canvas.Canvas('output/pdf/self.pdf',pagesize=(612,792),invariant=1)
    c.setTitle('Three hardware upgrades, one predictable destination')
    c.setAuthor('Recursive hardware research project')
    generate(audit())
