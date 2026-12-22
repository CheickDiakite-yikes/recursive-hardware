# The same program reads and designs

The machine that reads a batch faster can still spend more time on the
whole job. Take the Optical model and the new [pen drawings](../inputs/).
Between decisions one and two a circuit with the first rule wired in
needed 17,369 simulated ticks for another 32 drawings. The programmable
circuit took 18,547. Yet the programmable machine finished all four
rounds in just 1,099,651 ticks with one batch per round. The initial
wired machine, kept unchanged throughout, needed 4,687,653 ticks. It had
to supply each new rule in software. The [schedule comparison](../PLAN.md)
also considers building and loading new circuits between decisions.

The reading advantage survived the move from an isolated routine to an
actual search program. This is a comparison of two implemented designs.
Earlier quality tests still failed. We used the old decisions as fixed
examples and did no new selection on the pen images.

## How to read the records

A round starts with 32 drawings in memory. The processor predicts each
digit, then compares possible new rules on 128 separate, labeled practice
examples. It writes its scores and next choice. The programmable version
writes the choice into its hardware and reads back three checks. The
wired version has to wait for an outside build to change its wiring.
A programmer chose the two reading methods using
[earlier tests](../../flagship/matched/README.md). Both methods and both
searches share a single 10,541-byte [program](kernel.c) in 32 KiB.
The serial port uses the packed search. The wired port computes missing
terms in pairs. All list preparation and template transforms cost guest
time. They stay outside the repeated reading loop.

[Results](results.json) hold the five cases. In each, `runs` maps a
launch to three measurements with n = 1, 2 and 3 batches. Round zero
always reads once. In later rounds, the n reads repeat one resident
batch. A gap number g counts decisions already made. Use `s-g-span`
for a programmable launch and `w-g-h-span` for a circuit with the first
h decisions installed. The span counts consecutive rounds.
`serial` is a second name for `s-0-4`. Count it only once.

* `ticks` includes the 8,193-tick RAM load, boot, any initial setting,
  reading, scoring, decisions, checks and exit. It excludes firmware
  compilation, circuit generation, verification on the host, transfer,
  and any later load of the final image. With a nonempty incoming
  setting, the programmable write and three initial probes take 127 ticks.
* `starts` gives the marker times. `service` gives start-to-end durations
  including prediction stores. Another batch costs the start-to-start
  interval, including loop overhead of 11 ticks or 25 when layers are
  missing. `slopes` uses the difference between two complete one-round
  launches. Each increase from one to two and two to three batches in
  every continuous interval agreed with the sum of these differences.
  The [next 12 batches](../diverse/) test how the drawings affect the rate.
* `search` measures from the last reading end marker through emission,
  including loop exit. `emit` is cumulative through that choice.
  `install` spans both the action after emission and its marker.
  Programmable took 148 ticks for each update. Wired took 31 ticks to
  reach the marker with no hardware change.

For each of 15 single-round comparisons, we compared the current circuit
to a circuit one choice behind. At n = 1 the time through emission fell
by 90,324 to 90,345 ticks. The portion from the last reading end marker
through emission fell by 66,662 ticks every time. These are related
comparisons of fixed histories on different circuits. They do not measure
independent replications or establish compounding.

## Evidence and failures

The [plan](PLAN.md) and [local freeze](freeze.json) precede the measured
launches. The freeze binds code, input and board identities. It is not an
external timestamp. The M4 Pro ran serial jobs. A pre-freeze compiler
failure exposed a duplicate definition of `probe_failed`. The generated
header already included it. Removing the second include allowed a
synthetic pilot with random inputs, excluded here. Its first successful
compile peaked at 228,081,664 child bytes. A four-round pilot took about
1.51 host seconds. The timed compile and conversion used a warmed tool
cache and took 0.393 seconds. All 392 measured commands succeeded and
sum to 149.47 host seconds. Peak measured child usage was 59,146,240
bytes. Local scratch including the pilot and compiler cache was 602 MiB.
Host simulation time is separate from the deployment model.

Ten programmable and sixteen wired launches per case and n give 390
launches. Counting one of each duplicate pair yields 535,316,457 ticks,
5,339,160 custom operations, 941,970 waits and 40,320 prediction stores.
These totals include overlapping intervals and repeated work. No single
deployment pays their sum.

The [archive](traces.zip) holds the binary, generated headers, command
receipts, saved processor states and reversible instruction and event
logs. A first archive test dropped a newline between identical restores.
We fixed the encoder and checked every recovered stdout digest against
the raw launch. Equal duplicate arms share one representation. Blocks
share storage only when all eight custom instruction fields match up
to a common time offset. Decoding supplies no expected answers.
[Replay](replay.py) checks the archived receipts and invokes the
[checker](study.py). It compares predictions and search scores with
[an independent expanded-feature model](../../edgepulse/oracle.py),
reconstructs custom operands and results by direct bit indexing, checks
issue and finish times and waits, and checks terminal counters and
marker order. These checks do not constitute a proof of the CPU.
[Fourteen corruptions](negative.py) were all rejected, including changes
applied to both copies of a transcript.

## Reproduce

From the repository root, Python 3.10 or later is sufficient for offline
replay. The first command checks all 390 launches.

```sh
python3 -B -m journal.device.study
python3 -B -m journal.device.negative
```

To run on the original local simulator trees, use the following commands.
Packing requires a fresh archive path. In a resumed run, omit `--pack`
if the archive already exists.

```sh
. tools/env.sh
export ZIG_GLOBAL_CACHE_DIR="$PWD/runs/journal/device/zig-global"
export ZIG_LOCAL_CACHE_DIR="$PWD/runs/journal/device/zig-local"
python3 -B -m journal.device.study --run runs/journal/device/integrated
python3 -B -m journal.device.replay runs/journal/device/integrated --pack
```

From a clean tree, first rebuild [the earlier circuits](../../edgepulse/)
with their hardware toolchain. This is a separate, larger job. The
following path accepts the new local simulator digests from that rebuild
and archives the new timings separately. The shipped evidence remains
unchanged. The study used the original local trees.

```sh
. tools/env.sh
make edgepulse-rebuild TAG=journal
base=runs/edge-rebuild-journal
fresh=runs/journal/device/fresh
python3 -B -m journal.device.study --run "$fresh" \
  --wired-root "$base/boards" --serial-root "$base/serial" \
  --primary "$base/edge-out/evidence.zip" --serial "$base/serial/serial.zip"
python3 -B -m journal.device.replay "$fresh" --pack \
  --primary "$base/edge-out/evidence.zip" --serial "$base/serial/serial.zip"
```
