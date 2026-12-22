# Internal review of Pulse II

**Recommendation.** Lead with the cost of rebuilding and the difference
between checking a requested setting and identifying an unknown one.
The evidence does not establish paid recursive improvement. This is an
internal code and evidence review by an automated contributor to the
fixed-processor implementation. Independent replication remains open.

## What survived scrutiny

I replayed `python3 -B -m edgepulse.report`. The four archives agree on
the selected layers. At the common 25 MHz clock, four successive rebuilds
cost 87.20 seconds on Optical and 51.83 on Semeion after startup. The
later fixed processor with three verification reads takes 44.33 and
43.71 milliseconds for the corresponding histories. These totals combine
recorded host work with projected target time. No board was timed.

The strongest check gives the rebuild every step for free except the
four seed-7 bitstream packing jobs. Those jobs alone took 1.12 and
0.99 seconds. This rules out repayment **under this serial schedule**.
Prebuilt images, overlapping work or a different configuration mechanism
would require another comparison. The final G4 service is outside this
four-window bill.

## What the measurements cannot identify

* One extra wired layer saves exactly 76,800 search cycles at each of
  three transitions, even on blank images. A change in firmware cuts
  that margin to 49,920. These observations fit the removal of repeated
  instructions. The same choices arrive sooner. A race to discover a
  better successor by a common deadline remains untested.
* The faster fixed design came after the primary test. The comparison
  changes hardware, firmware and installation checks together. On Optical
  the four-read program costs 545 more cycles than the three-read program.
  Only 440 of those fall inside the four installation intervals. A causal
  price per read needs matched binaries and timed boundaries.
* The final Optical classifier corrects 44 baseline mistakes and introduces
  42. It loses one answer on validation and fourteen on Semeion. Two
  previously studied histories and three placement seeds cannot establish
  generalization. The pooled selector sees future design windows.

## What one read means

For requested mask M of size k and installed mask A of size r, the score
on `a = 0xff00 | M`, `b = 1` is
`(k+9)(r+1) − 2|A ∩ M|`. I checked all 65,536 pairs. The byte never
exceeds 137 and equals `k² + 8k + 9` exactly when A equals M. Three
replies tolerate one arbitrary bad byte by majority on equality. The
setting must stay fixed. A persistent bad read can defeat repetition.

Recovering an unknown setting among all 256 takes two clean reads or
four with one substitution. A known cardinality can narrow that problem.
The guest checks equality even in the four-read run. The recovery decoder
is in Python. Each serial read spans two hardware phases. The timed logs
contain correct replies, so they measure checking overhead. Fault injection
through the full processor would strengthen the reliability evidence.

**Follow-up.** The [guest fault experiment](fault.py) subsequently
substituted a wrong high byte after an authentic instruction return.
The checker decided correctly in all 1,536 one-error trials. Two wrong
replies caused 256 false accepts and 256 false rejects. Neither this
exercise nor the simulator tests injects defects in a physical circuit.

## Archive checks

I substituted an all-zero checkpoint and a negative generation duration
in memory. The original downstream checks accepted both. The revised
checks reject both, and all 57 primary checkpoints contain the expected
non-stack RAM. Matching bytes and checksums cannot authenticate execution
or establish equivalence of every routed circuit.

## Review of the illustrated report and timing evidence

A review prompted by [Wilson's Seiba](../research/prior_art.md#the-case-for-waiting-to-build)
removed any suggestion that programmable development followed by one
specialized build is itself the contribution. The primary result is
the comparison under a common schedule, including the exact final
configuration and the earlier outputs. The fact that adding the same
later work to two totals preserves their difference is elementary.

* The zero-input control kept the labels. Each label was zero. A perfect
  tie on 128 examples tests the timing interpretation. It tells us
  nothing about reading handwriting.
* In the [instruction records](ticks.json), the same 60-tick or 39-tick
  saving is already present at the first unused pattern of each comparison.
  A test changes one timestamp while preserving the total. The new
  checker rejects it. The aligned calls are nested within two observed
  handwriting histories and a control. Counting calls as trials would
  overstate precision.
* The accuracy table is easier to misread than the raw predictions.
  On Optical, 44 changes fixed mistakes, 42 created mistakes and 40
  changed one wrong answer to another. We selected the first drawing in
  file order in each category for the illustration. A correct score of
  1,397 still falls short of a consistent benefit across the checks.
* Waiting beats rebuilding repeatedly here. A different comparison asks
  whether one custom build beats staying programmable. The projection
  reuses one batch and selects the best of three programs on each side
  after inspection. Another program reverses which is faster. A lab
  testing a practical claim needs fresh work arriving over time, an
  independently chosen program, actual programming costs and independent
  replication.

Codex subagents checked arguments, examples and readability. Gemini Neon
Extra High reviewed earlier drafts and challenged the contribution against
the overlay precedent. These are internal automated reviews. We have yet
to observe how readers outside the project understand the paper.
