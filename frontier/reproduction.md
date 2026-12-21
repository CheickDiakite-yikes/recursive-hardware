# Reproduction ledger

## Order and deviations

* Pilot. The exploratory first model treated the destination as an external input even when a head overwrote it. That could exclude legal blocks. The corrected version removes D from later input sets. Only the corrected rule appears in the frozen code. A timed Python pilot through length 7 took 0.308 seconds with 38,699,008 bytes peak process RSS.
* ccc8e4a froze [the claim](LEMMA.md), [parameters](plan.json) and [procedure](PROTOCOL.md) after examples through length 7 and before the larger census. Python recursively contracts operand sets for every possible next move with memoization. A suffix planner separately optimizes original intervals. The first six-word loss was known in development. Lengths 8 to 10 were new. The check through ten took 119.50 seconds.
* 7dd3ab9 specified the additional fourth step after the host forecast. At budget four the compiler initially emitted indirect software multiply calls for a five-word table stride. The loader rejected them. We padded to a power of two and preserved the same recurrence. The first measurement attempt stopped at generation one because a baseline with no active custom operations had a list of one zero and the earlier profile had an empty list. The other fields agreed and the gain was 218. We required exactly one zero per installed opcode before rerunning everything in hw02. Failed attempts remain local under runs/frontier/.
* f953ce8 records the guest optimizer, hardware driver and the later tie proof. The three-quarter result follows the first observations. 53e87ab contains the six-word witness and additional direct miter. The first C++ boundary checker matched the Python counts through ten. 72a10ff froze [the length extension](STRESS.md) and widened the counters before lengths 11 and 12. The C++ run including the shorter calibration took 28.53 seconds. It checks the first-tie construction and the worst possible greedy tie order at each budget. It does not repeat the Python search at lengths 11 and 12.
* Results count one representative per register equality pattern with distinct head operands ordered. From m already named labels there are m+1 continuations with no new name, including blank, and one with a new name. Start with zero, one or two named labels with respective multiplicities 2, 2 and 1. The counting function in [the audit](audit.py) recomputes this recurrence independently of both enumeration programs. These are not independent random trials.

## Machine and measurement

Apple M4 Pro, 24 GiB, macOS 26.7.4. Local Python 3.14.6, Zig 0.14.1, Yosys f91aacab1, nextpnr 0989c9d4 and Verilator 82c52b78e. Serial jobs with subprocess timeouts. The recorded successful jobs total 263.52 seconds of command wall time with maximum individual RSS 318,865,408 bytes. This excludes setup, development, audit, writing, failed attempts and reproduction. Host orchestration time, transport, native execution of an equivalent designer, board installation and power remain unmeasured. No external compute charge. The three intermediate whole-core syntheses and nine placements on the four-step path alone took 29.64 seconds. The 3,772 saved cycles correspond to 150.88 microseconds at a common 25 MHz. These costs belong to separate ledgers and cannot be added as observations of a physical deployment.

Each measured generation loads two program images and immutable target data in one 32 KiB RAM. A Verilator checkpoint precedes memory-mapped mode selection. Both paths clear the dispatch register before event 2. Event 7 ends timing, including selection and emission. The 5,000,000-cycle safety bound is never a scoring deadline. An incomplete trace fails checking. The quiescent original program and the rescheduled version generate matching outputs on both profile inputs. The disabled staged path retains the original rescheduled selector and receives the same contracted input as the enabled selector in each generation. Disabled totals are a matched ablation. The static DP actually executes on the unmodified core. The Mac supplies code relocation, frequency projection, profiling, simulation, installation and certification in both workflows where applicable. No credit for hardware builds is included in the guest totals.

Routing used the same uninstrumented PicoRV32 plus PCPI, ECP5 25K CABGA381 speed 6, 25 MHz, seeds 7, 19, 41. Limits are 2,400 logic cells, 650 flip-flops, 16 memories, zero multipliers and DSP ALUs. Pins are unconstrained. See [source and prior work](../research/prior_art.md) and the license notice in [PicoRV32](../vendor/picorv32.v). Host tools and vendor sources retain their original terms. No external benchmark data are required.

## Original commands

From the root after loading tools/env.sh. The timed census and checker commands used [Run.call](../tools/record.py) to preserve output and exit status. Use fresh paths for local reruns or the Make targets. Exact command arguments, timings, steps, output digests and status codes are archived in events.jsonl files.

```sh
python3 -B -m frontier.census runs/frontier/exhaust/tables 10
python3 -B -m frontier.study runs/frontier/hw02
python3 -B -m frontier.witness runs/frontier/witness01 runs/frontier/hw02
python3 -B -m frontier.prove runs/frontier/proof01 runs/frontier/hw02 runs/frontier/witness01
mkdir -p runs/frontier/stress
c++ -std=c++17 -Wall -Wextra -DLIMIT=12 -O3 frontier/check.cpp -o runs/frontier/stress/cuts
runs/frontier/stress/cuts
```

The [archive](evidence.zip) drops the runs/frontier/ prefix. [Export](export.py) excludes host executables, intermediate objects, ELF files, netlists, completion markers and selected build logs. It normalizes the checkout path in the routing reports. Original metadata hashes predate that normalization. Study data include raw PC counts, events, state snapshots, candidate traces, generated RTL, proof logs, witnesses and route JSON. Custom-operation transactions have seven little-endian 32-bit fields in issue cycle, retirement cycle, address, opcode, first input, second input and output order. The [audit](audit.py) reconstructs measurements from the raw outputs. It verifies saved proof outcomes. Live commands rerun tools. Archive construction is exclusive and the original should be preserved.

Cheick framed the research problem. Codex developed the mathematical arguments, designed and ran the experiments, reviewed primary references, inspected counterexamples and drafted these materials. There is no independent laboratory verification or peer review.

## Clean reproduction on the original Mac

We cloned the public repository at b32ca70, linked only the installed local tools and ran the following checks. All 50 tests passed. The clean run reproduced ten Python length summaries and twelve C++ rows. Across the hardware, synthetic witness and direct proof runs, 201 selected files matched byte for byte. These included raw event outputs, binary transactions, checkpoint states, Verilog, fault witnesses and witness-run summaries. The six main processor configurations had identical summaries for 18 placements and both witness systems matched at six placements. Wall times were allowed to differ. This is a same-host repeat without independent external review.

```sh
make test
make frontier-live
make frontier-full TAG=clean
```
