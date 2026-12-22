# The eighth stamp

22 December 2026 UTC · Computer-assisted theorem and a circuit-data check

[Revised paper](../output/pdf/eighth.pdf) · [Manuscript review](REFEREE.md) · [Circuit tables and shortest routes](RESULTS.md)

The paper leads with the later 852-press example. This proof starts with
the 516-press version. Both exhibit the same threshold. The [margin
argument](MARGIN.md) explains the difference. The [second checker](referee.py)
included in the PDF verifies both the six- and seven-entry proof tables.

Imagine a print shop with eight stamps and a better set in the mail. The old
set prints today's order in 516 presses. The new one needs 513. The customer
will pay for 516. Can the shop keep taking the order while it changes stamps,
one at a time?

With eight places on the shelf, the bill must reach **561**. Borrow one place
and it must still reach **519**. Borrow two and it can stay within **516**
from beginning to end. The examples below allow a swap in a single move.

## What changed since seven

Use the [four-letter model](../seven/PROOF.md) with distinct words, positive
weights, literal letters and every substring of length two through four legal.
Start with k whole words and end with k stamps costing no more. Every live
stamp works. A move adds at most one stamp and removes at most one. Return
all spare space. Let r count entries replaced.

Fix an optimal printing at the destination. Look at outgoing words printed
with two distinct incoming stamps. **No unordered pair of those stamps may
serve two such words.** This condition concerns a chosen printing, not all
substrings. One such optimal printing suffices. Loops are unrestricted.

In this class, one spare suffices through **seven** replacements. At **eight**,
two can be necessary and always suffice. The same threshold holds in the
[weighted coverage problem](../seven/COVERAGE.md) at m = 1. Allow two copies
of a distinct pair and the first failure moves back to seven. The distinction
matters even though the words have exactly the same length.

## Upper proof

For each removed row i let d[i] be the extra price of the word in its
destination printing. For each installed column j let b[j] be its saving
on words outside the start. The destination guarantee gives B = sum b at
least D = sum d. Fix an edge for each row, with the two incoming pieces as
ends. If there is only one distinct piece, put both ends there. If there is
none, use a loop anywhere. Two pairs each save exactly d[i]. With one
distinct piece the total saving is at most twice d[i]. Missing pieces can be
spelled in letters. Thus after removals R and arrivals S the excess is at most

    L = sum(i in R) d[i] (1 + number of its ends missing from S)
        - sum(j in S) b[j].

For coverage, d is private old weight, b is private new weight, and missing
overlaps have exactly these upper bounds by assumption. Nonnegative reals
are allowed. Cases through six are in the [prior certificate](../seven/upper.py).

At seven, first add a stamp. Swap five times, reaching successive layers
with t = 1 through 5 rows removed and t+1 columns present. Finish with a
swap and a deletion. The initial and final steps cost at most the starting
bill. At all five interior layers we can even keep the total count of
missing ends on removed rows at most one.

**Sorting.** Within each group of identical edges order rows by increasing
d. Order columns with no endpoints by decreasing b. Consider only states
taking prefixes in those groups. Replace each group's weights by its mean.
All selected rows in an identical group have the same multiplier. Taking
the smallest first costs at most the mean times the number taken. Taking
the largest bonuses first earns at least that much. No endpoint depends
on an isolated column. These simultaneous replacements can only raise L,
and preserve B and D. No other columns are grouped.

**Arithmetic.** Each line of the [certificate](proof.jsonl.xz) gives seven
edges, a set of states, and lists of positive integers attached to those
states. State bits 0–6 mark arrivals and bits 7–13 mark removals. Multiply
losses by the integers on a list and add. Let u be the resulting row
coefficients, v the unsigned column coefficients. Compare the largest group
mean of u against the smallest group mean of v by integer cross multiplication.
The former never exceeds the latter. The weighted loss sum is therefore
at most max(mean u) D − min(mean v) B ≤ 0. At least one listed state is safe.

**Logic.** The [checker](check.py) builds paths backwards by inclusion of
both masks. It tries to label each state either bad or good so every path
has a bad state and every arithmetic list has a good state. It repeatedly
forces the last available choice in a clause, then branches both ways on
one undecided state. Every branch fails. Hence some entire path is safe.
A small subset of all paths suffices. The numerical solver only proposed
states. This check uses Python integers and no solver.

**Completeness.** To recognize column relabelings the checker orders vertices
by degree and tries all orders within tied degrees. Every automorphism
preserves degrees. Equal minimum images occur exactly once per automorphism.
Divide 7! by that multiplicity for the orbit size. Reject duplicate orbits.
The total equals the independent count

    sum(j=0..7) choose(21,j) choose(13-j,6) = 1,966,080.

Choose j distinct nonloops, then distribute the remaining loops over
seven vertices. The 1,143 orbits use 25,360 states, 19,600 schedules and
83,237 integer inequalities. In 97 orbits the supplied states include a
missing end. This count describes the certificate. It does not measure
how often an end must be missing. An example showing why one can be
necessary uses all edges on four vertices plus a disjoint edge, all d = 1.
Put all seven bonus units on the unused vertex. To remove the first row
with both ends covered requires both available arrivals. Neither earns
anything. This last observation concerns schedules with no detours.

At eight, install the least bonus column first and save the largest d for
last. Remaining credits are at least 7B/8 and remaining liabilities at most
7D/8. Replace a lost endpoint by a copy of its partner, or use any loop
if both disappeared. This overcharges missing ends and creates no new
distinct pair. The seven-row proof uses one more spare. Finally delete
the saved row. This proves sufficiency for any qualifying target.

## Lower proof

Use five letters A through E. Write AC for the whole word AACC. Take all
eight edges of the complete graph except AB and CD, each in alphabetical
order and each of weight 21. These are the old stamps. Outside the start put
abcd, efgh and ijkl at weight 14, then AAmn, BBop, CCqr, DDst and EEuv at
weight 9. The destination buys the three lowercase words and AA through EE.
It uses each edge once. [Exact instances and legal steps](examples.json).

Only AA through EE occur in multiple words. Project every other stamp to
its whole word, merging duplicates. Size and price never increase. A move
still adds and removes at most one. Write S for installed shared stamps,
X for absent old words and q for spares. There are at most |X| + q − |S|
places for outside whole words, each worth at most 42. Each shared stamp
already saves 9 on its outside word. A missing old word costs 21 times
three minus 21 per installed end. Subtract the 42 credit for its slot.
The result is negative only for an internal edge, when it is −21. Thus

    excess ≥ 33 |S| − 21 (number of edges inside S) − 42 q.

At sizes zero through five the first two terms have minima 0, 33, 45,
36, 27 and −3. At four the maximum number of edges is five. With borrowed
space returned only the full five can win. Any path must pass through two
shared stamps. This forces excess at least 45, 3 or 0 after including the
starting price. The saved paths attain all three.

In coverage use three items of weight 21 per old set, one private and
one shared with each endpoint. Give new sets bonuses 9,9,9,9,9,42,42,42.
The identical bound holds. Covered weight grows from 504 to 507. The best
minimum during the change is 459, 501 or 504. The [independent search](witness.py)
checks all 65,536 coverage selections and tests the two lower cuts on
the original 80-stamp dictionary without projecting away a single stamp.

## Reproduce

Run `make eighth eighth-test` from the repository root with Python 3.10+.
Rebuild with `make eighth-rebuild TAG=fresh`, C++17 and the same Z3 4.15.5 executable.
The [circuit protocol](PROTOCOL.md) and [results by design](summary.json)
ask about the cheapest distance to any improvement. The [follow-up](OPTIMUM.md)
asks about reaching a global optimum. The two endpoints must be kept separate.

## What the reviewers changed

[The larger margin](MARGIN.md) came from a counterexample proposed by
Gemini. Using AA twice in AAAA increased the guaranteed margin relative to
the starting bill. The improved order costs 852 at the start and 846 at
the end. One spare forces 858. Both bounds were checked against all legal
substrings. A separate objection exposed a gap between proving a unique
minimum and ruling out every other saving. In the code we now compare
the last purchase with the first rejected purchase and charge for replacing
a whole word with a private piece. In the 852 order those penalties are
at least 42 and 28 respectively, both greater than the six-press saving.

[The full circuit results](RESULTS.md) establish a different, finite
guarantee. Run `make eighth-optimum` with a C++17 compiler for the
all-target check. See the [review record](REVIEW.md) for remaining limits.
