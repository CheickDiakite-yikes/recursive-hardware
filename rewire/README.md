# Six choices left

[Illustrated report](../output/pdf/six.pdf) · [Downloadable replay](six.html) · [Decisions and scope](claims.csv) · [Internal critique](review.md)

A processor chose the connections of its next circuit. The host turned those choices into new gates, routed each whole processor three times and made 57 FPGA bitstreams in all. In every later search, working on its own invention saved exactly one cycle per two-step operation over a programmable rival. Rebuilding lost on elapsed time. In one history we ran out of different answers before we ran out of switches.

This is exploratory. The results concern these operations, hardware constraints and costs. No board was programmed. The paper is an interim technical report. The graphs are synthetic. Every experiment ran locally.

## What physically changed

A PicoRV32 program ran inside Verilator. It had 24 legal settings and twelve examples of the trips a hidden setting permits. The guest chose the first setting consistent with every example and emitted the 32 rows of a directed graph. The host generated the questions and knew the answers. It used a fixed template to turn the guest's rows into actual Verilog connections. The next search ran on that new RTL. The guest controlled the connections. It did not invent the operator, placement, proof or search strategy.

A fixed opponent can implement any of these graphs in eight parallel banks, programmable from the guest. A second step costs one wait cycle. Its best method also won the per-job comparison with the software and single-step methods on its own circuit. Keeping just the first rebuild looked much weaker. At the last search the mean reduction relative to that older map was 60.70%. Against the programmable machine it was 2.82%. This finite menu gives an upper bound on the cost of the best conceivable fixed design. Losing to a single feasible rival already rules out a win over the best member of that class on this schedule.

* [Protocol](PROTOCOL.md), frozen in [98bce66](https://github.com/CheickDiakite-yikes/recursive-hardware/commit/98bce66), followed by [the draw](draw.json) in c338291. See the [pilot record](QUESTIONS.md), [first failed attempt](first-attempt.log) and [deviation log](DEVIATIONS.md). Six histories, 24 alternatives per job, 400,000 simulated cycles per job and 120 seconds of design-tool allowance beyond shared build. Same pilot, input distributions, search code, cap and tool seeds. The fixed circuit needed no further design time.
* [Task and independent oracle](model.py) → [guest](guest.c) → [circuit generator](device.py) → [extension proofs](proof.py) → [full-core build](fabric.py) → [checkpoint forks](bench.cpp) → [trace verifier](verify.py). The fork shares a saved state across three programs **on one circuit**. Different circuits start from matched tasks and separate cold states. No custom operations execute in the software search path. Common prefix setup and service are charged.
* Each complete design fits 2,400 TRELLIS_COMB, 650 registers, 16 memory blocks, no DSP, 32 KiB RAM. ECP5-25F, speed grade 6, CABGA381, hypothetical pins, 25 MHz. Seeds 7, 19 and 41. An area or internal timing failure disqualifies a build. Inspect [circuits](circuits.csv) and the routed reports in [raw evidence](evidence.zip). Yosys checks an independent equation for each specialized extension, plus a bit-flip negative control. SMT base and induction cover the programmable extension's table and handshake properties. Simulation checks external cycle counts, retirement, held operands, memory access and candidate decisions. This leaves whole-core formal equivalence, post-route execution, real pins and silicon unverified.
* All 18 new circuits were built. Seventeen ran a subsequent task. All 222 guesses across those searches gave the same verdicts, including failures. The main table counts cycles through writing the last output row. [Transition rows](transitions.csv) also retain decision times. The 1,144 two-step operations saved 1,144 cycles. [All paths](runs.csv) include setup and counters. [Summary](analysis.json) uses 10,000 paired resamples, by history. These intervals convey the limited variation in these few deterministic examples. They do not cover external validity or systematic modeling errors.

## Where the seconds went

[All six histories](histories.csv) · [Derived costs](costs.json) · [Per-placement projected time](frequencies.csv) · [Native C](native.json)

Five histories completed all four jobs. In those five, the fixed program used 78,261.2 guest cycles on average and rebuilding used 69,915.0. Of the 8,346.2 cycles saved, 7,764 came from avoiding repeated table setup, 384 from service and 198.2 from searching and writing out the next design. At 25 MHz the total saving is 333.848 microseconds. At the individual routed frequency estimates the saving ranges from 36.90 to 117.71 microseconds over the 15 matched complete placements. The latter is a sensitivity calculation.

On the five complete histories, common setup averaged 11.003 s. Three additional builds averaged 26.438 s for code generation, proofs including mutants, synthesis, three serial routes and packing. The model adds 79.699 ms for transferring the first placement of each design at 10 MB/s plus 10 ms per restart. After guest savings, the fixed schedule averaged 11.007 s and the rebuild schedule 37.524 s. Adding external trace validation changes the difference from 26.517 s to 26.519 s. Charging just one placement and zero configuration time still costs 11.887 s extra. Giving away all redesigned execution and every transfer cannot repay even the first measured one-placement rebuild, which cost at least 3.631 s. The largest entire fixed guest bill was 3.16636 ms. These comparisons share the initial processor build. They assume a serial schedule.

History 2 stopped after paying for the third rebuild. Across the six observed prefixes the paired mean penalty was 26.358 s (exploratory interval 25.829 to 26.898 s). No success was imputed. The complete-case break-even averages about 663 million **additional two-step calls** per history if every call continues to save a cycle at 25 MHz with no other changes. Those calls would be repeated service. They do not show faster subsequent invention.

The elapsed model includes the measured commands listed above and simulated guest execution. Host simulator compilation and execution, benchmark preparation, logging, orchestration overhead and research development are separate. Energy, board programming latency and human labor are unknown. Compiler and simulation costs are in analysis.json. No conversion of tool seconds into FPGA cycles. A warmed native C alternative produced all 4,310 expected words on the same 23 jobs in a median 0.56 microseconds per job across 21 batches. Each batch repeated the 23 jobs 1,024 times. This in-memory comparison excludes external checks and transfers. Even on that narrow measure the host is a serious rival.

## What we learned from the failure

1. **[A limit on the number of choices](CONTRACTION.md).** In history 2, 2,432,990,670 legal settings give six different full graphs. The twelve probes distinguish four. Once two settings yield the same full graph, this rule can never separate them along the same history. Two broader statements have small counterexamples. [Exact counts](capacity.json).
2. **[A cheap refusal](STOP.md)** frozen 3ead341, draw 5289e26. The guest counted different groups of trips through the middle points. Among 251 third answers, 8 of 17 structural failures were flagged. There were 14 further failures from limited probes and one from sampling. Five histories stopped earlier. [Per-history table](screen.csv), [logs](screen.zip).
3. **[A compact exact count](DUAL.md)** frozen af9400e, draw 0622e37. The new guest used the [known symmetry of Boolean row and column spaces](https://www-npa.lip6.fr/~buixuan/files/BTV_boolw.pdf#page=5) on small graphs. On the same 252 third answers, counting live points flags 11, the earlier rule flags 13 and the new one flags 18. Every structural failure was caught, with no false stops here. The guest counted on 61 graphs and abstained on 191. Eleven failures came from limited inputs, two from the sampling limit and four more occurred earlier. The mean charge was 8,634.46 additional cycles, median 1,941, maximum 60,200. At 25 MHz all checks together project to 87.04 ms. **No circuits were actually avoided in this experiment.** If third builds served only the next search and had the measured costs, 18 cancellations could save about 153 to 169 seconds in total after checks. A host seeing the next job could screen it directly. [Table](dual.csv), [logs](dual.xz).
4. **[Choose better probes](PROBES.md)** frozen 72bd1c8, draw eaa4982. We used failures in both samples to develop this change. [Retrospective results](repair.csv) precede the independent draw. In 512 new host-generated histories, 502 reached the comparison. The same draws supplied 432 fourth tasks with random probes and 465 after letting the host select useful probes on failures. The 6.57 percentage point increase has a 95% Wilson interval of 4.72 to 9.09. The 33 extra tasks all ran successfully on the unchanged programmable RTL. Conditional recovery among failures with at least 24 sampled graphs was 33 of 33 (95% Wilson interval 89.6% to 100%). Host preparation took 14.269 s, extra selection took 0.646 s, and simulating rescued jobs took 0.374 s, excluding common compilation. The other 37 included 36 structural limits and one draw of only 19 distinct graphs out of 41 possible. The improvement changes task generation. It earns no hardware credit. [Table](probe.csv), [logs](probe.zip).

**Adversarial control.** We subsequently counted all 225,792,840 sets of twelve inputs on each rescued draw. At a similar total number of scored sets, random retries alone would recover 32.98 of the 33 in expectation. On the hardest draw, history 107, five inputs suffice and greedy selection used seven. [Exact retry analysis](RETRIES.md). We have evidence for trying again, and little for the specific heuristic.

## Can timing prove that the earlier invention mattered?

[Four attacks on the old witness and a new one-bit example](ATTACK.md). The first rejection timestamp separates all 32 original pairs. The earlier aggregate theorem stands. When duplicate solutions are allowed, nine pairs can keep the same winner, output, time, memory addresses and custom instruction schedule while a single changed bit flips whether an equivalent answer can omit the third parent. The setup actually reads the changed table. The values expose it. This separate study uses the [previous processor](../unseen/README.md).

## Repeat the work

From the repository root, with Python 3.14.6 on the tested Mac, the following commands read the published evidence. No network or FPGA tools needed for the first two.

```sh
make rewire-all
make rewire-demo
make rewire-paper REPORT_PY=python3
```

The last command expects ReportLab 4.4.10 and Poppler pdftotext. It renders [the report](../output/pdf/six.pdf) and checks key statements. Download [six.html](six.html) and open it locally to use the interactive example. It needs no server. The [claim ledger](claims.csv) links evidence, commands, limits and rival explanations.

For fresh simulations, use the [tool versions](QUESTIONS.md) and local paths in [tools/env.sh](../tools/env.sh). Use a new TAG for a new run. Reusing it resumes verified checkpoints. Each command below is separate. Run serially.

```sh
make rewire-live TAG=fresh
make rewire-bits
make rewire-screen-live TAG=fresh
make rewire-probes-live TAG=fresh
make rewire-aliases TAG=fresh
make rewire-unused TAG=fresh
make rewire-native
make minimal
```

Fresh builds compare placements and images with this version of the toolchain. Changing tools can change routing and invalidate exact replay. The deployment estimates retain the original observed command times. No command updates the frozen samples. A new machine may need tool installation. The shipped bitstreams have hypothetical pin assignments. Do not load them onto a board.

[Clean checkout logs](reproduction.log) show 243.62 seconds for all original circuit builds and 5.11 seconds for alternative winners. [Both guest screens](reproduction-screens.log) repeated in 151.25 seconds. [Additional tests](reproduction-final.log) repeated the one-bit experiment in 10.44 seconds and the new probe experiment in 57.00 seconds, including their fresh builds. A [final clean export](reproduction-paper.log) at 99b7086 ran all 84 repository tests, both original fixture checks and the seven new adversarial unit tests. The evidence audit and paper target completed in 88.37 seconds. The PDF matched byte for byte and the regenerated HTML matched the archived file. These exports shared only the local tool installation with the running workspace. The experiments used an M4 Pro with 24 GiB RAM, one heavy job at a time, about 431 MiB of local working data and a 2 GiB disk reserve. This is same-team reproduction.

The [manifest](../MANIFEST.md) records the original command sequence. PicoRV32 is supplied under the terms in [its source](../vendor/picorv32.v). External tool licenses remain with their respective projects. Codex generated the implementation, experiments, analysis and prose under the owner's direction. The report has had internal adversarial checks and awaits external review.
