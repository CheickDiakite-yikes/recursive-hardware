"""Build the short note from the checked instances and proof objects."""
import json
import lzma
from pathlib import Path
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas
from .check import verify, base
from .upper import verify as verify_upper
from .coverage import main as verify_coverage
from .transfer import study, encode

doc = json.loads((base/"instance.json").read_bytes())
cases = json.loads((base/"cert.json").read_bytes())
peaks = verify(doc, cases)
with lzma.open(base/"layer.jsonl.xz") as f:
    stats = verify_upper(f)
other = verify_coverage()
if other != json.loads((base/"coverage.json").read_bytes()):
    raise ValueError("coverage numbers")
transfer = study()
if encode(transfer) != (base/"transfer.json").read_text():
    raise ValueError("transfer evidence")
results = transfer["summary"]
third = 2082 + results["three_cheapest_levels_at_seven"][2][0]
hand = (base/"PROOF.md").read_text().split("| S | P | F | M |")[1].split("\n\n")[0]
table = [[x.strip() for x in line.split("|")[1:-1]] for line in hand.splitlines()[2:]]
if len(table) != 16:
    raise ValueError(table)

root = "https://github.com/CheickDiakite-yikes/recursive-hardware"
url = root+"/tree/main/seven/"
out = Path("output/pdf/seven.pdf")
out.parent.mkdir(exist_ok=True, parents=True)
c = Canvas(str(out), pagesize=(612, 792), invariant=1)
c.setTitle("The seventh stamp | The exact cost of changing a live dictionary")
c.setAuthor("Recursive hardware research project")
ink, green, clay = "#192F32", "#105E4C", "#A03D1D"
muted, paper, rule, tint, warm = "#405F60", "#FCFAF3", "#BDD0C7", "#E3EEE6", "#F8E4D6"
R, I, T = "Times-Roman", "Times-Italic", "Times-Bold"
H, B, M = "Helvetica", "Helvetica-Bold", "Courier-Bold"
num = 0


def box(x, y, w, h, col):
    c.setFillColor(HexColor(col))
    c.rect(x, 792-y-h, w, h, fill=1, stroke=0)


def line(x, y, u, v, col=rule, width=.7):
    c.setLineWidth(width)
    c.setStrokeColor(HexColor(col))
    c.line(x, 792-y, u, 792-v)


def text(x, y, s, face=R, size=14, color=ink, align="left"):
    s = str(s)
    w = c.stringWidth(s, face, size)
    a = x - (w if align == "right" else w/2 if align == "center" else 0)
    if a < 35 or a+w > 577 or y > 768:
        raise ValueError((num, x, y, a+w, s))
    c.setFillColor(HexColor(color))
    c.setFont(face, size)
    c.drawString(a, 792-y, s)


def para(y, s, size=14.1, leading=18.5, face=R, color=ink, x=49, w=514, before=737):
    for t in simpleSplit(s, face, size, w):
        if y > before:
            raise ValueError((num, y, before, t))
        text(x, y, t, face, size, color)
        y += leading
    return y


def link(x, y, s, target, size=10):
    text(x, y, s, B, size, green)
    u = x + c.stringWidth(s, B, size)
    c.linkURL(target, (x, 790-y, u, 792-y+size), relative=0, thickness=0)
    line(x, y+2, u, y+2, green, .4)
    return u+18


def page(section, title, deck, cover=False):
    global num
    if num:
        c.showPage()
    num += 1
    c.bookmarkPage(str(num))
    c.addOutlineEntry(title, str(num))
    box(0, 0, 612, 792, paper)
    text(49, 37, "RECURSIVE HARDWARE     /     MATHEMATICAL NOTE", B, 9, green)
    text(563, 37, section.upper(), B, 9, green, "right")
    line(49, 50, 563, 50)
    text(49, 114 if cover else 100, title, T, 48 if cover else 31)
    line(49, 744, 563, 744)
    text(49, 762, "THE SEVENTH STAMP     /     22 DECEMBER 2026     /     TECHNICAL REPORT", B, 8, muted)
    text(563, 762, f"{num}   /   9", B, 9, muted, "right")
    return para(146 if cover else 128, deck, 17.5 if cover else 16.2, 21, I, green)


def head(y, s):
    text(49, y, s, T, 18)
    return y+23


def stamps(y, entries, color, slots=7):
    w = (514 - (slots-1)*5)/slots
    for j in range(slots):
        x = 49+j*(w+5)
        box(x, y, w, 34, color if j < len(entries) else "#EAE9E2")
        text(x+w/2, y+22, entries[j] if j < len(entries) else "-", M, 14, ink, "center")


y = page("01   /   The result", "The seventh stamp",
         "A printer has a full box of stamps and a better way to print the same job. How much room does it need to change its mind?", True)
y = para(y+16, "For six changes, one empty place is always enough. At seven, the printer can need two. We can name the first bill it cannot pay, down to a single press.", 16, 20)
text(49, y+17, "BEFORE     /     2,082 PRESSES", B, 10, muted)
stamps(y+26, list(doc["old"]), warm)
text(49, y+85, "AFTER     /     2,081 PRESSES", B, 10, green)
stamps(y+94, doc["destination"], tint)
y = para(y+157, "A press prints one letter or one stamp. The word AABB takes one press with its own stamp, two with AA and BB, four with letters alone. We print each word as cheaply as we can after every change. The job must never cost more than it did at the start.")
y = para(y+7, "The box starts with distinct whole words, each four letters long. A stamp holds two to four consecutive letters from a word in the job. The replacement box has the same size and costs the same or less to use. One move can add a stamp, remove one, or exchange one for another. A borrowed place is usable at once and must be given back.")
y = head(y+15, "The exact worst case")
for j, (r, q) in enumerate([("0 or 1", "0"), ("2 through 6", "1"), ("7", "2")]):
    x = 49+174*j
    box(x, y-5, 166, 62, warm if j==2 else tint)
    text(x+11, y+13, r+" CHANGES", B, 9, muted)
    text(x+11, y+43, q+" spare"+("" if q=="1" else "s"), T, 22, clay if j==2 else green)
para(y+80, "Count changes by the number of original stamps absent at the end. The guarantee covers any specified destination within the limit. The example forces two spares even if the printer can take any detour and accept any cheaper answer.", 13, 16.3)
link(49, 723, "Read the proof", url+"PROOF.md")
link(154, 723, "Inspect the checked paths", url+"cert.json")
link(310, 723, "Get the offline demonstration", url+"seven.html")

y = page("02   /   The example", "One press out of 2,082",
         "Put 1,005 copies of 23 words through the printer. You know which stamps to buy. Which of the seven old ones can you afford to give up first?")
y = para(y+9, "Here is the entire job. Each number says how many copies to print of each word beside it. Uppercase and lowercase letters are different. All 115 possible pieces of two or more letters are legal stamps.", before=235)
groups = {}
for w, v in (doc["old"] | doc["other"]).items():
    groups.setdefault(v, []).append(w)
y += 6
for v, words in groups.items():
    box(49, y-13, 514, 20, warm if words[0] in doc["old"] else tint)
    text(96, y+1, v, B, 11, ink, "right")
    text(116, y+1, "   ".join(words), M, 10.7)
    y += 22
y = para(y+10, "The seven old stamps, shaded in rust, are the seven most frequent words. Trading them away costs 646 presses. Buying abcd, efgh and ijkl saves 432. The four doubled letters save another 215 on the remaining words. The saving is 647. Only this trade wins.", 13.8, 17.4)
y = head(y+10, "The cheapest possible peak on each route")
for x, s in zip([49, 144, 236, 563], ["SPARES", "PEAK", "EXCESS", "BILL AT EACH STEP, INCLUDING BOTH ENDS"]):
    text(x, y, s, B, 8.3, muted, "right" if x==563 else "left")
for i, (q, peak, count) in enumerate(peaks):
    y += 24
    line(49, y-16, 563, y-16)
    text(51, y, q, B, 12)
    text(144, y, f"{peak:,}", B, 12, clay if i < 2 else green)
    text(237, y, peak-2082, B, 12)
    text(563, y, " ".join(str(a) for a, _ in cases[q]["path"]), M, 9.1, ink, "right")
y = para(y+27, "The middle line almost works. Add BB. Trade BBCC for abcd. Now trade BBAA for AA. The bill jumps from 2,034 to 2,083. One press too many. Another route might delay the jump. The next page shows why no route can avoid it.", 14.1, 18.3, before=705)
link(49, 722, "All 23 words", url+"instance.json")
link(148, 722, "Every move", url+"cert.json")

y = page("03   /   Necessity", "Watch the first stamp leave",
         "Keep an eye on AABB, BBAA, AACC and CCAA. Every winning route must eventually give up one of these four stamps.")
y = para(y+7, "If a piece helps only one word, replace it by that word. Drop duplicates. The bill cannot rise, and a move still loses at most one entry and gains at most one. Only AA, BB, CC and DD help more than one word. Call them A, B, C and D. An old word like AADD has ends A and D.", 13.4, 16.5)
y = para(y+4, "An empty place can buy at most 144 presses of savings on outside words. Allow that full credit. Shared stamps save 48, 48, 48 and 71 there, so they cost 96, 96, 96 and 73 in forgone credit. Sum those fees for the shared set S. For each missing old word add its copies times (3 minus the number of its ends in S), less 144 for the place freed. Call this total H.", 13.4, 16.5)
y += 5
box(49, y-12, 514, 30, tint)
text(306, y+8, "The bill is at least 2,082 + H - 144 times the number of spares.", T, 14, green, "center")
y = para(y+38, "Minimize H with the four watched stamps present (P), exactly one missing (F), or any number missing (M). Take all allowed negative terms. For F add the cheapest watched term to P. Ignore space limits here, giving the printer every advantage.", 13.4, 16.5)
y += 3
for panel in range(2):
    x = 49 + panel*265
    for j, row in enumerate([["S","P","F","M"]]+table[panel*8:panel*8+8]):
        yy = y+16*j
        box(x, yy-11, 249, 15.5, green if j==0 else (warm if row[0] in ("ABD","ABCD") else tint if j%2 else paper))
        for k, (offset, value) in enumerate(zip([9,112,173,236], row)):
            text(x+offset, yy, value, B if j==0 else M, 10, paper if j==0 else ink, "left" if k==0 else "right")
y = para(y+154, "Only ABCD has M below zero. Reaching -1 requires all seven old stamps gone and three purchases worth 144 each. Suppose H never exceeds 144. When a watched stamp first leaves, exactly one is missing, so use F. Only ABD or ABCD can work. Every predecessor with three shared stamps is already over 144 in P. That leaves only AD or BD before ABD.", 13.2, 16.1)
para(y+5, "The 116 in ABD needs both AADD and BBDD gone. Keeping either adds at least 36. Both had to be gone one step earlier. In AD that costs 103 + 72. In BD it costs 133 + 12. Even the smaller sum is 145. One spare pays for 144. That last press is unavoidable.", 13.2, 16.1, before=735)

y = page("04   /   Sufficiency", "Why six is safe",
         "Choose any better box, or even one that ties. To show that one spare will do, we need a route for every possible set of word frequencies.")
y = para(y+10, "Keep the stamps the boxes share. They are whole words and each prints for one press. Suppose r stamps have to leave. For every word pick one shortest way of printing it with the destination box. If a piece has yet to arrive, spell out its letters. This gives an upper bound on the bill.")
y = head(y+12, "Who pays for the change?")
y = para(y, "On words outside the starting box, give each new stamp j the savings it earns in that printing. Call its credit b[j]. For an old word i that will lose its stamp, call its final extra cost d[i]. Sum the credits to get B and the costs to get D. The destination is no worse, so B is at least D.")
y = para(y+6, "When a stamp leaves early we may have to pay for pieces still missing. Draw two marks for the word. Each costs another d[i] if its new stamp is missing. Where should we put the marks?")
y += 11
for j, (piece, explanation) in enumerate([
        ("AA + BB", "Two different pieces must both be pairs. Each saves one press per copy, exactly d[i] in total. Put one mark on each."),
        ("AAA + B", "One distinct piece can save at most two presses per copy, even if used twice. Put both marks on it. With no pieces, use any one column.")]):
    h = 63
    box(49, y-10, 101, h, tint)
    text(99.5, y+25, piece, M, 13, green, "center")
    para(y+4, explanation, 13.6, 16.5, x=164, w=398, before=y+48)
    y += h+6
y = para(y+8, "Two different stamps can share marks from at most two old words. AA followed by BB makes AABB. Reversing the order makes BBAA. There is no third order.")
y = para(y+7, "Now add a stamp. Swap one out and one in at a time. Finish by dropping the last unwanted stamp. Once every new stamp is in, B covers all that is due. In between, a state is safe if the credits present pay for the removed words and their missing marks.", before=700)
link(49, 722, "Precise inequality and path construction", url+"PROOF.md")

y = page("05   /   The certificate", "A receipt for every case",
         "Each word may have any positive weight. A small sum of inequalities can rule out a proposed failure for every weight at once.")
y = para(y+8, "Call a state bad if the charges from page four exceed the credits. If a schedule fails, it must contain a bad state. Suppose two proposed states have charges d[1] and d[2], and credits b[1] + b[3] and b[1] + b[2]. With three changes, their combined charge is at most D. Their combined credit is at least B. They cannot both be bad.")
y = para(y+6, "The certificate repeats that idea with positive integer multipliers. Add the multiplied charges and credits. The largest coefficient on any d must be at most the smallest coefficient on any b. Then the difference is at most zero. This works even for tied costs and real weights.")
y = head(y+12, "How the check ends")
y = para(y, "After t removals, t + 1 arrivals are present. For t from 1 to r - 2, join the listed states into schedules where both sets grow by one at a time. In a schedule with no known failure, try each possible first bad state. Rule out a branch whenever an entire certified sum would be bad, or one schedule is known to be safe. The checker rejects an unresolved branch. All branches close.")
y += 5
for x, t in zip([49, 156, 293, 427, 563], ["CHANGES","CLASSES","LABELED PATTERNS","SCHEDULES","INEQUALITIES"]):
    text(x, y, t, B, 8.6, muted, "left" if x==49 else "right")
for k, row in stats.items():
    y += 23
    line(49, y-15, 563, y-15)
    for x, v in zip([49, 156, 293, 427, 563], [k, *[row[name] for name in ("classes","labeled","schedules","inequalities")]]):
        text(x, y, f"{v:,}", M, 11.5, green if k==6 else ink, "left" if x==49 else "right")
y = para(y+26, "Rename the columns in every possible way. The checker rejects duplicate classes and counts all allowed patterns separately, giving an exact coverage test. The schedules in the table are a sufficient subset. It takes only one safe schedule to make an update possible.", 13.6, 17.6)
y = para(y+6, "Zero or one change needs no spare. At two, add a stamp, swap and delete. A spare can be necessary. Start with ABCD and ABCE at seven copies each, plus unstored FGHI and FGHJ at five each. The bill is 54. Every swap costs at least 55. The prefixes ABC and FGH bring the bill to 48.", 13.6, 17.6, before=698)
link(49, 722, "Integer checker", url+"upper.py")
link(147, 722, "Certificate", url+"layer.jsonl.xz")
link(229, 722, "Older hand proof through four", root+"/blob/main/bridge/STAGING.md")

y = page("06   /   The second spare", "The last stamp can wait",
         "Seven changes can be made safely with two empty places. A small choice at the beginning leaves six changes we already know how to make.")
y = para(y+6, "Install the stamp with the smallest outside credit first. Keep the old word with the largest final loss until the end. The six other credits total at least six sevenths of B. The six other losses total at most six sevenths of D. The credits still cover the losses.", 13.8, 17.4)
y = para(y+5, "Ignore the first credit. If one mark pointed to that stamp, double the other mark. If both did, put both on any remaining stamp. This can only raise the estimate of what is missing. It creates no new pair of different ends. The six-change proof uses one more spare. That makes two in all. Drop the last old word.", 13.8, 17.4)
y = head(y+12, "If the machine cannot swap in a single step")
y = para(y, "For any number q of spares, starting at zero, we can match the best swap peak using q + 1 spares and separate writes. Insert first, then delete. The extra box contains its predecessor and costs no more. Conversely, every visit to full size with q + 1 spares lies between an insertion and a deletion. Skip that visit. Its two neighbors differ by at most one swap.", 13.8, 17.4)
y += 6
box(49, y-8, 514, 77, tint)
for i, row in enumerate([("WORST CASE","1 CHANGE","2 TO 6 CHANGES","7 CHANGES"),("Atomic exchange","0","1","2"),("Separate insertion and deletion","1","2","3")]):
    for x, t in zip([61, 302, 407, 512], row):
        text(x, y+10+22*i, t, B if i==0 else T, 9 if i==0 else 14, green if i==0 else ink, "left" if x==61 else "center")
y = para(y+87, "For one change, try trading ABCD for EFGH at equal counts in a one-stamp box. Deleting first leaves both words to be spelled out.", 12.8, 15.8, I, muted)
y = head(y+8, "What made the difference?")
y = para(y, "Replace r old sets by r different new ones covering at least as much weight. Count each item once. It may belong to at most one set on each side. Each old set i has private weight d[i] and at most two positive overlaps. Each weighs at most d[i], or twice d[i] for a lone overlap.", 13.3, 16.3)
y = para(y+5, "Limit how many old sets the same pair of new sets can both touch. At a limit of two, one spare first fails at seven changes. At three or four it fails at six. At five or more it fails at five. The examples offer only the two sides. A limit of one remains open.", 13.3, 16.3, before=699)
link(49, 722, "All three coverage proofs and item weights", url+"COVERAGE.md")

from collections import Counter
from .sensitivity import check
jobs = json.loads((base/"sensitivity.json").read_bytes())
for row in jobs:
    check(row)
counts = Counter(x["outcome"] for x in jobs[1:])
if len(jobs) != 47 or counts != {"no improvement": 23, "one spare works": 23}:
    raise ValueError("sensitivity table")
y = page("07   /   Sensitivity", "One more copy of abcd",
         "We expected some single-copy edits to leave the printer stuck. All 46 either let it go or took away the reason to move.")
y = para(y+8, "Keep the seven old stamps. Take each of the 23 words in turn. Add one copy, put the count back, then take one away. For each new job ask whether any cheaper box exists. If it does, ask whether one spare can get us there without exceeding the new starting bill.")
y += 9
for j, (v, lab) in enumerate([(counts["no improvement"],"No cheaper box"),(counts["one spare works"],"One spare works"),(counts["blocked"],"Still blocked")]):
    x = 49+174*j
    box(x, y-6, 166, 66, warm if j==2 else tint)
    text(x+11, y+23, v, T, 27, clay if j==2 else green)
    text(x+11, y+45, lab, B, 11)
y = para(y+84, "Adding an old word or removing an outside word erases every strict gain. In each of the 23 opposite edits, one spare gets the printer to a cheaper box.", 13.9, 17.6)
y = head(y+11, "Why a single copy can matter")
y = para(y, "Look back at the one-spare route on page two. The only box over budget already holds abcd. It can print one more copy in one press. The old box needs four. Add a copy and a one-press deficit becomes two presses to spare. No other step can get worse relative to the start.", 13.8, 17.3)
y = head(y+10, "The exact distance")
y = para(y, f"Only one seven-stamp box costs 2,081, and only one costs 2,082. The next price is {third:,}. We counted boxes for each of the 16 choices of shared stamps on page three. Each remaining stamp serves just one word. For each word, list all choices of its private stamps. Combine the lists one word at a time, adding up slots and presses.", 13.6, 17.1)
y = para(y+5, "Repeat the job c times for any positive integer c. The win is c presses. Every one-spare route to it goes at least c over budget. Each edit shifts a bill relative to the start by at most three. With fewer than c/3 edits the winner still wins, every route still runs over, and no other box can close a gap of 28c.", 13.6, 17.1)
para(y+5, "Round c/3 up. Adding that many copies of abcd opens the route above. Removing that many erases the strict win, with a tie when c is divisible by three. No rival can benefit from the deletion relative to the old box, which already pays four presses per copy.", 13.6, 17.1, before=698)
link(49, 722, "Census and proof of the distance", url+"SENSITIVITY.md")
link(236, 722, "All 46 changes", url+"sensitivity.json")
link(341, 722, "Plan recorded before the census", root+"/commit/d6c3496")

y = page("08   /   Fixed job size", "Move one copy",
         "Trade one BBDD for one AADD. The printer still gets stuck. Try the reverse trade on the original job. This time it gets through.")
y = para(y+8, "The starting bill stays at 2,082 in both jobs. The winning bill stays at 2,081. Only the cost along the way tells the two jobs apart. We checked every way to change one word into another and keep the job at 1,005 copies. We asked this question after the first census.")
y += 10
for j, (key, lab) in enumerate([("no gain","No cheaper box"), ("safe","One spare works"), ("blocked","Still blocked")]):
    x = 49+174*j
    box(x, y-6, 166, 66, warm if j==2 else tint)
    text(x+11, y+23, results["transfers"][key], T, 27, clay if j==2 else green)
    text(x+11, y+45, lab, B, 11)
y = head(y+89, "Where the routes have to cross")
y = para(y, f"Moving a copy changes any bill relative to the start by at most six. Keep every box with up to eight stamps that costs at most six extra presses on the original job. That leaves {results['nearby']:,} boxes. Join two whenever a single move connects them.", 13.8, 17.4)
y = para(y+6, "Walk from each end through boxes at least six under budget. Those steps stay safe, even in a tie. Exactly 58 boxes touch both regions. Remove them and no route connects the ends. Any affordable one lets the printer cross if the finish still wins.", 13.8, 17.4)
y = para(y+6, "Of the 52 blocked transfers, 30 move a copy between words with the same doubled prefix and leave all 58 prices unchanged. In the other 22, at least one of those prices changes.", 13.4, 16.8, I, green)
y = head(y+10, "How soon can the answer change?")
y = para(y, "Repeat the job c times. The same test covers up to c transfers. Dividing the counts by c brings the maximum swing back to six. Every crossing starts at least c too high. Comparing the cost per word with the start, we found a transfer can save at most five at any crossing and change the final lead by at most four.", 13.6, 17.1)
y = para(y+6, "At the costly step on page two, BBCC takes three presses and abcd takes one. At the start they take one and four. Trade a BBCC for an abcd and the deficit falls by five. Every other step stays safe. Round c/5 up to get the fewest transfers that open a winning route. Reversing the trade erases the win in c/4 transfers rounded up. An exact tie counts.", 13.6, 17.1, before=697)
link(49, 722, "Proof and assumptions", url+"TRANSFERS.md")
link(203, 722, "All 506 transfers and 58 boxes", url+"transfer.json")
link(392, 722, "Independent checker", url+"transfer.py")

y = page("09   /   Evidence and limits", "How to challenge the result",
         "The most tempting shortcut is to try only the seven intended purchases. A cheaper route might use a stamp nobody meant to keep.")
y = para(y+10, "We checked every legal exit from each dictionary reachable below the claimed peak. For one spare and a ceiling of 2,082, there are 244 reachable dictionaries. Every move out costs at least 2,083. With no spare and a ceiling of 2,226, there are 39. Every exit costs at least 2,227. The test includes private pieces, early deletions and detours.")
y = para(y+6, "In the earlier study the host planned updates on circuit data. On all 37 updates that remained after allowing raw storage, one spare fit within the initial bit limit. Sending every change took 192,054 simulated ticks. Sending just the final answers took 61,527. We constructed the seven-stamp job to answer a mathematical question. We have no estimate of how often it occurs in practice.")
y = head(y+10, "Where the argument stops")
y = para(y, "The guarantee assumes four-letter words, equal slots, a start made of whole words, and immediate use of each new stamp. It prices printing. A machine must also plan, write and synchronize the update. This result establishes neither a net processor speedup nor compounding across generations.", 13.8, 17.6)
y = para(y+6, "Lim and colleagues study dictionary selection and parsing. Ohsaka and Matsuoka study sequences of changes under value constraints. Here we determine exact spare capacity for a restricted class. We make no claim of priority.", 13.8, 17.6)
x = link(49, y+2, "Lim et al., §2 and App. A", "https://arxiv.org/pdf/2501.06246")
x = link(x, y+2, "Ohsaka and Matsuoka, §3", "https://arxiv.org/pdf/2111.14030")
link(x, y+2, "Circuit study and receipts", root+"/tree/main/bridge")
y = head(y+37, "Reproduce it")
y = para(y, "Use Python 3.10 or later. Run make seven-audit for the proof, coverage variant and fault tests. Run make seven-sensitivity and make seven-transfer for both censuses. The checkers use integer arithmetic and the standard library. Z3 helped find schedules. The rerun below includes the fixed-size study.", 13.5, 17.2)
para(y+5, "Codex developed the construction, code and report. Gemini Neon Extra High challenged the proofs and checked calculations. Both are automated systems. This technical report has had no independent human peer review.", 12.8, 16.2, I, muted, before=698)
link(49, 722, "Repository", root)
link(132, 722, "Clean rerun", url+"receipts/referee/events.jsonl")
link(220, 722, "Methods and review", url+"REVIEW.md")
c.save()
print(out)
