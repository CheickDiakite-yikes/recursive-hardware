# When should a processor build its next circuit?

[Full 44-page paper](../output/pdf/successor-full.pdf) · [New results and audit](REVIEW44.md) · [All 14 studies](STUDIES.md) · [40 pages](REVIEW40.md) · [36 pages](EDITION.md) · [Original 28-page edition](../output/pdf/successor.pdf) · [Download its interactive figure](https://github.com/CheickDiakite-yikes/recursive-hardware/raw/refs/heads/main/flagship/figure.html) · [Full-paper review](READER_REVIEW.md) · [Earlier objections](REVIEW.md)

A circuit helped a processor look for another circuit. That same search
finished sooner on a fixed processor built to handle any of the rules in
the experiment. Pages 3–6 give the paired experiment. Pages 12–28 and 41
ask a new question about the timing of a build. The mathematics starts
on page 29. It has its own assumptions and proofs.

**On review we found an unequal comparison inside the timer.** The
original custom program prepared lists of missing rules while reading.
In a [follow-up test](matched/README.md) both processors ran one shared
program with routines for their different outputs. They made the same
predictions. With each side's fastest tested routine, the custom circuit
read faster in all nine batches. Using 24 bits for the digit on both
made the programmable rival faster in all nine. The interactive schedule uses the original programs throughout.
Pages 17–21 cover the [separate integrated study](../journal/README.md)
with revised routines and 34 possible schedules. The two studies
have different finish lines and prices.

The paper links the original 14 reports on page 43. They share inputs,
methods and decisions. We treat them as a sequence of investigations.
Only Ring has the specific 96-pair result on the cover and in the opening.
The new work uses earlier data and fresh reading simulations. Nothing here has received independent peer
review or been measured on a physical board.

## Reproduce the paper

Run these from the repository root with Python 3.10 or later, Make and
Poppler's `pdftotext` and `pdfinfo`. The first command needs no network,
special hardware, Python packages or circuit tools.

```sh
make successor
make successor-paper REPORT_PY=python3
```

The second command additionally needs [ReportLab 4.4.10](https://pypi.org/project/reportlab/4.4.10/)
in the selected interpreter. It reads the checked records and draws the
paper, including the charts and the actual digit on page 9. The PDF uses
a fixed timestamp for the report date. For identical bytes use Python
3.12 with the same ReportLab build and fonts. To audit the live links
between pages, the local Git objects for the cited files and the text
margins, run `python3 -B -m flagship.navigation` in a full checkout
with pypdf and pdfplumber.

Open [figure.html](figure.html) locally. Start with Optical Digits and
layout 7. Select **Just before the lead changes**, then **At the change**.
The two processors exchange places between 863 and 864 extra batches
per gap. Uncheck **Equal work** to vary the three volumes independently.
The controls use the original price list. The test on page 41 deliberately
changes those prices.

Switch to the [single batch view](figure.html#batch). On Optical
Digits after choice 2, compare four bits with 24, then try storing the
digit separately. All three methods return the same 32 answers. Moving
the score changes which circuit finishes first. The control changes
one reading measurement at a time. It cannot reprice the search or bill
for a change of program.

To check changes to the interactive figure run
`python3 -B -m flagship.figure --write` and, optionally, with Chrome
and Playwright installed, `node flagship/figure.test.cjs`. No web server
or live images are required.

Open [the delivery experiment](delivery.html) to test pages 20–28.
To reproduce page 25, use **New drawings**, leave the three queues at 50,000, 100,000 and 100,000 and allow zero, one and two temporary returns in turn.
The best first action changes twice. Select **A close call** and add
33,400 nanoseconds to see where the cost tables stop agreeing.
Each row is the best time after waiting minus the best time after
building. Download the file before opening it in your browser.

Run `python3 -B -m flagship.delivery` to check the embedded data or add
`--write` to regenerate it. With Chrome and Playwright installed,
`node flagship/delivery.test.cjs` checks 11,520 displayed differences
against Python's direct enumeration, including ties and one-batch changes.

Open [the two-delay example](pause.html) for page 28. Change the usable
reading time and the extra cost per circuit change. The proof allows
every later delivery. Run `python3 -B -m flagship.pause` to check the
data and `node flagship/pause.test.cjs` for the browser test.

## What was recalculated

| Pages | Input and check |
|---|---|
| 1–8, 38, 40 | [Search records](search.py) reconstruct the 96 capped pairs and the 20,000-resample interval. [Evidence](evidence.py) checks the whole deadline curve and three placements per listed design. |
| 8–11, 39 | [Circuit records](circuits.py) check the small sets of effective designs, pixel masks, instruction timings, correctness counts and identical final builds. |
| 9–10, 39 | [Handwriting audit](handwriting.py) rebuilds the two sets of reference pictures from the UCI tables, checks all choices and tests the effect of excluding repeated binary grids. [Saved numbers](handwriting.json) |
| 12–15 | [Eight plans](schedules.py) splice measured launches only after validating inputs, choices, predictions, scores and markers. [Prices](schedules.json) include the three layout seeds, the empty-grid control and the fee cutoffs. |
| 16, 41 | [Service](service.py) compares all ten plans. [Coefficients](service.json) include each of the three gaps separately, two startup conditions, the repeat receipts and the counterexample. |
| 16, 40 | [Matched programs](matched/study.py) check 54 fresh simulator traces and answers. [Second check](matched/check.py) reads the compiled code, tests timing differences and corrupts six traces. [Reproduction](matched/README.md) |
| 17–21, 37 | [Scheduling](../journal/README.md) records 390 primary simulations and 40 timed builds. Run `make journal-audit` for the deeper trace, price and forecast checks. |
| 22–24 | [Temporary returns](../journal/RETURN.md) covers arbitrary later queues with zero, one or two returns. Run `make returns` for two calculations and deliberate challenges. |
| 25–28 | [New drawings and costs](../journal/windows/README.md) include 216 simulations, every price calculation, an overlap proof and failure cases. Run `make windows-traces`. |
| 31, 37 | [Second certificate calculation](certificate.py) rebuilds the words, charges, costs and finite spectral bound from the edge list for two sets of copy counts. |
| 32, 37 | [Stronger finite bounds](../bridge/CUT_BOUND.md) count walks and mismatches. Run `make cut-bound`. |
| 29–35 | [Printing](moves.py) enumerates the small example, checks paths, compares circuit counts and recomputes the decision intervals. It reads certificates from the larger studies. The full mathematical proofs are linked in the paper. |
| 36 | [Narrower rivals](../ring/tables/folded.csv) use the same searches. The added timing comparison on page 40 uses the [native benchmark](../ring/results/native.py). |
| 42–44 | [Registry](evidence.json) records input hashes, original PDFs and page counts. [PDF checks](check.py) read the printed numbers and test deliberate substitutions. |

For an intentional update of the derived files, in order, use
`python3 -B -m flagship.schedules --write`,
`python3 -B -m flagship.service --write`,
`python3 -B -m flagship.evidence --write` and
`python3 -B -m flagship.figure --write`. Review changes against the
earlier commit before rebuilding the PDF. A study with new input
requires a separate record. The ordinary commands check the saved files
without refreshing their expected values.

## Which schedule did we compare?

[The design note](PLAN.md) began at [0a02c00](https://github.com/CheickDiakite-yikes/recursive-hardware/commit/0a02c00).
The earlier single launches and the two original totals were already
known. [The follow-up](STRESS.md) was prompted by a reviewer. Both
comparisons are exploratory.

The first eight schedules use the original program. At the end of
each of rounds 1, 2 and 3 we either install all the rules chosen to date
or leave the circuit alone. A 2 in the table means that the first and
second rules are installed together after round two. Software supplies
the remaining rules. Every round restarts from the recorded inputs
even when the circuit stays. We required the same 128 predictions,
26 scores and four choices. Every plan pays for the same final build
and loads its memory. Each combination uses only one chip at a time.

In the original programs, preparing the list of missing rules is part
of the measured custom reading time. Repeating that entire interval
charges this work again even if a different implementation could
prepare it only once.

The ninth plan lets the original run continuously. It saves 34,164
ticks of restart work with no change to service intervals. The tenth
runs the program for the two-phase programmable processor, pays for
its checks and builds the final circuit once. It also pays for compiling
the final program. Starting cold, the other plans pay for that same
binary at the outset. A fresh build of the same program gives identical
bytes. Comparing page 11 with page 13 requires tracking which processor
does the waiting.

The times are projections. We use the actual marker offsets in
`edgepulse/evidence.zip` and `edgepulse/serial.zip`, a 25 MHz clock,
and the host receipts for generating, checking and building each circuit.
We checked the second startup using `edgepulse/terminal.zip`.
The program checks include placement seeds 7, 19 and 41. The simulator
cost is never added to estimated chip time. A complete cost model for
a particular installation would also need its transfer and queueing
delays, energy use and device downtime. No claim here covers all of these.

## Why testing every mix of extra work is possible

For a plan j let b_j be its time before any extra work, expressed in
equivalent 25 MHz ticks. Let s_ji be the ticks spent reading one extra
batch after choice i. Let x_i be the count of identical extra batches.
The model is linear because the drawings are already in memory, choices
stay fixed and no cost per batch changes.

```text
T_j(x) = b_j + s_j1 x_1 + s_j2 x_2 + s_j3 x_3
```

Call continuous waiting A, the programmable strategy B and any early plan E.
At the original prices B starts ahead of E and costs less for every
additional batch in every gap. Thus B beats E everywhere in the
nonnegative region. On the cold Optical example at seed 7, A starts
about 6.65 seconds ahead of B. For one batch in each gap, B recovers
192,591 ticks. Dividing the starting difference in ticks by that saving
and rounding up gives 864. This is a forecast under the assumed rates.

With the second startup receipt, B can start behind E. For every early
plan and layout we can still choose a number w between zero and one
such that both lines below hold.

```text
w = max_i (s_Ai - s_Ei) / (s_Ai - s_Bi)
b_E > (1 - w) b_A + w b_B
```

The denominator is positive in each gap. By the choice of w, every
coefficient in the weighted average is at most the corresponding
coefficient of E. Thus for **every** nonnegative x,

```text
min(T_A(x), T_B(x)) <= (1 - w) T_A(x) + w T_B(x) < T_E(x).
```

This covers 7 early plans × 3 histories × 3 layouts. No computer runs
a mixture. It is a way to bound the better of two complete plans.
It permits a different winner for different demand. It gives no
single strategy guaranteed to choose the winner before demand is known.

[The second checker](../tests/test_flagship.py) rereads markers and
fees and independently bounds how much of A's lead E could recover
while B is still slower. Both checks keep decimal receipts as rational
numbers for the comparisons. The clock ticks are exact within the
simulation. The physical time to build a circuit varies, so precision
in the arithmetic cannot remove uncertainty in the inputs.

## Credits and reuse

The handwriting inputs are derived from UCI [Optical Digits](../pulse/data/README.md)
by E. Alpaydin and C. Kaynak and [Semeion](../pulse/data/SEMEION.md)
by Tactile Srl, under [CC BY 4.0](../pulse/data/CC-BY-4.0.txt).
The links describe binarization, grouping and row selection.
[Pen Digits](../journal/inputs/README.md) by E. Alpaydin and F. Alimoglu
provides the first 128 timing paths and the later [1,152-drawing test](../journal/windows/PLAN.md) under the same license.
The [EPFL suite](https://github.com/lsils/benchmarks/tree/82d8cc6910419298e713a46644ed59fd3df53038)
has an MIT license. The [mapping record](../bridge/sources.json)
pins the inputs. See the [PicoRV32 source notice](../vendor/picorv32.v),
[Source Serif license](../edgepulse/fonts/LICENSE.md) and
[prior work](../research/prior_art.md). The project generated the paper
and figure with Codex. Gemini Neon Extra High reviewed successive drafts through Antigravity. Additional Codex
agents challenged the interpretation and the code for this edition. None of those
checks supplies independent peer review.
