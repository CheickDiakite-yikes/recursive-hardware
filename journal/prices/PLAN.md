# Timing repeated circuit builds

22 December 2026 UTC. Local plan written before the first new build.
This is an exploratory check on earlier measurements. We have already
seen all three layout seeds, examples and outcomes. The processor,
program choices and input sets stay fixed.

## What varies

Use one Apple Silicon host and one child process at a time. Time the
eight different charges that can separate the schedules. They are the
starting processor (wired-00), the first three prefixes of Optical
Digits (04, 06, 07), those of Semeion (01, 09, 29) and the programmable
processor (serial). Repeat all eight in five blocks. Each block contains
each design once. Shuffle from a fresh copy in the listed order with one
Python random.Random(224711) generator, advancing across blocks. First
run an excluded wired-00 pilot to check time, disk, route and peak child
memory. Its results do not change the sampling order. Keep the 40
observations, including any unusually slow ones. Preserve unsuccessful
attempts separately. Only retry infrastructure errors, with fresh paths.

Every schedule that ends on the wired circuit pays for that same final
circuit. Use the original measured costs for 27 and 69 unchanged across
all schedules. They cancel on subtraction. Keep firmware, simulation,
program loading, transfer, extra service and any deployment costs
separate. This experiment times no firmware or simulator builds.

## What counts

Use Pulse II's code, proof, deliberate error, Icarus replay, Yosys
whole-core synthesis, nextpnr routing and compressed bitstream packing.
Route only seed 7 for the new measurements on an ECP5-25K, package
CABGA381, speed 6, 25 MHz. Check all original area limits, the internal
clock and the seed-7 bitstream against the archived build. The original
19 and 41 reports may accompany these data as earlier observations.

Charge generation through writing extension.v and the wall intervals
of the seven deployment commands in the original ledger. Record the
whole elapsed interval separately to show excluded orchestration.
Use the original command timeouts. Save individual commands, outcomes,
tool versions and timing records, file digests and compressed logs.
Check paths and results before treating a block as complete. Stop for
review on a failed proof, replay, route, differing image or disk shortage.
Keep all temporary files under runs/journal/prices and stay below 1.5 GiB.

Compare costs within each block. Report the observed spread, minimum,
median and maximum. Five runs on one machine are a sensitivity check.
They cannot give independent samples of workloads or a guarantee about
future builds. We make no claim about physical FPGA timings, external
pin constraints, energy, engineering costs or concurrent operation.
