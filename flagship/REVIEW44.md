# What survives a change in the rules?

[44-page paper](../output/pdf/successor-full.pdf) · [Two delays](pause.html) ·
[Delivery experiment](delivery.html) · [Old edition](REVIEW40.md) ·
[Evidence ledger](../paper/claims.csv)

23 December 2026 UTC. Technical report. We have no external replication,
human comprehension study, physical measurements or peer review.

## A skeptical reading

**Can the processor use its own work?** In a saved simulation the earlier
circuit shortened the next search. Counting failures at the deadline,
the average time saved was 9.64% of the allowance. That is a different
question from how many more searches finished successfully. Two of 96
pairs changed from a miss to a success. A programmable processor that
could run every rule succeeded 88 times, against 84 with the circuit
and 82 with software. The 88 three-stage sequences in the later test
share only 85 members with those 88 successes. Pages 4–6 and 40.

**Could a more generous comparison rescue repeated redesign?** A narrower
programmable implementation used 2,178 of the 2,400 cells and still won
all 264 searches in the selected sequences. This is a post hoc test on
the same searches. Running the search in warmed C on the Mac also took
far less time than the target projection. That comparison excludes input
and output. It uses the ring tasks only. Neither result settles what
would happen if useful rules could no longer fit together. Pages 36–40.

**Why test handwriting that failed the accuracy check?** The failure
remains visible on pages 9–10, 17, 26 and 39. The new question is about
the cost of a given job. We keep its decisions fixed, including wrong
ones. The new drawings have no labels. They can change the time spent
reading. They supply no evidence of better recognition.

**Why should a reader care about an allowance that may never exist on
a device?** A designer who values one temporary switch from its effect
on the best first choice can miss what two will do together. With the
same work the best first choice changed twice, while total time only
fell. The specific prediction held in all 120 related calculations at
the recorded prices. Charging against a cap on *all* changes removed
one reversal. And at different prices some drawing sets lost the first
reversal. These are boundaries on the conclusion. The double reversal
alone is ordinary constrained optimization. See [related work](../research/prior_art.md)
and pages 22–28.

**What does the calculation add?** For the cost structure checked here
we can say how much will be lost in the worst later delivery without
trying every size of delivery. The [joint proof](../journal/windows/JOINT.md)
covers a continuous range of extra charges and every usable first window.
One explicit future attains the bound. With new drawing set 10, Optical
lessons and price list 3, a 5% pause leaves 368.955410 ms. The early
builder pays for two more circuit changes. With 200 ms added to each,
waiting can win by 31.044590 ms. The example was chosen after inspection.
The job on page 25 has different deliveries. The pauses and extra charges
are hypothetical. The proof does not identify a gain on a real board.

## What changed in review

We used Gemini Neon Extra High through Antigravity. It examined the
40-page draft, separately challenged the calculations and read the first
44-page version at `56f6845`. Its criticisms prompted tests of uniform
charges, reversed prices, the exact limits of the witness and both delays
together. We checked the objections ourselves. For instance, reducing
only the final build to five seconds preserved the later delivery that
attains the symmetric cost bound on all 20 earlier tables. At one second
it failed on 16. In those cases the bound alone does not locate the tie.
The half-nanosecond test checks a perturbed cost. See the
[checks](../tests/test_windows.py) and [failures](../journal/windows/pressure.json).

Codex agents also challenged the accounting, tested the window argument
and examined the continuous price ranges. The [partial-window calculation](../journal/windows/PARTIAL.md)
allows asymmetric windows. In the test where increasing the last window
from 10% to 12% allowed waiting to win, reading continued throughout the
first two builds. Those percentages do not apply to all three together.

We revised pages 23, 25, 27 and 28 after the last Gemini read. We
explained why the early builder skips the second build without a return,
reported the second price failure, and added the joint calculation.
Page 32 distinguishes the stages of the printing proof. We count 160
selected points for the 1,115 lower bound and 136 for the 900 bound.
That separate result concerns one trade at a time in a full box.

## What someone else can check

The [test plan](../journal/windows/PLAN.md) was committed at `2b79604`
before timing the next drawings. The earlier pattern was already known.
We ran `python3 -B -m journal.windows.study --run tmp/review41/measure`
on an Apple M4 Pro with 24 GiB. The 216 launches took 47.698 summed
host seconds. The [compressed traces](../journal/windows/traces.zip)
preserve the short runs. We priced longer queues with repeated resident
batches. No physical switching, streaming input or live state transfer
was measured. The additional price, overlap and combined tests are
exploratory. No fresh processor search sample was collected.

| Check | Record |
|---|---|
| Previous 14 studies and two papers | [Earlier 16-report replay](replay-40.json). The 14 original PDFs did not change. |
| Integrated study and first 44-page draft | [Clean export of 56f6845](replay-44-first.json), including the deeper journal audit. |
| Final paper and new simulator records | [Clean export of 8d275c1](replay-44.json). The rebuilt PDF matched byte for byte. The replay of 216 launches used the compressed records. |
| Printed claims and links | 362 phrase checks with deliberate deletions, 44 bookmarks, 197 internal links, 148 web links, 101 distinct files at pinned Git revisions. We checked local Git targets and link structure. External availability can change. |
| Tests | 322 repository tests passed at 8d275c1. The two offline figures matched Python for 11,520 differences and 505 margins. Four browser widths were checked. |
| Reading kit | At c99acc9 the kit checked 65 file hashes and ran 25 tests without installed packages. A changed record stopped verification. The kit excludes raw traces and historical builds. |

Run from the repository with Python 3.10 or later. Set REPORT_PY to
an interpreter with ReportLab 4.4.10. The release used Python 3.12.16
to render, Python 3.14.6 for the analysis, and Poppler to read the PDF.
Choose unused output directories.

```sh
. tools/env.sh
make test
make successor windows-traces journal-audit
REPORT_PY=python3 python3 -B tools/replay_reports.py tmp/repeat44 --only successor-full --rebuild-full
python3 -B -m tools.reading_kit tmp/read44.zip --revision c99acc9
```

The full paper has SHA-256
`1a20ebe0675cd397c6a77287c6d527b84980daace9c4ca9192eb65723a7f4e08`.
The distributed kit has SHA-256
`e2709d5f9a2878dfac2e73cdb6bd2392418a5f4f1d4adc57ac92e489d2ad498e`.
Compression library versions can affect ZIP bytes. Use the per-file
inventory to locate any differences.

## Verdict

The report supports a bounded causal result and exact conditional
predictions. It fails the stronger claim of compounding after costs.
For a systems claim the missing experiment is a physical controller
that measures uninterrupted service, pause time, state transfer, the
first correct output and every change on both designs. For a recursive
claim the task must also pass the quality gate and beat a well tuned
fixed design across successive searches on fresh lineages. No reviewer
has certified either claim.
