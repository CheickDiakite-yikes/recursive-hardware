# The same drawings, a different winner

**A change in the program reversed the speed ranking in every measured gap.**
In the second Optical Digits gap the original wired program took 38,023
clock ticks to read 32 drawings. The programmable processor took 21,799.
We gave both processors one new program with three ways to record a score.
Keeping the quickest method on each side, the wired processor took 17,509
ticks and the programmable one took 18,678. All predictions stayed the same.

This exploratory test concerns the service rates on page 15. The old
inequalities still hold at the original rates. This new test leaves open
the cost of running a full schedule with revised software. The processor
has to do more than read drawings, and switching to this program would
also take time.

## Exactly what changed

We reused the simulated processors, selected rules and resident drawings
from [Pulse II](../../edgepulse/README.md). In each gap the wired processor
already has **every** layer chosen up to that point. The programmable
processor receives the identical setting. We studied the three gaps
after choices 1, 2 and 3. Each job uses that gap's own batch of 32 images.
Only the control has empty images and templates.

The original [wired program](../../edgepulse/guest.c) prepares a list of
missing rules inside the measured interval. It processes one digit template
per loop iteration. The [programmable program](../../edgepulse/race.c)
has separate instructions for each of the ten comparisons. The new
program gives both processors ten separate comparison sites. It derives
from [the final-use experiment](../../edgepulse/service.c) by changing
the batch size from 128 to 32. One binary contains a routine per method
and port. The two processors get identical 32 KiB images for each pair.
Both use the same mode-selection interface after saving state. Each saves
and restores **its own** machine state.

| Batch | Original wired | Original programmable | Fastest wired | Fastest programmable | Ticks saved by wired |
|---|---:|---:|---:|---:|---:|
| Optical 1 | 38,028 | 21,794 | 17,520 | 18,673 | 1,153 |
| Optical 2 | 38,023 | 21,799 | 17,509 | 18,678 | 1,169 |
| Optical 3 | 38,027 | 21,801 | 17,507 | 18,680 | 1,173 |
| Semeion 1 | 38,048 | 21,808 | 17,482 | 18,687 | 1,205 |
| Semeion 2 | 38,028 | 21,808 | 17,483 | 18,687 | 1,204 |
| Semeion 3 | 38,017 | 21,805 | 17,488 | 18,684 | 1,196 |
| Empty 1 | 38,107 | 21,871 | 17,530 | 18,750 | 1,220 |
| Empty 2 | 38,105 | 21,871 | 17,530 | 18,750 | 1,220 |
| Empty 3 | 38,089 | 21,871 | 17,530 | 18,750 | 1,220 |

The fastest tested methods were always direct for wired and pack24 for
programmable. Selection is retrospective. The projected gain spans 46.12
to 48.80 microseconds at 25 MHz. These are repeated observations within
three known histories. Optimizing a richer program could change the result.

## Why the winner can change

The digits run from 0 through 9, so four bits can hold a digit. We can put
the digit in the bottom four bits and the score above it. We could also
leave 24 bits below the score. With either representation the smallest
number wins, and the lower digit breaks ties. A third method keeps the
winning digit separate. Below, each row compares the **same** method on
the two processors. The time differences match exactly across all nine
batches, even on empty grids.

| Method | Programmable minus wired ticks | Faster |
|---|---:|---|
| Score above 4 bits (pack4) | +2,884 | Wired |
| Score above 24 bits (pack24) | −1,596 | Programmable |
| Keep digit separate (direct) | +1,604 | Wired |

The wired circuit returns a score in its lowest bits. The programmable
circuit returns it in the highest byte and fills the remaining bits with
other counts. Changing from 4 to 24 shifts each wired score 20 bits
farther, adding five steps per comparison on this
[processor](../../vendor/picorv32.v) with four-bit shift steps. That
costs 1,600 ticks across 320 comparisons. On the programmable processor
the score is already in place for pack24. A mask keeps the score.
Pack4 also requires a 20-bit right shift. Dropping that shift saves
2,880 ticks. The change in relative time is **4,480 ticks**.

The [follow-up check](check.py) reads the compiled shifts and masks and
tests the timing explanation at every recorded comparison and prediction.
Relative to the start marker, the programmable processor finishes comparison
number j later by exactly 5 + (j − 1)d ticks, counting from j = 1. It delivers
prediction i later by 4 + 10id ticks, counting from i = 1. Values of d are
9 for pack4, −5 for pack24 and 5 for direct. Negative means earlier. These
identities describe the recorded traces. Different builds and other inputs
need their own checks.

## Cost boundary and evidence

We count simulated time from marker 3 to marker 8, including prediction
stores. The program retains the original marker payload 4 in every gap.
Each batch retires 320 service calls. Wired waits zero times, programmable
320 times. The programmable installation and three verification reads take
146 additional ticks. The harness also charges 8,193 ticks for RAM loading,
60 for boot and further ticks for dispatch and completion. The totals
outside the interval, **including** installation when applicable, are
8,403 ticks for the fastest wired method and 8,562 for the fastest
programmable method. These harness costs apply once per launch.

No search, program transition, circuit build, physical I/O, energy or
reconfiguration cost enters the service comparison. We did not run a
device through a sequence of long service intervals. We cannot use these
timings as a drop-in replacement for the original schedule totals. Some
schedules also lack a chosen layer and would still need to compute it.

The [plan](PLAN.md) predates the new measurement. Its SHA-256 is
`a57aa88cc9edf1869ffacd1baa6bf333051bfd528ae391bfe444f8f9acfa909c`.
We ran an Optical gap 1 pilot, then measured all nine gaps. The
[archive](traces.zip) contains the 7,113-byte RV32I binary, generated
source, commands, hashes, 54 transcripts and 54 checkpoints. Every
transcript includes a duplicate control. The measured run used 56 child
commands, 0.88 summed child seconds with warmed tools and a largest
reported child of 60,407,808 bytes. The pilot warmed the compiler cache.
No new hardware was synthesized. Repeating on the existing second set of
local processor builds matched the binary, 54 checkpoints and 54
transcripts byte for byte on the same host.

[Replay](study.py) checks the two original archives for the same inputs,
chosen prefixes and predictions. The new binary receives no labels. We
check all operands, results, waits, instruction locations, prediction stores
and duplicate traces against the compiled program, the [oracle](../../edgepulse/oracle.py)
and the expected counts. Six negative controls corrupt a probe, operand,
result, wait count, prediction and duplicate. The first five edits affect
both duplicates equally.

## Reproduce

From the repository root use Python 3.10 or later. Both checks run offline.

```sh
python3 -B -m flagship.matched.study
python3 -B -m flagship.matched.check
```

[All measured numbers](results.json) use wired then programmable order.
The archive SHA-256 is
`4b823fcfe2e142e0d7466bc08e16eaa21889df5b23c57775295ddcba214d69ae`.

To rerun simulation, use the [Pulse II toolchain](../../edgepulse/README.md)
and the corresponding processor builds. With the original executable
directories still present, use a fresh destination.

```sh
. tools/env.sh
python3 -B -m flagship.matched.study --run runs/review28/matched/new
```

On a clean checkout, regenerate the base artifacts once and point to their
own manifests. Executable hashes can change with the local build.

```sh
make edgepulse-rebuild TAG=matched
. tools/env.sh
python3 -B -m flagship.matched.study --run runs/review28/matched/rebuilt \
  --wired-root runs/edge-rebuild-matched/boards \
  --primary runs/edge-rebuild-matched/edge-out/evidence.zip \
  --serial-root runs/edge-rebuild-matched/serial \
  --serial runs/edge-rebuild-matched/serial/serial.zip
```

The source drawings come from UCI [Optical Digits](../../pulse/data/README.md)
by E. Alpaydin and C. Kaynak and [Semeion](../../pulse/data/SEMEION.md) by
Tactile Srl, transformed to binary grids as documented in the linked source
notes and licensed under [CC BY 4.0](../../pulse/data/CC-BY-4.0.txt).
