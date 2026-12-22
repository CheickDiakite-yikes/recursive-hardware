# Reproduce Pulse

A clean export of [98c78f0](https://github.com/CheickDiakite-yikes/recursive-hardware/commit/98c78f0)
ran the commands below on the same Mac. The only dependency link in that
export was the existing local tool directory. The run took 205.66 seconds
for the processor and standalone experiments, plus 0.87 seconds for the
four Yosys frontend checks. The highest recorded child RSS was 240,320,512
bytes. These are local observations, with reusable compiler and tool caches.

```sh
make pulse-rebuild TAG=clean
. tools/env.sh
python3 -B -m pulse.structure --rebuild runs/fresh-graphs
```

[Command records](rebuild.jsonl) · [Rebuild log](rebuild.out) · [Structural log](structure.out) · [Hash comparison](comparison.json)

The firmware bytes, initial memory images, checkpoints and transcripts
matched in all five bundles. All 21 processor bitstreams matched. We
compared the processor and standalone resource counts and frequency
estimates for 33 routes. We exclude timestamps, paths, host timing
and the native executable from byte equality. This repeats one study
on one computer. It makes no claim of a second laboratory replication.

## Commands and tools

Run at the repository root. The offline checks need Python 3.10 or newer.
The full tests also exercise a native compiler. Node enables the browser
logic tests. The kit includes a separate Icarus testbench.

```sh
make pulse
make pulse-test
make pulse-compile TAG=example
python3 -B -m pulse.audit --output runs/regenerated
make pulse-paper REPORT_PY=python3
```

The last command uses ReportLab 4.4.10 and Poppler pdftotext. It rebuilds
the PDF from saved tables, extracts the text, verifies 19 table rows and
rejects a changed score. The first command also regenerates the workbench,
kit, results JSON and prediction CSV in memory and compares every byte.

The host reported Apple M4 Pro, 12 cores, 24 GiB RAM, arm64, macOS 26.7.4,
13 GiB free on the initial check. [Environment](env.out) · [nextpnr](env.err).
Used Python 3.14.6, Apple Clang 21, Zig 0.14.1, Verilator 5.055,
Yosys 0.72+34, nextpnr-ecp5 0.11.1, ecppack, Icarus and vvp.
See [existing tool instructions](../../README.md). A different compiler or
placement tool can change exact measurements and fail strict comparison.
Run serially. We require 2 GiB free before starting a hardware stage.

The original training-only pilot used
`python3 -B -m pulse.build runs/pulse-pilot1` with one route seed. It
produced 5,100 log lines, used 7.3 MiB of disk, summed to 11.28 seconds
of child time and peaked at 239,075,328 bytes in one child. It supplied
no evaluation images. [Initial records](preflight.jsonl) include
`make env`, two separate checks of the archived QiMeng equation and the
146-test intermediate baseline. [Load comparison](qimeng.out) and
[decision diagrams](pilot.out) describe one CPU bit only.

### First runs and repeatability

The main study ran under `. tools/env.sh`. The first run stopped for
validation before resuming with the test flag. We stored the raw results
under ignored `runs/` folders. Use a new tag for new experiments.

```sh
python3 -B -m pulse.run runs/pulse-v1
python3 -B -m pulse.run runs/pulse-v1 --test
python3 -B -m pulse.extend runs/pulse-v1
python3 -B -m pulse.standalone runs/pulse-standalone
python3 -B -m pulse.receipts runs/pulse-v1 runs/pulse-standalone runs/primary.zip
python3 -B -m pulse.audit --compare runs/primary.zip
```

`make pulse-rebuild` also runs the sparse, matched-service, transfer and
noise studies in fresh subfolders with a separate bundle per study.
Use it for a fresh build instead of overwriting the published receipts.
It checks stage file hashes before reusing long completed builds.
Short variants get a fresh attempt on interruption. Old pilot filenames
may fail hash checks after a source revision. We leave them intact.
The deployment trials use the frozen matched binaries. The repeat also
recompiles those binaries and requires identical bytes.

| Archive | States | Arms | What to inspect |
|---|---:|---:|---|
| [Primary](../receipts.zip) | 31 | 118 | Logs, RAM, software, circuits, proofs, witnesses, routes, clock and build records |
| [Active rows](../sparse.zip) | 25 | 100 | Five binaries on the live and four static processors |
| [Matched](../matched.zip) | 2 | 10 | Identical service and installation across each set of five arms |
| [Transfer](../transfer.zip) | 2 | 10 | Unchanged binaries, new inputs and two more standalone classifiers |
| [Controls](../noise.zip) | 8 | 40 | Random problems and complete ties |
| [Structure](../structure.zip) | - | - | Normalized pre-mapping graphs and checked manifest |

Only the primary bundle contains processor bitstreams. **Do not flash them.**
All pins are hypothetical. Host binaries, VVP programs, intermediate
configuration dumps, object folders and full processor netlists are omitted.
In the primary and transfer bundles, complete.json records the original
file hashes and the included file hashes. The normalized field lists text
files where absolute local path prefixes became relative. The frontend
archive shortens the Yosys creator string to remove build locations.
These hashes detect drift, without proving the identity of the operator.

## Three clocks

1. **Guest cycles.** A memory image costs 8,192 word writes and one reset
   tick. A further 133 boot cycles precede the original fork. Its state
   digest begins `23205d56b4f2f802`. The guest retires 1,280 custom calls
   during each enabled search, plus 320 in service, one mask write and
   eight probes in the live arm. The uninterrupted run counts 6,436 custom
   instructions. The four design regions cost 2,366,907 cycles. Service
   costs 59,482 and the four installations cost 1,140 including probes.
   Control flow accounts for the rest of the 2,427,880 post-fork cycles.
   The matched binaries have a shorter, separately counted 34-cycle prefix.
2. **Observed host costs.** The primary and exploratory support bundles
   sum to 149.42 seconds of logged commands including 13.00 seconds of
   Verilator execution. This excludes the training pilot and later
   experiments. Host simulation time is never added to target execution.
   Native timings cover the same predictions, scores and choices. Each
   median uses 15 batches of 64 warm repetitions. Direct code gave
   11.8125 microseconds and NEON 4.09375. Training, file I/O, process
   startup, compilation and verification are outside the native kernel.
   The pooled exhaustive mask control took 4.37 ms in Python. It saw all
   512 design rows and was allowed to test all 70 alternatives. That is
   a separate quality control. We did not stage it as a timed guest rival.
3. **Projected schedule.** The [ledger](../ledger.py) charges four
   static guest runs, reloading the image at each restart plus one final
   load. It adds new RTL generation, proof, mutant, traffic check, synthesis,
   routing and packing for G1 to G4 in series. The initial G0 build and
   firmware are extra cold costs. Seed 7 is the first listed route, used
   as a single-build scenario. The protocol did not explicitly name a
   pricing seed. Charging every seed raises 21.21 s to 45.03 s. At
   100 MB/s the 669,548 additional bytes add 6.70 ms. At 1 MB/s they
   add 669.55 ms. Raw bit counts and per-step bills appear in
   [results.json](../results.json). Cold-start estimates still exclude
   shared fitting, engineering time, board communication, host orchestration
   between child processes and any physical pause beyond the priced load.
   No physical board times exist.

At each route's own estimated clock the initial fixed rival takes
33.78 to 34.78 ms versus 35.60 to 36.24 ms for the writable circuit.
Rebuilding uses 34.18 to 34.83 ms before the new builds. At 25 MHz,
rebuilding has no finite break-even against writing, even with free
transfer. Against retaining the original instruction alone, the optimistic
bound of 8,925 repeats assumes already known designs, a single incremental
build bill and free future transfers. It does not price any discovery of
a new design after that. The quality gate failed independently.

The physical target was ECP5-25F, CABGA381 speed 6, with the same
constraints within each comparison. Each processor has 16 memory blocks,
no DSP multipliers, 449 to 514 flip-flops and at most 1,917 combinational
cells. The standalone experiments omit the CPU, PCPI, program and RAM.
One register stage samples the image. The answer appears after the next
rising edge. They have a different external interface from the processor.
