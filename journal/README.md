# When is a faster circuit worth the wait?

[Read the 13-page article](../output/pdf/when.pdf) · [Eight vector figures and captions](../output/journal/figures.zip) · [Arithmetic supplement](../output/journal/evidence.zip) · [Review and limitations](REVIEW.md) · [Highlights](highlights.txt)

**Follow-up in the full paper.** [Pages 22–24](../output/pdf/successor-full.pdf)
extend the article's two examples to arbitrary future deliveries.
The [proof, limits and failed check](RETURN.md) distinguish one temporary
return for the entire job from one during each build.
Run `make returns` or open the [offline experiment](../flagship/delivery.html).
The article and its supplement retain the original scope.

A machine that reads handwritten digits can also test a new rule for
reading them. Every rule it accepts becomes part of the next test.
Building a circuit for a rule saved about 2.67 milliseconds on that next
search. Making the circuit file took seconds on a laptop. Could enough
reading in between pay the difference?

**A reason to wait even when there is plenty to do.** Start with the
programmable processor and give it 50,000 extra batches now and another
100,000 later. If the next stack comes soon, keep the programmable
processor. It will be ready to use the second rule as soon as it is known,
while the next circuit is being made. If the stack comes one decision
later, build the first circuit now. There is time to return to the
programmable one before the busy period. Figure 7 on page 10 shows the
two schedules.

This example requires a processor that keeps reading during a build and
can change its wiring only once between decisions. A second change to
restore the flexible machine removes the conflict at the recorded prices.
The result survives equal build prices. A separate example on page 9
depends on a large difference in those prices.
[Price controls](MECHANISM.md) · [What the designer knows](lookahead/README.md)

**What actually ran.** We measured 40 full circuit builds on an Apple
M4 Pro. We simulated PicoRV32 processors. The largest new schedule tests
added 103, 59 and 17 batches or 13, 47 and 101 batches. The two long jobs
above and the overlapping work are mathematical projections. Neither
firmware implements the overlap controller. We did not measure a board.
The handwriting experiment failed its accuracy requirement. We found
no accumulating advantage over a strong programmable design.

## Reproduce the paper

From the repository root use Python 3.10 or later, Make and Poppler
(`pdftotext` and `pdfinfo`). No download or FPGA tool is needed for replay.
A standalone arithmetic check also runs with only Python after extracting
[the small archive](../output/journal/evidence.zip) and running
`python3 -B check.py` in its directory. The two-job proof on page 10
additionally needs [the repository checker](mechanism.py).

```sh
make journal
make journal-audit
make journal-paper REPORT_PY=python3
make journal-figures REPORT_PY=python3
```

* `journal` reconstructs prices for all 34 plans, independently checks
  340 cold bills and 40 integer envelopes, checks the overlap and price
  proofs, tries damaged data, and checks the PDF. The primary results use
  five shuffled groups of eight prices from one host. They share the same
  two sets of design decisions.
* `journal-audit` includes that check, then reads the recorded build
  receipts, checks all archived execution traces and runs negative
  controls. This replays saved measurements. A fresh hardware build
  requires the [circuit tools](prices/README.md) and will have new timings.
* `journal-paper` needs ReportLab (tested with 4.4.10) for `REPORT_PY`.
  It rebuilds the PDF and evidence archive. `journal-figures` writes the
  individual vector files. The Source Serif fonts and license are under
  [edgepulse/fonts](../edgepulse/fonts).
* The private Word export uses python-docx, ReportLab and Poppler.
  Run `python3 -B -m journal.editable --author "Your verified byline"` with
  the same ReportLab version after building the PDF. The generator is
  tailored to this single-author study and the author's disclosures.
  The named copy is ignored by Git.

## Where to check each result

| Article | Evidence and code |
|---|---|
| 1–3. Task, input selection, comparisons | [Plan](PLAN.md), [UCI trajectories](inputs/README.md), [score routine](device/kernel.c), [accuracy](../flagship/handwriting.json), [layouts](layout.md) |
| 4–5. Measured and projected times | [390 launches](device/README.md), [40 builds](prices/README.md), [bills](comparison.json), [second implementation](crosscheck.py), [64-launch pilot](UNEQUAL.md), [260 more launches](longer/README.md) |
| 6–8. Identical totals and different decisions | [Plan for totals](VOLUME.md), [interval proof](intervals.py), [starting-device proof](supplement/README.md), [regret](decision.py), [timing overlap](overlap.py), [fresh inputs](diverse/README.md), [older wiring](stale/README.md) |
| 9–10. Which results need a price difference | [Sufficient conditions](robust.py), [proof details](supplement/README.md), [same present queue](lookahead/README.md), [independent price test](MECHANISM.md) |
| 11. Earlier answer from a shared checkpoint | [Full deadline sweep and rejected first attempt](deadline/README.md) |
| 12–13. Scope and precedent | [Claims](../paper/claims.csv), [prior work](../research/prior_art.md), [review](REVIEW.md) |

The paper extends a [28-page overview](../output/pdf/successor.pdf).
The overview's earlier comparison of eight schedules uses different
programs and prices. Its separate search experiments have their own
quality tests and do not add observations here.

## What was decided when

The original handwriting decisions and earlier timing problems were
known. [The full-job plan](PLAN.md) and the input, device and build
procedures preceded the new integrated timing runs. These were local
records. We made no public preregistration. Extra batches, missing-rule
checks, unequal counts, arrival allocations, choice under uncertainty,
the separate deadline fork and the build-overlap and price analyses are
exploratory. We kept the original prices and repetition limit in the main
calculation. The alternative program has separate measurements. A detected
error in the first deadline bypass invalidated that entire attempt. A
decoder size limit affected offline replay of two pilot traces. Both
events, fixes and checks are documented in the linked studies.

The training sources and transformed UCI inputs are credited in
[Optical Digits](../pulse/data/README.md), [Semeion](../pulse/data/SEMEION.md)
and [Pen Digits](inputs/README.md). The [QiMeng fixture](../fixtures/qimeng-bit88/README.md)
belongs to an earlier reproduction. The present hardware uses PicoRV32.
The QiMeng authors did not participate in this study.
