# What the circuit data can settle

**One spare is the exact worst case for these data.** In every tested block,
every best whole-word starting box can reach **every** globally cheapest box
without the bill exceeding its starting value, using at most one extra place.
Some blocks need that one. This statement is about presses under a specified
encoding of 20 EPFL circuits. It says nothing about a physical reconfiguration
port, how fast the processor runs, or the price of finding the path.

## Three questions, kept separate

We reused the [pinned EPFL mapping](../bridge/README.md) and its
[per-design hashes](../bridge/sources.json). A word holds four bytes of a
mapped lookup table. Counts within a block supply the weights. Start at the
most frequent whole words, breaking ties by ascending byte order. A case
is a block and a capacity. Use k = min(capacity, number of distinct words)
and count only boxes of size k at the endpoints. If all words fit, this
counts the exact full-word box once and ignores arbitrary unused fillers.
All 12,616 cases finished. No case was dropped. Each block appears at both
capacities and the 64-cell partition reuses the 32-cell data.

### A first saving

[Fixed at 29e5e15](https://github.com/CheickDiakite-yikes/recursive-hardware/commit/29e5e15)
before opening these endpoints. We had seen other analyses of the same data.
The first two rows are primary. Columns 1, 2 and 3 count the minimum number
of entries missing from the original box at a cheaper endpoint, ignoring
the route. The last two columns divide the improving
cases by the minimum number of spares.

| Cells | Slots | Cases | Already optimal | 1 | 2 | 3 | Zero spares | One spare |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 32 | 7 | 4,208 | 3,297 | 811 | 92 | 8 | 911 | 0 |
| 32 | 8 | 4,208 | 3,223 | 852 | 109 | 24 | 985 | 0 |
| 64 | 7 | 2,100 | 1,594 | 476 | 25 | 5 | 499 | 7 |
| 64 | 8 | 2,100 | 1,554 | 503 | 39 | 4 | 537 | 9 |

In 2,948 cases something cheaper exists within **three entries**.
Counting 12,616 cases as tests of a seven-entry
obstruction would be misleading. The sixteen failures with no spare come
from log2, multiplier and sin. Their starting components have 43 states in
total. The checker tried every legal exit, including private pieces, swaps
and deletions. Every path to any cheaper goal must leave that component.
An optimum is cheaper in those cases, so the one-spare guarantee below
is sharp. [Case data](blocks.zlib) · [Per design](summary.json) ·
[Repricing code](reprice.py)

These sixteen failures hold for **every** tied best whole-word start in
each case. If a different tied start admitted a route, equal-bill swaps
from the recorded start to that one would give the recorded start a route
too. There are 16 separate components with 43 states in total.
At 64 cells the seven-place counts are log2 3 and multiplier 4. At eight
places the counts are log2 5, multiplier 3 and sin 1. The primary 32-cell
analysis found no such case.

### How many moves until a saving?

The first manuscript could be read as claiming a safe three-move route
in all 2,948 cases. That reading is false. We asked this follow-up after
seeing the paths. A saving counts when the spare is back and the bill is
strictly below its starting value. Every earlier bill must stay at or below
the start. A swap, an addition and a removal each count as one move.

| Closest cheaper endpoint | Least spares | Moves at minimum space | Moves with one spare allowed | Cases |
|---:|---:|---:|---:|---:|
| 1 | 0 | 1 | 1 | 2,642 |
| 2 | 0 | 2 | 2 | 253 |
| 2 | 0 | 4 | 3 | 2 |
| 2 | 1 | 3 | 3 | 10 |
| 3 | 0 | 3 | 3 | 35 |
| 3 | 1 | 4 | 4 | 6 |

**Why these are minima.** Distance r requires removing at least r old
entries. An underfull cheaper box could be filled with old entries for
free in the distance calculation, so the lower bound still holds.
If a spare is necessary, some move first increases the size above k.
That move removes nothing. Hence the lower bound rises to r + 1.
The [archived paths](blocks.zlib) reach these bounds except in two cases.
The [checker](moves.py) reprices the paths, proves the distance and
checks the no-spare components wherever a spare is necessary.

**Two entries away, four moves from home.** In block 65 of log2 (64 cells,
zero-based) the same detour works at both capacities. With seven places,
the bill is 166. Swap 00007707 for 7707, 00000080 for 0000, 00000010 for
000000, then 0000 for 00007707. The first three bills stay at 166. The
fourth falls to 165. These strings are hexadecimal bytes. With eight places
subtract six throughout. Breadth-first search over every legal substring
and deletion, with no spare, reaches 1, 3, 3, 4 new boxes at depths 0 to 3
for seven places and 1, 13, 29, 25 for eight. Every one ties the start.

With a spare, add 000000, swap 00000010 for 7707, then drop 00000080.
This reaches the **same endpoint** in three moves, with bills 166, 164,
162, 165 at seven places. Two moves cannot suffice. Both would have to
remove an old entry, so neither could use the spare. Six other cases
still require four moves with a spare. These are counts of cases on
overlapping inputs, without inference to other designs.
[Exact counts and routes](moves.json) · `python3 -B -m eighth.moves`

### A global optimum

The [stronger question](OPTIMUM.md) was recorded at
[0918bda](https://github.com/CheickDiakite-yikes/recursive-hardware/commit/0918bda).
For each case pick the cheapest attainable bill. Among ties count the
fewest changed stamps relative to the original byte-order start.

| Cells | Slots | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 32 | 7 | 3297 | 351 | 226 | 157 | 90 | 56 | 28 | 3 | 0 |
| 32 | 8 | 3223 | 364 | 208 | 142 | 124 | 73 | 47 | 25 | 2 |
| 64 | 7 | 1594 | 288 | 130 | 65 | 19 | 4 | 0 | 0 | 0 |
| 64 | 8 | 1554 | 297 | 141 | 70 | 29 | 9 | 0 | 0 | 0 |

Thirty cases on 27 blocks reach distance seven or eight. They come from
mem_ctrl (28 cases) and cavlc (2). All 30 have a direct path with **strictly
decreasing** cost at every swap, using no spare. At mem_ctrl block 129
(zero-based), all 32 words occur once. At capacity eight, the first eight in
byte order all leave. The bill reads 104, 100, 99, 98, 97, 96, 95, 94, 93.
Block 138 ends at 92. An eight-entry displacement can be easy.

A [Python search](optimum.py) and an [independent C++17 enumeration](enumerate.cpp)
agree on every best bill and nearest distance. The latter visits 192,786,831
shared subsets including empty subsets, with no pruning. It enumerates all
eight cut patterns of each word, charging a repeated piece only one slot.
[Saved endpoints and paths](optima.zlib) · [Per design](optima.json)

### Could the order alone spoil the result?

We tested this **after** reading the 30 saved paths. Hold each saved
target fixed. A direct route of length r chooses the order of r departures
and independently the order of r arrivals. It has no spare and no detour.
There are (r!)² orders. [Count them](orders.py) without listing them all.
At a box reached after t swaps, undo one of the t arrivals and restore
one of the t absent old entries. Sum predecessor counts, filtering each
edge separately for the desired price condition. Each order has one last
swap. The unrestricted count must equal (r!)².

| Cases | Distance | Never above start | Never rises | Strictly falls each step |
|---:|---:|---:|---:|---:|
| 24 | 7 | 1 | 1 | 1/7 |
| 3 | 7 | 1 | 1 | 1/5 |
| 2 | 8 | 1 | 1 | 1/8 |
| 1 | 7 | 61/70 | 6/7 | 23/210 |

These are exact fractions within a case, counting orders equally. They
describe no deployed scheduler. [Per-case counts](orders.json)

**Check the exception.** At mem_ctrl block 75, 32 cells, eight places, the
common stamp is 44444444. The seven outgoing words each occur once. Three
start with three zero bytes. Four start with just two. The arriving stamps
are five whole words containing no double zero, a double zero and a triple
zero. Outside the start four words contain just the double and one word
contains a triple. The whole-word swaps before the first short stamp tie.
Installing the double first saves at least five against three lost. Even
the later triple costs at most one net press, since it improves the outside
triple by one and the removed stamp was already covered by the double.

If the triple arrives first and a of the three triple-prefix old words have
left by then, the excess is 3 − 2(1 + a). Subsequent whole-word swaps cannot
raise it. The double will save at least four on outside words against at
most three lost. Thus the route exceeds the ceiling exactly when the triple
precedes the double and none of those three old words has yet left, including
the simultaneous departure. At position t the first event has fraction
(7 − t)/42. The second has fraction C(4,t)/C(7,t), independently.
Sum the products for t = 1 through 4 to obtain **9/70**. For example,
exchanging 0000111f for 000000 immediately raises 101 to 102.

**Check block 129.** The two-zero stamp 0000 occurs once in fourteen words,
always at one end. Ignore private proper fragments by the dominance argument
below. The other shared pieces are 0000f0, 00f0, ef00, f000, fe00, ff00
and ff0000. Starting from letters, their upper savings are 4, 2, 3, 2,
3, 3, 4 by counting all occurrences. Without 0000, eight stamps save at
most 4 + 4 + 6 × 3 = 26. With it, charge one back for each used occurrence
overlapping the zero pair. Two disjoint pieces cannot both touch an end
pair. The seven bounds become 2, 0, 2, 2, 2, 1, 2. Only the eighteen whole
words without a zero pair can still earn three. Thus precisely C(18,7)
boxes achieve 128 − 14 − 21 = 93. All eight starting words contain 0000.
Every optimum is disjoint from the byte-order start. The first swap must
bring in 0000 for strict descent. In that event every later swap loses
two and saves three. This explains the 1/8 for this block.

### Every optimal box, including ties

[Recorded at c38388f](https://github.com/CheickDiakite-yikes/recursive-hardware/commit/c38388f)
after the two eight-change paths. We asked whether the order used to break
ties created the apparent distance. This is an exploratory analysis.

A proper fragment serving just one word cannot occur in an optimum. If
the whole word is absent, replacing the fragment by that word strictly
helps. If the whole word is present, the fragment is redundant and some
other whole word is missing. Buy it instead. Thus every optimum consists of
a shared subset X and whole words W. Given X, price each word without
purchasing it. Its prize is frequency times (presses minus one). Take the
largest k − |X| prizes. If several are tied at the last prize, choose any
required number from that tie. This accounts for **all** completions and
counts each once. The empty subset is allowed.

Let H be the words strictly above the kth frequency, T those tied there and
q = k − |H|. Every best whole-word start consists of H plus q members of T.
For a given optimum its minimum distance from that family is exactly

    k − |W intersect H| − min(q, |W intersect T|).

To minimize that distance over completions at equal prize, take H before
T before the rest. Reverse this order to maximize it. One more H always
counts, one more T counts until the quota is filled, and another word
never counts. The distinction between a tie on price and a tie on frequency
is essential. If all words occur once the formula reduces to |X|. In block
129 **all** 31,824 optima are then just one change away from some tied start.

| Distance to a closest best whole-word start | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Optimal boxes | 502,869 | 2,234,273 | 844,003 | 163,188 | 12,064 | 655 | 2 |
| Cases by most distant optimum | 8,305 | 2,820 | 1,013 | 359 | 103 | 15 | 1 |

The [two boxes at six](edge.json) both occur in mem_ctrl block 61 at eight
slots. A [separate enumeration](edge.py) lists all 9,426 optima internally.
Both extreme boxes have explicit paths with no spare, from 98 to 91 presses.

**Why this covers every pair.** Start at any best whole-word box and
choose any optimal target. Swap tied whole words until reaching a closest
such start for this particular target. Each swap changes the bill by zero.
Then at most six replacements separate the boxes. Apply the
[general six-change theorem](../seven/PROOF.md) with one spare. The tie swaps
cost moves. This proof gives neither a shortest route nor a monotone one.
The 30 observed strict descents refer only to the particular saved paths.

There are 186,306,460 starting boxes and 3,757,054 optimal boxes when
counted within cases. Summing the **within-case** products gives
5,979,611,173,884 ordered start-target pairs. This is a combinatorial count.
We did not run trillions of trials. The [C++ program](enumerate.cpp)
counts completions at the prize cutoff by one binomial coefficient.
[Python](ties.py) counts separate choices from the three frequency groups
and bounds remaining potential by the sum of individual stamp savings.
Replacing every future stamp by its literal letters proves that bound,
even when one stamp occurs twice. The [cross-check](verify_optimum.py)
compares the two counts and both distance extremes in every case.
[Extremes](ties.zlib) · [Counts and difficult cases](ties.json)

## Scope

The EPFL designs come from outside this project. The representation,
compiler mapping, capacity, order and block sizes are choices we made.
The same design can supply many related blocks. No sampling interval,
population failure probability, learning result or claim about all circuits
follows. The important negative result is structural. This corpus permits
a route through tied starts that the constructed eight-stamp job forbids.
