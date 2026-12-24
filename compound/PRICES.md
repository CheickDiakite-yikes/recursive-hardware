# When does the faster processor pay for itself?

24 December 2026 UTC. Retrospective analysis of the [Ring archive](../ring/evidence/study.zip).
This comparison uses recorded host times and simulated processor ticks.
There was no board deployment.

In Ring a processor tries 256 possible rules, chooses one, then uses what
it learned to look for the next rule. One design installs a new circuit
for each chosen rule. Its rival has a single unit that can run any of
the 256 rules, including the candidates still under consideration. We
call that fixed unit the bank.

**The bank finished every recorded search sooner.** Whether that repays its
setup cost depends on what the customer needs. Someone buying only
answers can choose which processor to build. Someone ordering all the
specialized circuits has already paid for machines that can do the work.
This distinction changes the winner on the first pass.

## What did the two machines actually finish?

For each job the two machines ran the same program image on the same data.
Their ordered decisions about all 256 candidates and the final answers
matched. The fixed bank took fewer ticks on every pair, even those
recorded after a rejection. All figures below measure complete work
before any deadline is applied.

| Selection of jobs | Pairs | Staged ticks | Bank ticks |
|---|---:|---:|---:|
| All searches | 288 | 121,994,771 | 92,932,289 |
| Stop each stream after its first rejection, including the failed attempt | 283 | 117,586,823 | 89,455,043 |
| Searches in chains passing all three admissions | 264 | 108,576,634 | 82,647,507 |
| All separate follow-up tasks | 288 | 123,089,982 | 93,713,462 |
| Follow-ups after an eligible decision | 275 | 109,748,145 | 83,727,679 |
| Follow-ups in chains passing all three admissions | 264 | 104,940,760 | 80,093,108 |

The subsets overlap. Of 96 assigned chains, 88 passed three admissions.
Five failed at the second decision and three more at the third. The last
three (10018, 10020 and 10073) exceeded the hardware limit. We kept
their timings as diagnostics. Of 289 whole-core implementations 286 met
the [limits on every placement](../ring/protocol/confirmatory.md).
The bank used 2,398 of the allowed 2,400 logic cells, 509 registers,
16 memory blocks and no multipliers or arithmetic blocks. This is a
common upper limit. Actual use differs.

Admission tests the emitted specialist with its previous design as
the reference. Each decision has two validation jobs, separate from
the follow-up in the table. We applied this same decision to both search
devices because they emitted the same answer. The archive has no
corresponding bank timing for these validation jobs. No claim here
requires a new instruction to improve the bank itself. Applying the
original three search deadlines of 4 million, 500,000 and 700,000 ticks
gave 81 on-time, admitted chains for staging and 85 for the bank.
Both succeeded on 81 and both failed on 11. Any common deadlines
preserve this ordering because an earlier finish cannot turn a success
into a miss.

## Why repeating the work cannot erase the run-time gap

Let dᵢ be the staged ticks minus bank ticks for job i. Every dᵢ is
positive. At the common 25 MHz clock the time saved by the bank is
40 Σᵢ mᵢ dᵢ nanoseconds for any mix of mᵢ copies of those jobs. Every
nonempty mix therefore favors the bank in execution. This assumes
serial execution, the observed per-job costs, the same inputs to each
paired job and no shortcuts such as caching the answer. Repetition is
a price sensitivity calculation. It supplies no new experimental units.

* The closest search was the third in stream 10058, with 162,448
  versus 134,522 ticks. The closest follow-up was the third in 10012,
  with a gap of 50,286 ticks.
* If each bank operation alone cost extra ticks without changing the
  trace, the smallest break-even delays are 13,963/1,361 ticks for
  searches and 8,381/1,118 for follow-ups. Seven extra ticks per
  operation preserve every lead. Eight lose at least one follow-up.
  This is arithmetic on the traces. See the separate
  [delay experiment](../ring/protocol/latency.md) for the simulated checks.
* Even pairing each staged core's highest internal frequency estimate
  with the bank's lowest gives staged time divided by bank time above
  1.127 for searches and 1.195 for follow-ups. External pins were
  unconstrained. Those estimated frequencies are a sensitivity check.

## Which hardware must be built?

**Buy processors to return answers.** Assume the common admission
decisions are available, for example from this archive. Buy only the
hardware that executes the searches. Charge each needed design once
at its recorded serial build cost on the M4 Pro. Give staging its initial
processor and its final circuit free. Even then, to complete three searches
as recorded, staging must build the first and second additions. The bank
builds once for the entire family. The regular price includes generating
the circuit, proving its instruction, synthesis and three placements.

The table shows the smallest bank lead over the 88 complete chains,
taking one chain at a time from a cold start. Every row includes its
three searches at 25 MHz. Positive numbers favor the bank.

| What we charged | Closest stream | Bank lead in seconds |
|---|---:|---:|
| Regular price for each required processor | 10038 | 8.107665470 |
| Only six placement jobs for staging, entire hardware step for the bank | 10038 | 1.441654760 |
| Cheapest single placement per staged core, slowest single placement for the bank, standard preparation for each | 10050 | 3.189007759 |

For stream 10038 the first answer was 6, the second 126 and the third
200. Building the first two active designs cost at least 18.163254585 s
in the records. The bank cost at most 10.067482915 s. The three search
gaps sum to 297,345 ticks or 0.011893800 s. In the second row we lower
the staged bill to 14.813411294 s and raise the bank's to 13.383650334 s
by including even the simulator build and step overhead. The single
placement row relaxes the original three-placement requirement for
both sides. Its extremes refer to build time, independent of the clock
estimate check above.

For multiple chains, count each distinct implementation once. The
88 chains require 175 distinct first and second additions costing at
least 1,708.477529483 s in total. A complete chain already needs two
of these designs, so the cold-start sign persists for any nonempty
subset of complete chains and additional repetitions of their jobs.
This argument does not cover buying just one addition or reusing
specialists that were paid for elsewhere.

**Deliver or validate the very same circuits on both sides.** The
comparison changes if both teams must produce and test all the specialist
hardware. For the 88 admitted chains this includes 264 distinct designs
counting the initial processor, with at least 2,591.437079309 s in
recorded builds. The two validation tasks per decision took 337,935,012
ticks summed across parent and child executions. Count those identical
bills on both sides and cancel them. Staging can use the existing machines.
Only the bank now needs an additional build. This also describes the
more extreme gift of free specialist hardware against a cold bank.

| One pass over | Bank execution saving per pass | First pass count where the bank leads overall |
|---|---:|---:|
| Three searches in each of the 88 complete chains | 1.03716508 s | 10 |
| Same, with the three follow-ups per chain | 2.03107116 s | 5 |
| All 96 streams through first rejection or completion | 1.12527120 s | 9 |
| Same, with all eligible follow-ups | 2.16608984 s | 5 |

The first row gives staging a first-pass lead of about **9.03 s**.
The setup credit alone explains that lead. Each additional pass takes
1.03716508 s away from it. For one individual chain, the crossing ranges
from 362 to 1,271 passes of its three searches. Each threshold is the
first integer n with n × execution saving strictly greater than the
one-time price of the bank. The 96-stream calculation counts the work
of every failed attempt, stops later searches and cancels 283 common
designs and 374,117,844 validation ticks. The original
[deployment comparison](../ring/results/metrics.md) instead compared
one purchased addition to existing software.

## What remains outside the bill

This is a serial model. The processor starts each timed job at the
same marker on both paths. Firmware and test preparation, reference
checks and common qualification cancel only where identical. Experimental
simulation wall time is separate from the target's projected execution
time. Hardware loading, configuration transfers, decision handoff,
energy, engineering effort, overlaps and actual board timings were
not measured. The archival tool times are observations on one host.
The displayed precision makes the arithmetic checkable. It does not
estimate the reproducibility of those times.

For any specified schedule let D be charged staged setup minus bank setup
in nanoseconds. Let U be all omitted bank costs minus omitted staged costs
in the same units. The bank leads exactly when

    D + 40 Σᵢ mᵢ dᵢ > U.

For example the most adverse three-placement row still favors the bank
if its unpriced extra costs are below 1.441654760 s on that single
pass. Larger unknown costs require new evidence. A feasible fixed rival
suffices to defeat a claim of beating **every** fixed machine on a given
bill. A lead over this one rival on another bill cannot establish that
claim. Neither comparison establishes a general limit on self-improvement.

## Reproduce

From the repository root with Python 3.10 or newer, no builds or downloads:

```sh
python3 -B -m compound.prices
python3 -B -m unittest discover -s tests -p test_compound_prices.py -v
```

[prices.py](prices.py) checks the archive digest, every core receipt,
proof success, placement, timing record and shared admission, then
compares the result with [prices.json](prices.json). It compares all
256 decisions and the emitted answer on each pair against the archived
oracle. Use `make ring-audit` for the separate recomputation of the
oracle itself. The price checker stores exact fractions, rounds each
staged subtotal down and each bank subtotal up to whole nanoseconds
for the lead bounds, and checks both sides of each integer crossing.
Minima in the data file give the value, stream and zero-based stage.
Use `python3 -B -m compound.prices --write` to regenerate the data file.
The tests alter a score while preserving its winner, force a rejected
design back into eligibility, remove a placement and break timing and
price inequalities.
