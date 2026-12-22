# What changed when we made the workload programmable?

The original search program accepts at most three repetitions and uses
one count throughout a launch. A [later version](../UNEQUAL.md) accepts
different counts in each round. Its starting costs moved enough to matter
near a projected break-even point. We repeated the experiment with that
version on both [Pen Digits input histories](../inputs/README.md).

We reused the exact 10,597-byte program from the earlier unequal-count
test. We verified its compiler receipts and source and charged no new
compilation to this test. For a schedule that includes building this
firmware, the saved compilation and conversion took 0.47045970789622515
host seconds. The simulations use the same 32 KiB memory model, checkpoint procedure,
restored controls and hardware identities as the [first study](../device/).
Each new launch saves its own state. Setup, including 8,193 RAM loading
ticks, is in the tick totals.

## The cost of one more batch held steady

Each of the 34 schedules changed its starting cost on both histories.
On Optical the change ranged from −3,407 to +220 ticks. On Semeion it
ranged from −3,415 to +220. The earlier rates predicted the extra cost
exactly in all 272 comparisons after substituting the measured base.
So the earlier slopes survived this check. A projected threshold still
needs its own calculation with the revised starting costs.

| Reader and schedule | Change in base | New base | Earlier work | Later work |
|---|---:|---:|---:|---:|
| Optical 0000 | +181 | 4,687,834 | 13,187,159 | 14,624,387 |
| Optical PPPP | −3,407 | 1,096,244 | 4,416,042 | 4,084,056 |
| Optical 0022 | +194 | 4,397,442 | 10,316,570 | 9,863,354 |
| Optical 0123 | +220 | 4,239,862 | 7,348,230 | 7,035,552 |
| Semeion 0000 | +181 | 4,687,093 | 13,186,122 | 14,622,462 |
| Semeion PPPP | −3,415 | 1,080,825 | 4,405,641 | 4,070,457 |
| Semeion 0022 | +194 | 4,396,707 | 10,315,539 | 9,861,435 |
| Semeion 0123 | +220 | 4,239,120 | 7,347,192 | 7,033,626 |

All entries are simulated ticks. A digit in a schedule tells how many
earlier choices were wired into that round's circuit. P uses the
programmable circuit. The two longer jobs have different total work.
Compare schedules down a column within the same history.

## What we ran

Every job reads one batch of 32 first. After each choice it reads one
resident batch plus the specified extras. Each repeat reuses the same
images. The four decision sets and all labels for choosing new rules stay
unchanged. [The plan](PLAN.md) fixed these five jobs after the prior
four-schedule results were known.

| Extra batches after decisions 1, 2 and 3 | Purpose |
|---|---|
| 0, 0, 0 | Measure this program's starting cost |
| 1, 1, 1 | Measure the cost of one extra batch |
| 2, 2, 2 | Check the second increment |
| 103, 59, 17 | Concentrate work earlier |
| 13, 47, 101 | Concentrate work later |

For each job we ran all 26 individual or continuous segments in both
histories. A segment ends at program exit. When a schedule changes
processors we add the complete tick totals of its corresponding segments.
We did not simulate the physical transfer or a live switch. There are
260 launches and 34 schedules in each of two histories. Many schedules
reuse the same launches. We compared four increases over the base on
each schedule and history, giving 272 comparisons. Repetition counts
are independent inputs to the firmware. The measurements cannot establish
linearity for every possible count, and no 100,000-batch job was run.

## Evidence

The [results](results.json) record each history under `cases`, with
`segments` holding tick counts in the order of the five jobs. The keys
follow the [original naming scheme](../device/README.md).
`slopes` holds the single-gap rates of this program. For each schedule,
`paths` reports the five assembled tick totals in `measured` and the
difference between its new and old short jobs in `base_change`.
`increment_errors` subtracts the new base and the extra work predicted
with the old rates. `new_errors` repeats that check using this binary's
rates. Each extra job is compared with the base, never with a different
job or a different schedule. A positive error means the extra work
took longer than predicted. These are tick comparisons only. They contain
no circuit build, file transfer or application-level prices.

[The archive](traces.zip) keeps the firmware, compiler receipts, input
hashes, checkpoint bytes and lossless records of both restored arms.
[Replay](replay.py) verifies every original stdout digest before checking
predictions, ordered scores, decisions, instruction operands, results,
waits and terminal counts against the existing oracle. It explicitly
checks the four per-round counts in memory. An [independent audit](check.py)
reads raw timing markers and RAM again without the replay code. It finds
the 34 schedules by cutting the round sequence into launches, checks
the integer totals and rejects a swapped count and a missing start marker.
The sums under `combined` cover overlapping work, counting one copy of
each identical pair. They describe the experiment rather than a deployment.

All 260 simulations finished within their limits. The longest restored
arm took 14,624,387 ticks including load. The host simulator processes
used 161.34 summed wall seconds on one Mac, with at most 2,605,056
resident bytes observed for a simulator child. That memory figure
excludes the Python checker. The local scratch tree used about 305 MiB,
including the archive. The public archive is 9,441,003 bytes.
A temporary per-run image is reconstructed from the firmware, counts and
earlier inputs and checked against its digest and the saved state. The
archive keeps the original command receipts. Their temporary paths
need not exist for replay.

From the repository root, both offline checks need Python 3.10 or later.

```sh
python3 -B -m journal.longer.study
python3 -B -m journal.longer.check
```

To run new simulations with the original executable hashes, use the
matching original Mac simulator trees under `runs/edge-v1` and
`runs/edge-complete`. Use a fresh directory for a new measurement.
A clean rebuild would need its own simulator manifest. The published
replay needs no simulators. The first command resumes completed segments.
Each invocation of the simulator has a 60-second wall limit and each
restored arm has a 30-million-tick limit.

```sh
root=journal/longer/.scratch/main
python3 -B -m journal.longer.study --run "$root"
python3 -B -m journal.longer.replay "$root" --pack
python3 -B -m journal.longer.check "$root"
```

Grids came from [UCI Optical Digits](../../pulse/data/README.md),
[Semeion](../../pulse/data/SEMEION.md) and [Pen Digits](../inputs/README.md),
converted as documented under [CC BY 4.0](../../pulse/data/CC-BY-4.0.txt).
