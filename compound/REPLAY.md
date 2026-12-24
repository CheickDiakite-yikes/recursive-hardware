# How to check the result

Use the project root. The small replay needs Python 3.10 or newer,
a C compiler and Make. It reads the public traces without a device,
a network connection or the private archive. For the proof add Yosys.
For paper regeneration use ReportLab 4.4.10 with the included fonts.

```sh
make compound
. tools/env.sh
make compound-proof
make compound-paper
```

The audit reads the [earlier archive](../ring/evidence/study.zip),
[ordinary](ordinary.zip) and [control](isolated.zip) measurements and
four depth-test archives. It reconstructs the targets, independently
evaluates each candidate for every starting state using the
[scalar implementation](../ring/results/reference.c), verifies pruned
scores and every final decision, checks fork receipts, timings, custom
instruction counts, and compares regenerated data with the saved
[table](factorial.csv), [totals](factorial.json), [forecasts](forecast.json)
and [costs](prices.json). It also checks two [outside comparisons](OTHERS.md)
and deliberately corrupted records. The direct circuit comparisons
use the actual Verilog text from the original archive. Counterexample
values can differ between solver versions.

## Fresh execution

Use the [Ring tools](../ring/README.md) with Zig, Verilator, Make, a
C++ compiler and Python. For a distinct run choose an unused folder.
The following commands leave any failed attempts available for inspection
and verify the checksums of completed jobs on resume. All commands run
serially. The pilot is the first job of each planned series.

```sh
set -e
. tools/env.sh
root=tmp/compound-replication
for stage in pilot run; do
    python3 -B -m compound.study "$stage" "$root/ordinary"
done
for stage in pilot run; do
    python3 -B -m compound.barrier "$stage" "$root/isolated"
done
for variant in ordinary isolated; do
    python3 -B -m compound.evidence pack "$variant" "$root/$variant"
    python3 -B -m compound.evidence compare "$variant" "$root/$variant.compact.zip"
done
python3 -B -m compound.forecast pilot "$root/new0" 0
for i in 0 1 2 3; do
    python3 -B -m compound.forecast run "$root/new$i" "$i"
    python3 -B -m compound.check_forecast pack "$i" "$root/new$i"
done
python3 -B -m compound.check_forecast compare "$root"
```

The simulator saves a checkpoint per task and build before dispatch.
Every arm reloads it. The program is compiled for RV32I. The first two
rules are constant for that program. The target data are supplied at
boot. All six arms keep the same memory model and use a 50 million
tick watchdog. The challenge additionally checks that the guest binary
matches the original one for the pair. A compiler change that alters those
bytes is a different experiment. Neither guest cycles nor the recorded
hardware build prices include the time spent simulating the guest.

The public compact archives preserve guest binaries, truth tables, full
timestamped decision logs, launch metadata, monitor source, hardware
description and digests of the full jobs. Full checkpoints, simulator
objects and transaction streams are retained in private cold storage.
Their hashes are checked against the run at packing time. Rechecking
every operand requires a fresh run or those files. The fresh commands
check the complete issue and retirement order, operation IDs and outputs
during both execution and packing. A public replay of saved logs alone
cannot independently recheck those operands.

## Lab record

* Local Apple M4 Pro, 12 cores, 24 GiB, macOS 26.7.4 arm64. Python
  3.14.6, Apple Clang 21.0.0, Zig 0.14.1, Verilator 5.055 development
  build 82c52b78e and Yosys 0.72+34 f91aacab1. No paid compute or
  physical board. Original ECP5 placement estimates are reused.
* [Plan](PLAN.md) at 357c6e3. The first pilot failed at Python parse
  time due to a missing parenthesis. No guest ran. The corrected runner
  is in 7dc579e. A later checker initially expected the final checkpoint
  path during boot. It now checks the temporary path at creation and
  the renamed path on restore. No search result or time was edited.
* The [compiler check](BARRIER.md) at f7843d9 followed inspection of
  ordinary outcomes. The [forecast](FORECAST.md) at ac56141 followed
  inspection of both older panels. These are local freezes. Earlier
  evidence is not a blind test. All three plans kept rejected assignments.
* Ordinary and control pilots took 7.34 and 5.31 host seconds including
  simulator builds. Their remaining jobs took 182.18 and 161.30 seconds
  respectively. Each used about 61 MB of scratch. Peak child memory
  from the command receipts was 240 MB or less in those two runs.
  The forecast pilot took 6.15 seconds. The additional work is split into
  four smaller directories. Details by command type are in the result
  files. These host observations do not measure deployment speed.
* A [clean export](clean.json) at 19e5677 replayed the first panels,
  the price checks, 17 tests and all 288 comparisons before the forecast
  work began. The [final export](replay.json) adds the new prediction
  audit and the illustrated note.
* Codex produced the code, analysis and note. Separate automated reviews
  checked timing, cost bounds and figure order. Review caught the initial
  interleaving of the two panels in a draft diagram. The chart now checks
  pair order explicitly. Antigravity was unresponsive during this study.
  No fresh Gemini assessment, independent human replication or peer
  review is claimed.
