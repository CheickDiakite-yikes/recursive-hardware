# How much room does an update take?

**Theorem.** Start with k distinct whole words of length four. Fix **any** destination dictionary of the same size whose cost is no greater. If at most four entries change, one extra live slot is sufficient to install that specific destination without ever exceeding the starting cost. This holds at every pair support, for every positive weight assignment, even if the start is a poor choice of whole words. One spare is necessary in the worst case, already for two replacements.

Follow the [press rules](PROOF.md). First add one destination entry, then replace one old entry at a time with a new one, then delete the last unwanted entry. A slot holds one stamp of any allowed length. Every intermediate stamp is usable. A step may cost more than the preceding step. The guarantee compares **each step with the start**. It says nothing about planning cost, simultaneous writes of a physical memory, or the cost of moving the encoded data. It also says nothing about starting from a dictionary of arbitrary fragments.

### Account for one printing

Leave the common entries untouched. Say there are r outgoing whole words and r incoming stamps. Pick one shortest destination printing for each distinct word and use it for all its copies. Each use of a stamp of length l saves l - 1 presses per copy relative to single letters. If some stamps are absent, spell out just those pieces. This always gives a legal upper bound on cost, even if a different printing would be cheaper.

For each incoming stamp j, let b_j be its weighted saving on words outside the start. Put B = sum b_j. For outgoing word i of weight w_i, let a_i = 3w_i and let c_ij be the credit from stamp j on this word. Put

    d_i = a_i - sum_j c_ij.

This is the extra cost to print i at the destination. It is at least w_i since its whole stamp is absent. The sum of row i is at most 2d_i. Its support has size at most two, since at most two purchased pieces fit in a four-letter printing. We have B ≥ sum d_i because the destination is no worse. Sort the outgoing words by increasing d_i.

Once R has gone and S has arrived we are safe whenever

    sum_{j in S} b_j ≥ sum_{i in R} (d_i + sum_{j outside S} c_ij).      (1)

The start and first addition are safe. Once all incoming stamps are present so is every remaining step. For r = 1 or 2 this finishes the proof. At r = 0 do nothing.

### Three changes

Write z_j = b_j + c_1j. We want a pair whose z values sum to at least a_1. Their total over all three columns is B + a_1 - d_1 ≥ a_1 + 2d_1 ≥ 5a_1/3, since B ≥ 3d_1 and a_1 ≤ 3d_1. The two largest take at least two thirds of that total, more than the required a_1. Bring those two in first and remove word 1 on the second arrival. This is the only intermediate test.

### Four changes

Use the same z values. Every partition of the four columns into two pairs has a pair whose sum is at least a_1. Here B ≥ 4d_1, so the sum of the four z values is B + a_1 - d_1 ≥ a_1 + 3d_1 ≥ 2a_1. That pair can be the first two arrivals.

Which column can come **last**? On the third arrival remove word 2. By (1) any column j with

    z_j + c_2j ≤ T,     where T = B - d_1 - d_2,

can wait. At least one can wait. The sum on the left over all four columns is at most B + 2(d_1 + d_2) ≤ 2B ≤ 4T.

If two or more can wait, separate two of them in a partition into pairs. Take the winning pair first and leave a column from the other pair until last.

If just one can wait, each of the other three has z_j + c_2j > T. Among those three, one c_2j is zero and a second is at most d_2. This uses both the support bound and the row sum. The corresponding two z values sum to more than

    2T - d_2 ≥ 3d_1 ≥ a_1.

Indeed 2B ≥ 4(d_1 + d_2) ≥ 5d_1 + 3d_2. These two columns can go first, leaving the designated column until last. This completes a constructive proof.

For necessity use ABCD and ABCE of weight seven, FGHI and FGHJ of weight five. The two heavy words cost 54 together with the remaining literals. The best alternative one swap away costs 55. The two shared prefixes cost 48. A spare lets us add FGH, install ABC, then remove the last heavy word. The [test](../tests/test_bridge.py) also checks a case from the EPFL barrel shifter.

### What the observation meant

The 39 observed repairs led us to this question. After the proof, one spare working on every instance of the four-slot experiment is a prediction of the rules themselves. More informative is whether a **zero**-spare path exists. With large dictionaries, [a different family](HARD.md) rules out any constant spare capacity at fixed write width.

### An exact calculation beyond four

For five and six changed entries we can ask a stronger finite feasibility question. Replace row i by an unordered pair of charges, each worth d_i, placed on the incoming columns. For two distinct nonzero credits these are the two end pairs of the word and each is exactly d_i. For one nonzero credit, put both charges there. For zero put both anywhere on the same column. This only increases the right hand side of (1) at intermediate stages. **A pair of distinct columns occurs on at most two rows**, because either concatenation gives only one possible outgoing word. Loops are unrestricted.

The result is a multigraph with r edges on r labeled columns. Row names do not matter, since all removal orders are tested and the d_i are free. Group graphs by relabeling columns. The weighted cases are still infinite. For each graph ask whether there exist nonnegative real b and d satisfying B ≥ sum d such that *no* compatible order satisfies (1). A state after t removals holds t + 1 incoming columns. It is reachable if it satisfies (1) and some predecessor is reachable. Before the first layer and after layer r - 2 no test is needed. Every allowed order is represented. Unknown answers are unresolved.

[The generator](stage_solver.py) uses exact linear real arithmetic. Z3 propagates reachable prefixes by implications and requires the last layer to be empty. Adding extra reachable flags cannot help satisfy that constraint. cvc5 instead defines viable suffixes by equalities, credits installed pieces and requires the first layer to be empty. Both use the same graph enumeration. The independent count of labeled patterns is the coefficient of x^r in (1+x+x²)^(r choose 2) (1-x)^(-r). A shared error in this reduction or the encoding could survive solver agreement.

An early attempt allowed five rows using the same two distinct columns. It produced a formal obstruction to that relaxation. It cannot be turned into five distinct four-letter words. The two-order restriction is essential to the calculation. None of these computations enters the proof through four.

### Solver results

Both encodings returned unsatisfiable in **every** legal class. The [digest and verdict ledger](solver.json) covers 173 classes at five (10,428 labeled patterns) and 665 at six (203,770 labeled patterns), for 1,676 solver calls. This is computer-assisted evidence for the extension through **six**, conditional on the reduction, enumeration, encoding and solver correctness. A [later result](../seven/PROOF.md) now supplies an integer certificate independent of both solvers, gives the first failure at seven and proves two spares suffice there. The original solver test alone made no inference to arbitrary size. A timeout in an earlier unpartitioned five-column search motivated grouping by incidence. The two encodings use different solvers. Neither emits independently proof-checked certificates here.

### Correction while drafting

The first draft at d63f4d1 incorrectly gave a factor of two on the sum of z in the three-change case. That factor is only justified for four. With three, the bound 5/3 above suffices. For example, the three old words AABB, BBCC and CCAA of weight two plus the outside words AAXY, BBXY and CCXY of weight two have a tied destination AA, BB, CC. Then a_1 = 6, d_1 = 2 and B = 6. The sum of z is 10, less than 12. The construction and this example are checked in the test suite. The error affected the explanation. No computation relied on the factor of two.

The standalone [inequality check](lemma.py) quantifies over a relaxation using only the two smallest removal costs and an unrestricted first credit row. Both Z3 and cvc5 find the incorrect three-column factor satisfiable as a counterexample query. Both refute violations of the two corrected bounds and of existence of a compatible schedule at three and four. See [verdicts](lemma.json). This check is independent of graph grouping at five and six.
