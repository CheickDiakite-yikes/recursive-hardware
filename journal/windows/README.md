# When an extra option changes the first decision twice

A processor reads drawings between three lessons. Today it can keep a
programmable circuit or build a new circuit for the first rule. Tomorrow
it may want the flexibility of the programmable circuit back.

We left every drawing, delivery and build price alone. We changed how
often a computer with older wiring could temporarily load its programmable
circuit while the next circuit was being made. First the best decision
was to build. With one return it was to wait. With two it was to build
again. **The extra option always helped or did no harm. What changed was
which first decision benefited more.**

[Try the experiment](../../flagship/delivery.html) · [Plan](PLAN.md) ·
[Prices by schedule](decision.json) · [Stress tests](pressure.json) ·
[Two simultaneous delays](JOINT.md) · [Partial overlap proof](PARTIAL.md) · [Continuous price ranges](BOX.md)

## A worked example

There are 50,000 extra batches now and 100,000 after each later lesson.
Each batch contains 32 drawings. The example uses Optical, timing group 3,
first new workload. The letter P means programmable. A number tells how
many learned rules the circuit contains. P1P3 starts on P, builds the first
rule, reinstalls P for the next round and then builds all three rules.
That ordinary return to P counts in the bill. The extra allowance covers
a different operation, borrowing P just for the duration of a build.

| Temporary returns available | Fastest continuation if we wait | If we build now | First choice |
|---|---|---|---|
| None | PP2P, 181.896 s | P1P3, 181.165 s | Build |
| One for the job | PP23, 178.285 s | P12P, 180.644 s | Wait |
| One at each later build | PP23, 178.285 s | P123, 177.034 s | Build |

Times are projected and rounded to milliseconds. At each step we compare
the **best** legal finish from each decision, with all later deliveries
known. The first extra return saves the waiting side about 3.61 seconds.
Building now gains only 0.52. The waiting side has no use for another
return. It still has P when the second build starts. The builder can now
use P during **both** later builds. That saves it another 3.61 seconds.

More generally let Wᵢ and Bᵢ be the cheapest times after waiting and
building with allowance i. Every waiting plan starts the second break on
P. Hence W₂ = W₁. The reversal occurs exactly when

    B₀ < W₀    and    B₂ < W₁ < B₁.

If the only new price is an extra h ≥ 0 per temporary use, the best
waiting time with either positive allowance is min(W₀, W₁+h).
For the builder take min(B₀, B₁+h) and, with two returns, include
B₂+2h. An optimum at zero fee that uses fewer returns is already covered
by a lower-index term. Thus if the pattern holds at zero it persists
exactly for h < min(B₀−W₁, W₁−B₂). At equality there is a tie.
These formulas are consequences of nested options. The empirical
question is whether the measured costs ever satisfy the inequalities.

## What we predicted and what we measured

We noticed this pattern on existing data. Before timing new grids we
recorded the [plan and inputs at 2b79604](https://github.com/CheickDiakite-yikes/recursive-hardware/tree/2b79604d36968167c26809f987a9f82bbc685ec8/journal/windows).
We used the next 1,152 eligible unlabeled grids in the
[UCI Pen Digits data](../inputs/README.md). Of source rows 517 through
1,696 inclusive, 28 were duplicates or excluded. A workload has three
different batches. Twelve workloads share two rule histories. Each uses
the original guest program and five recorded price lists.

The old-input pilot took 0.123 s on an M4 Pro, with 2,277,376 peak
child bytes and about 496 KiB of scratch. The 216 new whole-core Verilator
launches took 47.698 host seconds in total with peak child memory
2,555,904 bytes. Nine launches per workload and history cover two,
three and four reachable devices across the three gaps. We checked
three reads of a resident batch per launch, including every prediction,
score, choice and custom instruction. Both consecutive intervals agreed
in all 216 cases. The [full compressed transcripts](traces.zip) contain
the checkpoint state, commands and original output recoverable by the
lossless decoder. The [input and timing record](results.json) includes
the chosen rows and all measured intervals.

We substituted **only the extra-batch times** into the original cost
tables. Each of 13 schedules starting on P gets its best legal return
subset. The [two calculations](decision.py) agree on every bill up to a
common firmware compilation charge. One enumerates temporary returns,
the other sorts their savings and prices integer splits by convex search.

| Comparison | Earlier 20 tables | New 120 combinations |
|---|---:|---:|
| Strict build, wait, build | 20 | 120 |
| Smallest advantage with no return | 0.389840203 s | 0.300184260 s |
| With one | 0.976777023 s | 0.938925943 s |
| With two | 1.198690260 s | 1.172914100 s |
| Initial queues for which all three signs persist | 41,953–70,164 | 43,757–69,256 |

The last row holds the later queues fixed. All first-action margins rise
by the same strictly increasing service difference as the initial queue
grows. The checker finds each crossing by integer search, reprices the
adjacent batches directly, and intersects across tables.

There are twelve new workload sets. The 120 comparisons are related
calculations. Neither the number of grids nor the number of prices
counts independent replications of a deployment effect. We measured
short reads in simulation. Long queues, reading while a file is made
and the switch itself remain modeled. There is no data ingestion,
queueing, board measurement or accuracy result here. The experiment
cannot establish a recursive advantage over fixed hardware.

## How the result breaks

All controls below are exploratory. Reviewers suggested them after
seeing earlier results.

**Count all image changes.** Replace the temporary allowance by a total
cap. Each change between adjacent plan symbols uses one, and a temporary
return uses one more. At caps 1, 2, 3, 4 and 5, the winning paths in
every comparison are PPP3, PP2P, PP23, PP23 and P123. The first action
changes just once. The double reversal depends on what resource is scarce.

**Charge every change.** At 50,000 batches now, with repeatable returns
and full overlap, the old 1.198690260 s breakpoint concerns a surcharge
on temporary returns only. Give every image change the same new charge q.
The first tie over all later deliveries occurs at **599,331,610 ns** per
change in the earlier tables and **586,443,790 ns** in the follow-up.
These are margins for additional delay beyond billed transfers and loads.

To prove it, take any waiting plan and copy its last two symbols after
building first. If the plan skips build 2, return normally to P. Otherwise
return temporarily to P during build 2. Either way the builder pays for
two more changes, exactly matches the later service and can mimic any
temporary return at build 3. In the notation of [the first proof](../RETURN.md)
the differences are D+a−2q and D+c−f−2q. The former is smaller because
c−f ≥ a, checked for all five waiting plans including PP22. Thus the
first tie cannot be earlier than (D+a)/2. At zero extra batches after
lesson 2 and 850,000 after lesson 3, direct minimization over all plans
selects PPP3 and P1P3, attaining this bound. We check the exact rational tie and both neighboring integer prices.
We make no claim about all higher charges or other construction prices.
When we shorten the final build alone to 5 seconds the witness still
works for all 20 original tables. At 1 second it fails in 16. This invalidates
that shortcut for finding a tie, leaving the actual thresholds open there.

**Swap the last two build times.** In the earlier tables the third
window is valuable enough to take the only available return. Exchange
build times 2 and 3, keep each actual transfer price and recompute both
credits. The three strict queue guarantees become 339,061, 129,574 and
24,562. The middle one now differs from the first. The
[partial-window lower bound](PARTIAL.md) applies by the same pairings.
For these fixed windows the checker confirms attainment with empty or
850,000-batch later queues on either side of every cutoff. Repeating
the exchange with the new read times gives 342,129, 131,844 and 24,591.
Both calculations leave the original transfer sizes in place.

**Try other build prices on the new inputs.** The [continuous test](BOX.md)
succeeds on the original tables. A common build price of 5 seconds and
99.5% usable time breaks the zero-return decision on Optical workload 8.
Waiting beats building by **24,364,160 ns**. All five price lists give
this result because we replaced the production prices. The second test,
with independent prices and another split, also fails on Optical workloads
8 and 11. A witness uses 18, 7 and 32 seconds at 95%, 100% and 95%
availability. Waiting wins by 29,737,060 and 21,461,780 ns respectively.

A nonpositive certificate alone proves no reversal. In the common-price
test the coarse bound also fails on Semeion workload 8. Every contrary
plan except PP23 is ruled out by the same inequality. Compare PP23 to
P1P3. Each pays for two builds, so the common build price cancels. With
common usable duration A, the four service credits are continuous and
affine between consecutive points of the form k·u and k·u−v. Evaluate
their difference at every such point and the two ends of the interval
[4.975, 32] seconds. The minimum advantage is **71,760 ns** at
4,975,160,000 ns. Consequently 23 of the 24 workload-history pairs
retain the pattern throughout the common range, and 22 throughout
the independent ranges. See [the calculator](pressure.py).

## Replay

Run `make windows` for the calculations and tests, or `make windows-traces`
to reconstruct and verify every new simulation. No outside compute,
download or original scratch directory is needed. The full study uses
the same [preparation and simulator binaries](../device/README.md)
as the earlier integrated program. With those exact binaries installed,
a new serial run is `python3 -B -m journal.windows.study --run tmp/new-windows`.
The runner resumes completed stages and preserves failed attempts.
Use an unused destination for a separate run. The scripts check a local
freeze. It is not a public registration or an outside audit.
