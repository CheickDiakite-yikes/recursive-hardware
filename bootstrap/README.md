# A processor that mines its own selector

[Research note](../output/pdf/self.pdf) · [Measured tables](results.json) · [Raw evidence](evidence.zip) · [Claims](claims.csv) · [Review](reviewer.md) · [Pilot rules](PROTOCOL.md) · [Follow-up controls](CONTROLS.md)

**The final executable was predictable from the first profile.** The staged search reached it in 257,322 simulated guest cycles. A one-pass guest selector reached it in 86,075. Both paths start with a profile of the same ordinary RV32I binary. The single-pass test was designed after seeing this pilot. The result is about this binary and objective.

## Reproduce

From the project root, Python 3.10+ is enough for the offline audit. For live commands install the project tools as described in the [root guide](../README.md#commands-and-dependencies). Use a fresh TAG for a fresh run. No external compute needed.

```sh
make self-audit
make self-live GEN=1
make self-live GEN=3
make self-study TAG=first
make self-paper REPORT_PY=python3
```

The audit recomputes decisions, transaction results, timings, area limits, clock estimates and the summary from the evidence. Live rebuilds a saved generation, proves its combinational unit, replays the SAT counterexample with Icarus and compares new traces byte for byte. The full study rebuilds four cores, routes them, constructs the software-only trajectory, tests site reuse and times one-pass selection. The PDF generator uses ReportLab 4.4.10. The full tie census is separate and takes about five minutes here.

## What actually runs where

The simulated PicoRV32 executes [miner.c](miner.c). It walks a separate, immutable copy of its own current program and a dynamic instruction histogram. The initial profiling input weights each instruction once. The weighted search then uses actual execution counts from that run. This is a single profiling pass, without iteration to a fixed point. Each rewrite updates the target for the next stage. The Mac does compilation, PC counting, relocation, hardware emission, simulation, proof and routing. There is no physical chip modifying its own gates. No software fallback calls or special intrinsics appear at the three sites.

The bounded search admits same-destination register chains of two or three RV32I integer or existing custom instructions. Each result must be read by its successor. The grammar allows zero, one or two nonconstant live registers. Entry points inside a chain are forbidden. No multiply, indirect jumps, self-modifying code or exceptions are modeled. Only the trusted generated image is accepted. The host oracle independently enumerates legal chains using expressions and sets of registers. A proposal ID is 256 times the start word offset plus chain length. The fixed emitter translates register-normalized expressions into combinational Verilog. No candidate can edit timing, proof or control logic.

| Installed in order | Original word indices | Result on unsigned 32-bit operands | Replaced pair |
|---|---|---|---|
| 1 | 89, 90 | bits 11 through 7 of a | left shift, logical right shift |
| 2 | 99, 100 | 1 if a equals 19, else 0 | add negative 19, compare unsigned to 1 |
| 3 | 101, 102 | b shifted left by bits 24 through 20 of a | logical right shift, register shift |

These are recognizable compiler idioms. All three were tied for first in the original list. None uses an earlier custom instruction as a component. An extra search after installing the third chose a fourth site. We stopped before building it. No formal claim of a useful fourth successor.

## A way to falsify a feedback claim

1. Run the original selector on the current rewritten image as data. Preserve the number of executions at the first word of each folded chain, dropping interior counters. The original CPU can do this profiling even when the target data contains new instructions.
2. Use the resulting counts to run the original selector again. Rewrite the target from that guest decision only. The software trajectory is generated before opening the real results in the comparison script. This is an operational restriction, not blinding of the investigators.
3. Compare every retained count, proposal, score, decision and target word. Any discrepancy refutes this replay for that run. They all matched. Across profiling and selection through choice three, software took 259,886 cycles. Intermediate hardware saved 2,564 cycles or 102.56 microseconds at an assumed common 25 MHz. The Mac spent 19.04 seconds on the two additional whole-core syntheses and six placements alone. This excludes compilation, verification, monitoring, installation and host orchestration. No board timing.
4. Test a stronger control. Six sites tied at score 109, each saving one instruction per visit. The sum of the three largest scores upper-bounds every feasible disjoint triple. The one-pass guest keeps three best sites and checks that they are disjoint. Here it attains the bound of 327. The certificate concerns the proxy score only. Exhaustive host enumeration independently confirms 20 maximizers among 816 triples. The staged and static binaries and normalized circuits match exactly. Both incur the same final implementation cost if installed identically. The staged setup premium has no finite break-even in subsequent identical uses.

The conditional counting argument in the [note](../output/pdf/self.pdf) concerns a deterministic guest with time-independent control flow. The original selector still runs on **new input** every round in software replay. The one-pass alternative removes even that requirement in these cases. Relocation and projection run on the host and have no guest-cycle charge. Absolute throughput on a Mac running a native implementation was not measured.

## Record and artifacts

Protocol commit a86fca0 predates compilation. Source 5050936 ran the first lineage. Comparison code bff55ef and 77ac05c follows inspection of the pilot. These are development observations, with no preregistered inference. Local Apple M4 Pro, 24 GiB, macOS 26.7.4, Python 3.14.6, Zig 0.14.1, Verilator 5.055 devel 82c52b78e, Yosys f91aacab1 and nextpnr 0989c9d4. PicoRV32 provenance and license are in [vendor](../vendor). ECP5 25K CABGA381 speed 6, seeds 7, 19, 41, 25 MHz, limits of 2,400 logic cells, 650 flip-flops, 16 block memories and zero DSP blocks. No pin constraints. Debug probes removed for routing.

Original commands follow. The first exercise of the virtual path in runs/comparison-01 failed its host validator when an uninstalled opcode appeared as inert data. The fix supplies descriptors for the data only and still fails if an unknown instruction executes. The failed attempt remains local. A first unweighted simulator smoke test took 4.34 seconds in recorded subprocesses, about 229 MiB peak process RSS and 1.4 MiB on disk. The full archived commands account for 429.64 seconds of subprocess time with peak individual RSS about 247 MiB. The census used 137 MiB on disk here.

```sh
. tools/env.sh
python3 -B -m bootstrap.experiment runs/self-01
python3 -B -m analysis.self_controls runs/self-01 runs/comparison-02
python3 -B -m bootstrap.experiment runs/self-size -Os
python3 -B -m analysis.self_controls runs/self-size runs/comparison-size -Os
python3 -B -m analysis.self_ties runs/self-01 runs/self-ties
python3 -B -m analysis.self_static runs/self-01 runs/self-static
python3 -B -m analysis.self_static runs/self-size runs/self-static-size
```

The [archive](evidence.zip) strips the runs/ prefix. Each generation contains RTL, proof and faulty witness where applicable, routing reports, machine images, checkpoints, event stdout, PC histograms, binary custom transactions and subprocess ledgers. Excludes object trees, host executables, ELF files, large netlists and selected tool output. Route source paths are normalized to &lt;project&gt;. Original file digests in the internal metadata precede normalization. See [exporter](../analysis/self_archive.py) and [archive digest](evidence.sha256). The exporter creates a new archive exclusively. Keep the shipped version for the audit. Transaction records are seven little-endian unsigned words in issue cycle, retirement cycle, PC, instruction, operand A, operand B and result order. Event 2 starts timing, events 3 and 4 carry site and score, and 7 ends the search. The static control adds the first two selections on 3 and 4 before the final selection on 7.

Cheick framed the research. Codex designed and implemented this pilot, executed the tools, analyzed the evidence and drafted the report. There was no independent replication or peer review. No publication priority is claimed.
