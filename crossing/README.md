# One stamp comes home

[Illustrated note](../output/pdf/sixteen.pdf) · [Interactive exhibit](sixteen.html) · [Proof and two solvers](REVERSAL.md) · [Separate repetition theorem](BOUNDARY.md) · [Evidence ledger](claims.csv) · [Prior art](../research/prior_art.md)

A printer has sixteen stamps. It can trade just one before each batch. A new order arrives. For a range of forecasts, the cheapest strategy has a strange last step. Before the printer knows whether the order is over, it puts back an old stamp, making the current work harder.

**At 60.3% the best plan leaves four originals out by batch 16. At 60.5% it leaves thirteen out.** The second plan has fourteen missing at batch 15. It brings one back and the current cost rises from 247 to 250 presses plus one for the trade. Both solvers found that every optimal plan must do this at 60.5%. The price of forbidding any decline in the number missing is just 0.605 expected presses. We can drop the requirement to end with the old box and the answer holds. Remove the returning work as well and the forced turn disappears.

This is a computer-assisted result on a synthetic example. Download the HTML file and open it offline. Select the two nearby forecasts. The evidence panel replays recorded runs. The rest of the slider uses exact arithmetic on the recovered costs. The separate [proof attack](BOUNDARY.md) found a sharp distinction between counting disjoint uses and counting different words.

## Three different questions

**Can a machine learn when to do it?** Yes, in a constructed environment where the past is informative. We used two worlds with the same overall frequency of long orders. An earlier run of 28 or 36 batches predicts a long order with probabilities 90% and 10% in one world, reversed in the other. We supplied the signal, possible durations and legal plans. The guest counted outcomes, estimated probabilities with one pseudo-observation of each outcome, selected the least expensive expected plan and executed it. It did not discover the signal or invent the route library.

The [exact experiment](ODDS.md) first used a supplied route. [All routes](REVERSAL.md) were then opened as a post-result challenge. The starting box is held fixed before the first B batch. The controller denied history knows the population frequencies, pays the same trades and may choose any causal plan. The expected costs include the earlier work, the new order and 24 returning batches. We enumerate the binomial training counts for each cue using rational arithmetic. These numbers have no sampling interval under the stipulated law. They are not measurements from the six illustrative hardware forks.

| Information at decision | Expected presses, supplied route | Expected presses, all routes |
|---|---:|---:|
| Full future | 24,302.50 | 24,291.00 |
| True conditional probability | 24,356.60 | 24,337.90 |
| Sixteen training examples per cue | 24,358.81 | 24,338.76 |
| Optimal without cue | 24,483.00 | 24,471.50 |
| Uninformative cue in training and testing | 24,492.28 | 24,490.04 |
| Relationship reversed at test | 24,780.02 | 24,707.29 |

Access to the learned cue saves 132.745 presses on average in the unrestricted problem, about 0.54% relative to the best blind controller. When the correlation reverses, the learner loses 235.789. A static box selected separately for each entire cycle with hindsight averages 24,945.6 or 24,958.4, depending on the world. A single, programmable design can incorporate the very policy under study. Beating a fixed configuration does not imply beating that design.

**Does the same idea help on new streams?** In a separate, earlier experiment we froze [the protocol](PROTOCOL.md) at 7d803d9, then [code, probabilities and stream digests](freeze.json) at 5fc8cb3 before running the test. The guest and Python independently estimated switching probabilities and computed the same 272 decisions. At each of 384 epochs it could stay or move one step along a known route. It could change direction. The score counts one normalized batch and a fee of one per move. The fixed alternative gets the entire stream in advance. The 95% descriptive intervals resample 32 whole streams 10,000 times. This is one synthetic family. These are neither independent parent lineages nor an external preregistration.

| Contrast, saving relative to comparator | Mean | Paired interval | Wins / ties / losses |
|---|---:|---:|---:|
| Best unchanged dictionary | 1.889% | 1.481 to 2.309% | 30 / 0 / 2 |
| Follow the current job immediately | 0.006% | −0.020 to 0.035% | 14 / 0 / 18 |
| Best unchanged, same jobs shuffled | −1.593% | −2.119 to −1.135% | 0 / 1 / 31 |
| Best unchanged, short runs only | −2.645% | −2.758 to −2.527% | 0 / 0 / 32 |

The tuned fixed delay chose zero on training. The memoryless rule also follows immediately. The learned rule took 545 moves that raised the cost of the current job, across 1,948 trades and 94 completed crossings. Blocking worsening moves trapped it at the initial box. On seed 51007, 374 of 384 batches favored the other end. Starting there for free cost 89,248, the learner paid 89,833 and even a prophet on the route paid 89,660. At seed 51027, the learner made eighteen changes and never crossed. On the natural streams of this generator, willingness to lose mattered much more than learning.

**Did it beat one-shot hardware?** No. On the same PicoRV32 core we measured both endpoints and the learned program from the same checkpoint per stream. The initial version lost to the better endpoint every time. Then the Mac [compiled the same decisions](COMPILE.md) into a state machine with thirty states, using a table learned on the guest. Direct assembly also replaced the fixed control loops. Ordered custom operations, inputs and outputs matched across implementations after removing PC and time. The stronger permanent circuit had its own core build, could perform any of the 24 known jobs directly and needed fewer logic cells. It won every time. The table is in simulated cycles at a common target of 25 MHz. The guest served **four** batches per epoch, charging all resident writes including initialization, decisions, dispatch and output. Positive percentages denote lower cost for the learner.

| Comparison | First implementation | Compiled | Mean compiled saving | Wins / 32 |
|---|---:|---:|---:|---:|
| Learned total | 147,614,659 | 144,483,780 | | |
| Faster fixed endpoint selected per stream | 145,293,115 | 145,041,801 | 0.382% | 27 |
| Immediate movement | unmeasured | 144,485,804 | 0.0015% | 14 |
| Permanent circuit | 126,681,673 | 126,623,977 | −14.104% | 0 |

The compiled comparison reused the streams. It is an explanation, not new confirmation. The paired interval against the endpoints was 0.252 to 0.516%. Against immediate movement it was −0.0065 to 0.0103%. The arithmetic mean of stream fractions differs from a ratio of totals. Training took 21,617,437 guest cycles. The endpoint saving was only 558,021 cycles, leaving a 21,059,416-cycle loss when trained once for the study. At that mean rate, training alone would take 1,240 similar streams to recover against the endpoints. No finite break-even exists against the permanent circuit for positive extra cost. Host compilation, placement, loading a checkpoint, transfer of a table and physical deployment are outside this guest-cycle calculation. A comparison of total deployment cost to native software has not been made.

## Why the fixed press comparator is exact

Let h and l be the aggregate frequency per square word and per spare, respectively. Here h ≥ l. Upgrade private fragments to full stamps. Any set of shared labels is one of 256 subsets. For each, fill the other slots by the largest residual whole-word savings. The program repeats this search for every stream and checks that the best endpoint agrees. For a direct bound, price a slot at 3l. If one or two ends of a square word are selected, the potential credits from dropping it are a = max(0,3l − 2h) and b = max(0,3l − h). An untouched word gives zero credit. Since b ≥ 2a, the 4s incidences of s labels earn at most 2sb. After the label charge, the gain is at most s(2b − 3l). Its maximum over 0 through 8 is achieved at no labels, or all labels plus all spares if positive. This proves optimality in presses, with no guarantee of optimal cycles over arbitrary programs.

## Where the cost came from

Each letter is an eight-state permutation. The generator rejects identity and collisions among all legal substrings. The guest maintains a separate evolving state per job. A trade replaces one 24-bit lookup table holding eight three-bit outputs. The permanent circuit hardwires all full word functions. Both use the same 32 KiB memory and PicoRV32 interface. This is a small surrogate for finite-state work with enforced sequential steps. A more aggressive compiler could combine repetitions, potentially erasing gains. The generated job library and plan search are host work. There is no physical partial reconfiguration and no claim that the guest discovered a successor processor.

The original memory inference consumed 17 blocks, over the limit. Disabling that inference used 2,426 combinational cells, over the limit of 2,400. Six-bit indexing with full-width legality checks gave 2,264 logic cells and 512 registers for the bank versus 2,126 and 508 for the permanent design. Both used 16 memory blocks and no DSPs. The minimum estimated frequencies across placement seeds 7, 19 and 41 were 80.22 and 77.61 MHz on ECP5-25K, CABGA381, speed 6. These are route estimates with unconstrained external pins. No physical measurements. The two-step SAT contract checks decode, direct lookup and a same-slot read immediately after a write. Arbitrary earlier memory contents are outside that proof. The guest initializes all slots. Each circuit failed its deliberately corrupted proof as required. The trace monitor checks issue and retirement, operands, destination, result and the cycle counter. The Python oracle checks every operation against a shortest printing and the underlying single-letter transitions. The abstract press model, simulated guest, measured host time and any future board test are distinct ledgers.

## Replay

Run from the repository root. The analytical checks need Python 3.10 or later and a C++17 compiler. The original run used Python 3.14.6 and Apple Clang 21 on an M4 Pro Mac with 24 GiB. Hardware also needs the [local setup](../shared/reproduction.md), Zig 0.14.1, Verilator 5.055 devel 82c52b78e, Yosys f91aacab1 and nextpnr-ecp5 0989c9d4. The simulator and local project toolchain are reused. No external compute. A full new hardware run writes about 2.6 GiB plus caches. Keep at least 5 GiB free before starting. Serial jobs have timeouts and atomic completion records. Use a fresh TAG for a new job or the same tag to resume matching stages.

| Command | What it does |
|---|---|
| `make crossing-audit` | Refit the frozen policy, recalculate the three panels, check evidence, solve both route graphs and terminal variants, test counts, faults and demo |
| `make crossing-raw` | Also decompress and replay the archived instructions from all 288 service runs |
| `make crossing-live TAG=recheck` | Build and route both cores, check all training counts on the supplied route, execute six matched pairs and compare to saved hashes |
| `make crossing-full TAG=recheck` | Also train on the guest and replay all 32 test streams in both implementations |
| `make crossing-paper REPORT_PY=python3` | Regenerate the HTML and five-page note from saved observations and audit printed cells, using ReportLab 4.4.10 and pdftotext |

The [clean directory log](reproduction.log) records a fresh export at d4cd56f with only the local toolchain linked. In 235.2 seconds the full hardware command matched six paired forks and 288 service traces. This was same-host reproduction. The later terminal variants, display and paper were tested separately. The [cycle table](cycles.json) includes host subprocess totals and peak process RSS. They exclude orchestration and waiting between runs. Raw data in [the main archive](evidence.zip) and [paired forks](forks.zip) include commands, attempted mappings, proof logs, routes, guest binaries, checkpoints and transactions. A transaction consists of seven little-endian 32-bit words for issue, retirement, program counter, opcode, two arguments and result. [The decoder](archive.py) reverses a byte-column transpose and XZ compression. Local tool paths are redacted and native host binaries excluded. Digests cover the distributed archives.

## Skeptical review

The strongest objection is that the choice of jobs favors a permanent implementation. That is exactly the alternative that won. The reverse objection matters as much. Constraining a one-shot designer to sixteen equally priced entries makes it artificially weak against a program allowed to adapt. Another concern is that the phase clue was designed to be useful. Reversing it produces a larger loss than the original benefit. The exact jump is sensitive to timing, trade price and the two possible durations. Both solvers share the same assumptions. The key missing evidence is an independent mathematical review and a task with naturally occurring persistence, new operations unknown at design time and a fixed programmable comparator under the same area and information limits. None of this establishes recursive improvement, priority or compounding.
