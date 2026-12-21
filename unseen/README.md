# What the clocks missed

[Illustrated paper](../output/pdf/clocks.pdf) · [Offline demonstration](clocks.html) · [Counterexample and proof](IDENTIFICATION.md) · [Per-lineage results](lineages.csv) · [Claims](claims.csv) · [Internal review](review.md)

Two simulated processors found different fourth rules. Only one final answer depended on the third rule. We switched old rules in and out of fast memory in all eight combinations. **The clocks agreed every time.** The order of the guesses told a different story.

The distinction matters. A rule can make a search faster by helping it reject a mistake. In our main test, rejected guesses accounted for 77,727 of the 93,660 extra cycles saved by using two rules together. That benefit was real. It tells us little about the ancestry of the answer.

## The question and the controls

The earlier [printer experiment](../crossing/README.md) allowed a fixed design to know every job in advance. Here a hardware designer sees no test functions. All programs, permanent hardware and the formula we expected to explain apparent compounding were frozen before the random draw. Both sides can learn a table from the same demonstrations. The guest is a deterministic enumerator, with no language model or trainable neural network. The trial does not ask it to learn a policy for accepting short-run losses.

* [Initial protocol](PROTOCOL.md) and [development failures](PILOT.md). The temporary table won before we optimized both implementations. We preserved the timeout, two over-budget mappings and the first timings.
* [Final decisions](DECISIONS.md) and [frozen choices](freeze.json), commit [8c44506](https://github.com/CheickDiakite-yikes/recursive-hardware/commit/8c44506). The hardware gained two symmetric composition operations before this freeze. [Seed](draw.json) in [344412b](https://github.com/CheickDiakite-yikes/recursive-hardware/commit/344412b), pushed before running the 128 lineages. These are dated exploratory commitments. No third party administered the draw.
* The first four generations bring 4, 12, 28 and 52 candidates. Each composes two newly supplied tables and optionally one earlier table on either side. The same prior table cannot occupy both positions. The processor searches the supplied shuffled order. It receives twelve examples and the first consistent proposal must expose all 32 outputs before the protected reference opens. Readback checks all 32 transitions. Service uses 32 new twelve-symbol trajectories. A bus monitor stops early access to new tasks, service and reference data. Each candidate trial is checked against the unpacked Python evaluator. Integration and service run on the guest. This is a deliberately bounded function synthesis problem.
* During development every symbol permuted eight states. At test every fresh primitive merges two states for one symbol. Composing it with the others cannot restore the lost distinction across all eight inputs. Training and test functions are therefore separated by a structural property. We checked 2,720 distinct primitives and targets across development and evaluation. The representation, number of states, permanent operations and proposal grammar stayed familiar.
* The hardware is one PicoRV32 with 32 KiB, a PCPI extension containing 384 writable bits, and six fixed operations. Every program uses the same 7,480-byte image and a mode word. Each has a limit of 400,000 guest cycles for all four jobs. Program order and intervention order are randomized within each lineage. The host supplies inputs, builds and simulates, verifies and analyzes. It does not select the winning proposal. Storing a table changes data in a fixed circuit. There is no route or bitstream change between generations.
* The [extension](extension.v) and [three-edge contract](contract.v) were checked separately for the selected row and lane transformations. A misaddressed write produced a counterexample. Whole-core routes for ECP5-25K CABGA381 speed grade 6 used 2,307 of 2,400 budgeted combinational cells, 513 of 650 registers, all 16 allowed block RAMs and zero DSPs. Placement seeds 7, 19 and 41 yielded estimated clocks of 79.78, 78.30 and 78.13 MHz. Use the common 25 MHz only for projections. I/O pins were unconstrained. These bounds and retirement traces fall short of an unbounded CPU correctness proof.

## Costs of choosing where the tables live

Programs 0 and 6 let us switch any set of earlier operands between resident hardware and semantically equivalent register inputs. They pay for identical installation. Every mask starts at its own program's shared pre-search checkpoint for that job. Program 0 steps through the component functions for each symbol. Program 6 instead builds a whole candidate table before testing. Programs 8 and 9 omit per-operand instrumentation in production. They use the same fast search loop and differ in how previous tables get there.

The validation set chose 8 from 0, 6, 8 and 9 from the nine separate alternatives. All twelve programs had the same pilot examples and deadlines. The fixed programmable class also got the unrestricted choice of all twelve programs. It chose 8. The alternatives include register operands (1), precomposed tables (2), temporary slots (3), reloaded scalar (4), cached service (5), reloaded vector (7), optimized reload (9), temporary only (10), and a persistent file that tests each candidate in its final location (11). The last avoids winner copies at the cost of more indexing.

| Primary comparison with keeping rules resident (8) | Wins / ties / losses | Mean saving per history | Paired 95% interval |
|---|---:|---:|---:|
| Validation-selected reload (9), also best separate program in hindsight | 64 / 0 / 0 | 0.614% | 0.599% to 0.630% |
| Optimized temporary only (10) | 63 / 0 / 1 | 1.472% | 1.305% to 1.638% |
| Persistent final locations (11) | 64 / 0 / 0 | 2.738% | 2.628% to 2.846% |
| Fastest of nine alternatives picked separately after each result | 63 / 0 / 1 | 0.562% | 0.527% to 0.590% |
| Best fixed programmable policy from the full menu (8) | 0 / 64 / 0 | 0 | Identical program by construction |

Each difference is divided by the corresponding comparator's charge before averaging. Intervals use 10,000 resamples of paired whole histories. All programs found identical answers within each task. All finished inside budget and no lineages were dropped. No new candidate crossed a deadline. The last row is a logical bound. There was no duplicate run recast as an independent observation.

**The apparent long game has a short explanation.** Keeping the tables lost 77 cycles on job one, regained 43 on job two, 143 on job three and 324 on job four. Cumulative advantage was −77, −34, 109, 433. These exact counts hold across all 128 histories, even with no inherited winner. Reloading made twelve extra row writes. The measured search interval cost it 676 cycles, while shorter installation and readback saved it 243. There is no learned choice of when to incur the loss. On adverse history main-62 the four jobs took only 1, 2, 6 and 3 trials. Program 10 beat 8 by 79 cycles, 55,640 versus 55,719.

**Three different clocks.** [Cost ledger](costs.json) and [host receipts](audit.json) separate measured host tool time, simulated cycles and target projections. The primary mean of 70,780.25 cycles for 8 includes loading and reset (8,193), boot (73), rejected work, emitted answers, validation, every write, service and exit. At 25 MHz that is 2.83121 ms, saving 17.32 microseconds against 9. No additional deployment hardware was built for either strategy. Under a shared setup cost S and n complete histories the modeled times are S + n times each program's mean target time. At equal S, the recovery point versus reload within a history was job three. One extra millisecond charged only to 8 costs 58 complete histories to recover, one second costs 57,737. Against a fixed program with the same schedule, any positive extra setup has no finite recovery point.

The sum of timed preparation subprocesses was 186.924 seconds including failed attempts and development. Peak child RSS was about 244 MiB. Final proof, fault, synthesis and routing calls took 10.487 s and the final simulation build and guest compiler calls 4.295 s. The held-out simulator calls took 32.122 s. Those calls include counterfactual research work. They do not run on a deployed chip. Separate later work took 14.459 s for the twins and 8.646 s for the corruption experiment. These sums exclude orchestration outside subprocesses, human time, electricity, full board loading and real reconfiguration. There is no all-in physical cost measurement. No paid external compute was used.

**Native check.** A separate [C implementation](native.c) on the M4 Pro emitted the same 12,392 trial, table and service words as program 8. With inputs resident, the median of 21 batches of 16,384 searches was [1.22 microseconds per four-job history](native.json), 1.20 on a clean repeat. The 64 inputs repeat inside each batch. No compiler or file I/O time is charged to these hot calls. This does not compare energy or equal-size machines. If the Mac is available and elapsed time is the only objective, the simulated target has no speed case here.

## Did the benefit compound?

| Through emission in the main panel | Newest parent, scalar | Newest parent, vector | Scalar excess over addition | Vector excess over addition |
|---|---:|---:|---:|---:|
| Job 2 | 2.81% | 1.28% | 0 | 0 |
| Job 3 | 5.44% | 1.79% | 2.93% | 0 |
| Job 4 | 4.96% | 1.54% | 4.93% | 0 |

Newest-parent percentages divide by time with all but the newest available. Excess uses the all-off denominator. The scalar excess over multiplying independent time ratios was 2.98% then 5.02%. First-only comparisons, all-off contrasts and intervals are in [the complete analysis](results.json). All three newest-parent means exceeded 1% with intervals above zero in both loops. Only eight primary histories actually used the latest parent in all three winners. In the 32 forced chains the fourth scalar excess was 5.99%. In the 32 histories with **no inherited winners** it was still 4.44%. Both are deliberate controls.

The frozen formula accounts for every cycle of excess in all 2,816 nonempty mask observations, including singleton identities. Of those, 1,280 masks activate at least two parents. The vector program gave exactly additive savings. No residual survived. The production advantage over the broad programmable comparator was zero. The strong compounding criteria fail. This does not rule out compounding in another experiment. [Proof, exact formulas and limitations](IDENTIFICATION.md).

## Two additional tests after the main draw

We [specified the paired construction](TWINS.md) in commit 2e80074 before its runs, then the fault predictions in 88ba5ab. We changed both the proposal order and the twelfth label to hold the work constant. [Every one of 832 matched comparisons](twins.json) agreed on aggregate timings and counts. That includes 26 comparisons per pair, with eight masks each for programs 0 and 6 and one full run for the other ten. These nested observations are not independent. The two worlds have distinct inputs and checkpoints. The narrow result applies to the specified aggregate statistics. Ordered proposals and values distinguish the worlds.

In the [fault experiment](fault.json), copying slot 2 to slot 3 after the first rejection removed the correct solution in 32 histories and left the other 32 untouched. Doing it earlier let a wrong identifier pass every output check in all 32 of the latter. The independent checker rejected the wrong attribution every time. In pair 29 the eighth proposal passed all twelve demonstrations but was wrong on 28 of 32 inputs. These are engineered faults, with no claim about natural error rates. We corrected an error in our own original substitution argument in [the experiment log](TWINS.md).

## Reproduction and attribution

Run from the repository root. The first command needs only modern Python and the included archives. Hardware builds need the locally installed [tools](../README.md#commands-and-dependencies), and the exact compiler output is checked. The original machine ran macOS 26.7.4, Apple M4 Pro, 24 GiB, Python 3.14.6, Zig 0.14.1, Verilator 5.055 development g82c52b78e, Yosys 0.72+34 f91aacab1 and nextpnr-ecp5 0.11.1-218 g0989c9d4. Use the same TAG to resume an interrupted run with unchanged sources. Allow at least 3 GiB free including the two-GiB reserve.

~~~sh
make unseen-all
make unseen-full TAG=fresh
make unseen-twins-live TAG=fresh
make unseen-fault-live TAG=fresh
make unseen-native
make unseen-paper REPORT_PY=python3
~~~

The paper uses ReportLab 4.4.10. Download [clocks.html](clocks.html) and open it locally. [Clean export log](reproduction.log) records an index export at d51eb2a on the same host with the installed toolchain linked back. This preceded the separate cost assertions and typesetting. No outside replication or peer review has occurred.

* [Trial bundle](evidence.zip), [first pilot](first.zip), [twins](twins.zip) and [fault](fault.zip) have adjacent SHA-256 digests. The main bundles include saved checkpoints where used, programs, tasks, strategy logs, cycle summaries and raw custom retirements. Decode with [archive.py](archive.py). Each record is seven little-endian 32-bit integers giving issue, retirement, program counter, instruction, two operands and result. Command events preserve timings and peak process memory. Host-specific paths are redacted. Full synthesis netlists and host executables can be rebuilt locally.
* [Prior art](../research/prior_art.md) distinguishes the Voyager announcement, vector state transitions, compiler effects and configurable instructions. Third-party PicoRV32 source keeps the [upstream ISC notice](../vendor/picorv32.v). Tool installations are external to these archives. The generated test operations are synthetic.
* Cheick proposed the question and requested the equal-budget test. Codex developed the benchmark, hardware, analyses, challenges, verification scripts, writing and illustration under that direction. No GPT-Ada run, physical board or external paper submission is implied.
