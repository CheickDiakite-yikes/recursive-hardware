# The cost of building the same circuit again

[PLAN.md](PLAN.md) fixes the order, target, accounting and exclusions.
We wrote it before the pilot, after seeing the original Pulse II results.
Its SHA-256 is
`f8e9ac26cd593e0502dce3ed01f4998ba5c2d665237947a1e86b2a27e498ea24`.
This is an exploratory timing check on a single host.

## Results

The first Optical Digits circuit, `wired-04`, took as little as 10.791
seconds to build and as much as 17.146 seconds. Every byte in the final
file was the same. A single build would hide that variation.

Each numbered column is one shuffled block on the same arm64 Mac running
macOS 26.7.4. Entries and medians are seconds of host time. Cells count
TRELLIS_COMB elements in the routed processor. The first row is the
starting circuit. The next three rows are its Optical Digits successors,
then three Semeion successors. The last is the programmable alternative.

| Circuit | 1 | 2 | 3 | 4 | 5 | Median | Cells | MHz |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `wired-00` | 6.681 | 5.404 | 6.409 | 4.872 | 5.537 | 5.537 | 1,840 | 72.01 |
| `wired-04` | 11.462 | 16.999 | 17.146 | 10.791 | 11.057 | 11.462 | 1,958 | 73.09 |
| `wired-06` | 8.565 | 9.764 | 9.468 | 8.680 | 8.996 | 8.996 | 2,102 | 69.82 |
| `wired-07` | 19.641 | 17.772 | 17.483 | 15.644 | 17.707 | 17.707 | 2,155 | 64.94 |
| `wired-01` | 8.832 | 9.668 | 8.449 | 6.601 | 6.547 | 8.449 | 1,956 | 71.01 |
| `wired-09` | 7.629 | 7.906 | 8.947 | 7.129 | 7.474 | 7.629 | 2,092 | 67.20 |
| `wired-29` | 27.479 | 27.244 | 31.077 | 28.542 | 29.038 | 28.542 | 2,198 | 64.84 |
| `serial` | 14.300 | 14.063 | 12.728 | 11.404 | 10.674 | 12.728 | 2,303 | 53.54 |

The pilot and all 40 timed builds succeeded on the first attempt and
produced byte-identical copies of their original seed-7 images. The
40 charges sum to 515.805 s. The enclosing intervals sum to 516.371 s.
The largest observed child memory use was 243,204,096 bytes. These
measurements describe variation on one machine. They do not give five
independent tests of either search or of generalization to new tasks.

## What one number buys

A build generates the circuit description, checks the extension contract,
finds a counterexample for a deliberately defective version, compiles and
replays a traffic test including that error, synthesizes the whole processor,
places and routes it and packs a compressed FPGA image. The wired test
replays 993 transactions. The programmable test covers 2,447 clock ticks.
The formal check proves a combinational contract for each wired unit and a
single transition from arbitrary state for the programmable unit. Using
that transition twice for a complete read requires the processor to hold
the request stable during the wait. Neither proof covers the entire CPU.

We timed the first generation and file write with a monotonic clock and
added seven child command wall times, including process startup and polling,
as in Pulse II. `elapsed_s` also covers the intervening Python work, such as
writing the verification inputs and checking the route report. The separate
ledger for execution accounts for firmware and transfers. These build times
exclude simulator construction, simulator runtime and external measurement.
All commands in this series ran one at a time. Other host activity, cache
state, scheduling and temperature were uncontrolled.

Every new route targets a Lattice ECP5-25K, CABGA381, speed grade 6,
at 25 MHz with placement seed 7. We check the internal clock after routing
even though nextpnr was allowed to return a report on timing failure.
The limits are 2,400 combinational cells, 650 registers, 16 block RAMs
and no multipliers or ALU54B units. MHz is a tool estimate. No board ran.

Only the first three intermediate choices and the two startup options can
affect the price differences. At the fourth decision the job can end.
If delivery of a common final image is required, add the archived build
for `wired-27` (50.717 s, Optical) or `wired-69` (10.206 s, Semeion) to
each path, along with its transfer and load. Those times were held fixed.
The archive includes the old placements for seeds 19 and 41. Each old
price combines the shared build stages with one seed's route and pack.

## A near tie depends on where the stopwatch stops

After inspecting the timings we compared the cost of building `wired-00`
and `wired-09` with that of building `serial`. These are the circuit files
needed by two of the Semeion schedules. Subtract the price of the single
file from the sum for the pair. For the first block this gives **+10.006 ms**
using the planned `seconds` charges and **−0.768 ms** using each file's
`elapsed_s` instead. The programmable build spent 33.309 ms outside the
charged stages. The two wired builds together spent 22.534 ms there.
For blocks 2 through 5, the planned differences were −0.753, +2.628,
+0.598 and +2.337 seconds. Their signs survived adding the Python work.

This is a sensitivity check on one pair of file sets. A transfer at the
assumed 10 MB/s costs the pair another 16.479 ms relative to the single
file, even before the processors do their work. Neither ordering alone
determines which of the 34 schedules is cheapest.

## Recheck the evidence

Run at the repository root with Python 3.10 or later. This check uses
only the standard library and files in the checkout.

```sh
python3 -B -m journal.prices.audit
python3 -B -m unittest -v journal.prices.test_audit
```

[results.json](results.json) contains one entry per block under `passes`.
Use all eight `seconds` fields from the same block in each comparison.
`boards` gives the stage timings, maximum observed child memory in bytes,
output sizes, bitstream digests and route summaries. In
[receipts.zip](receipts.zip), `start.json` records versions, inputs and order.
Each build has its commands, logs, witness, route report and raw hashes.
Local checkout paths in text become `$ROOT` with new digests in
`normalized.json`. The original hashes remain in `done.json`.
The audit uses [the wired archive](../../edgepulse/evidence.zip) and
[the programmable archive](../../edgepulse/serial.zip) for the shared
design files, images, earlier clocks and final prices. It checks the
command sequence, second-resolution start times for impossible overlaps,
success and deliberate failure markers, resource limits, image digests
and the entire published price table. This checks consistency of recorded
times. Only another run can supply fresh observations.

## Time a new run

Use a new alphanumeric tag instead of `fresh` for each series. With the
matching local toolchain installed, run the following at the repository root.

```sh
source tools/env.sh
python3 -B -m journal.prices.build fresh --pilot
python3 -B -m journal.prices.build fresh
python3 -B -m journal.prices.audit --bundle fresh
```

The pilot is excluded. Completion records permit resuming between builds.
A timeout, mismatched image or failure needs review. The archiver refuses
multiple attempts so a retry cannot silently replace a failed observation.
Fresh outputs stay under `runs/journal/prices/fresh/`.
After packaging and checking our original series we removed the local
working copies of the netlists, placement configurations, compiled Icarus
tests and duplicate bitstreams. Their hashes remain in the receipts.
