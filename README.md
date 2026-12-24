# Can a processor help design its own successor?

**[Read the complete 44-page paper](output/pdf/successor-full.pdf)** · [What we checked](flagship/REVIEW44.md) · [All 14 studies](flagship/STUDIES.md) · [Reproduce it](flagship/README.md) · [Storage and recovery](STORAGE.md)

**[New five-page study](output/pdf/compound.pdf)** · [Evidence and limits](compound/README.md) · [Reproduce the predictions](compound/REPLAY.md)

Can a computer use one invention to find the next? In our simulation,
giving a processor its own shortcut helped it meet two more deadlines
in 96 searches. A processor built once to run every allowed rule met
four more than that. The shortcuts helped repeatedly. We found no
compounding advantage after paying to rebuild.

The full paper follows that result from a ring of eight lights to a
misread digit and the cost of building a circuit. It includes the
complete earlier study, the revised scheduling experiment and a separate
proof about how far a design can have to fall behind before it improves.

## When does it make sense to build now?

Imagine a scanner with 50,000 batches waiting. Another 200,000 are on
the way. If they come together, build now. Split them evenly across
two deliveries and it pays to wait. The reason is a limit on switching.
The scanner can temporarily return to its programmable processor during
just one build. It needs that chance most during the last build.

[Try the delivery experiment offline](https://github.com/CheickDiakite-yikes/recursive-hardware/raw/refs/heads/main/flagship/delivery.html).
Choose **One delivery**, **Split in half**, then **Split, two returns**.
The amount of work stays fixed. Each batch contains 32 drawings.

The [proof](journal/RETURN.md) covers every possible size and timing of
the two later deliveries. Starting on the programmable processor, building
now wins for every delivery in all 20 cost tables from 129,807 batches
onward with one temporary return, or 24,562 with a return at each build.
Those numbers assume the processor can keep reading from memory while the Mac
builds. We include each file transfer and memory load. We have yet to
measure the cost of switching a working device with live data.

Hold the deliveries fixed instead. In a [test on 1,152 new drawings](journal/windows/README.md),
we asked what happens if the machine can borrow the programmable circuit
zero times, once or twice. The best first choice was to build, then wait,
then build again. All 120 related calculations agreed at the recorded
prices. Limiting every circuit change removed the double reversal. A
[failed prediction at a different price](journal/windows/pressure.json)
shows why a machine designer needs to measure both delays. The timing
comes from 216 short simulations. We projected the long jobs.

[Try both delays](https://github.com/CheickDiakite-yikes/recursive-hardware/raw/refs/heads/main/flagship/pause.html)
from page 28. A pause or two extra switching charges can each leave
the early builder ahead. Together they can make it lose. The
[joint proof](journal/windows/JOINT.md) gives an exact test, including
a later delivery that realizes the worst case in this model.

The [printing proof](bridge/CUT_BOUND.md) answers a different question.
With no spare place, can we reach a better design by changing one piece
at a time without losing much along the way? In one box of 1,440 stamps,
every path to saving one press first costs at least 1,115 extra presses
on the same order. The printer is a mathematical model. Its numbers
do not predict a processor's speed.

## Focused scheduling study

**[When is a faster circuit worth the wait?](output/pdf/when.pdf)** · [Methods and data](journal/README.md) · [Review](journal/REVIEW.md) · [Independent arithmetic checks](output/journal/evidence.zip) · [Figures](output/journal/figures.zip)

A simulated processor chose rules for reading handwriting. Building
each new rule into a circuit saved about **2.67 milliseconds** on the
next search. Preparing the file took seconds. We measured 40 builds,
priced 34 ways to run the complete job and asked when reading between
searches could repay that delay.

Page 10 holds the amount of work waiting now and the total work fixed.
The timing of the next delivery can reverse the best decision today,
even when each circuit takes the same time to build. That example
assumes nearly all construction can overlap with reading and permits
one switch per round. Allow an extra return to the programmable
processor during each build and that particular conflict disappears at the recorded prices.

This 13-page article is an exploratory systems study. The long workloads
are projections. No physical board, outside replication or journal review.
Run `make journal-audit` for offline replay.

## Original edition and interactive demonstration

**[Read the original 28-page edition](output/pdf/successor.pdf)** · [Download the interactive figure](https://github.com/CheickDiakite-yikes/recursive-hardware/raw/refs/heads/main/flagship/figure.html) · [Reproduce the results](flagship/README.md) · [Read the full-paper review](flagship/READER_REVIEW.md)

A simulated processor chose a circuit that helped it find the next
one sooner. Across 96 searches, software produced 82 useful answers
by the deadline. Using the circuit raised that to 84. A programmable
processor that could run every rule reached 88. It finished first in all
264 full searches in the sequences that passed three rounds of checks.

**When should it build?** On two handwriting collections we tested
eight schedules with the same final circuit. Waiting until the last
choice won. If two plans end with the same machine, earlier upgrades
must repay their costs before the last change.

**The program changed who won.** During [review](flagship/READER_REVIEW.md)
we found that only one program prepared a list of rules while we timed
reading. We ran a [new test](flagship/matched/README.md) with the same
drawings and three ways to record a score. With each processor's best
tested routine, the custom circuit went from slower to faster in all
nine batches. Pages 15 and 24 show what changed. The [follow-up
experiment](journal/README.md) measures those routines inside complete
jobs, including the cases where the circuit lacks a rule.

The paper brings together 14 reports, a new comparison and a separate
mathematical study of changing a design in limited space. The processor
results combine simulation and measured preparation times. We have no
physical-board result or evidence of compounding after costs. This is
an interim report open for review.

## Pulse II · Building only the final circuit saved time

[Read the illustrated paper](output/pdf/pulse-ii.pdf) · [Download the offline demo](https://github.com/CheickDiakite-yikes/recursive-hardware/raw/refs/heads/main/edgepulse/lab.html) · [Methods](edgepulse/README.md) · [One build or four](edgepulse/TERMINAL.md) · [Verification proof](edgepulse/PROBES.md)

We asked a simulated processor to improve how it reads handwritten
digits. After each of four choices, we built a circuit to carry out the
new rule. **Each of the first three circuits saved about three milliseconds
on the next search. Building it took seconds.**

What if we let a programmable processor change a setting after each
choice and build only the final circuit? On both collections of handwriting
it made the same choices in the same order. The final chip configuration
files matched byte for byte. Building once saved **36.34 seconds on Optical
Digits and 41.48 seconds on Semeion** in our model after startup.

Could the search get faster even when there was nothing to learn?
We erased every drawing and gave every example the same answer. All the
rules tied. The search still sped up by exactly the same amount because
the circuit replaced a calculation on every drawing. On real handwriting
the new rules fixed some mistakes and introduced others. Accuracy fell on
two of the three checks.

This exploratory report combines measured build times on a Mac with
simulated execution at 25 MHz and assumes zero time to transfer files
to a board. The savings did not compound. Run `make edgepulse` to check
the archives offline.

## Pulse · The eight that became a one

[Download the offline workbench](https://github.com/CheickDiakite-yikes/recursive-hardware/raw/refs/heads/main/pulse/studio.html) · [Read the illustrated report](output/pdf/pulse.pdf) · [Circuit kit](pulse/pulse-kit.zip) · [Methods and source](pulse/README.md) · [Replay](pulse/reproduction/README.md)

Draw a digit, watch a simulated processor decide which rows to remove, then
try to break the smaller circuit by changing a single pixel. **The exact
compiler kept 35 of 64 pixels on one handwriting model and 60 on another.**
The two reduced classifiers preserve every decision of the originals,
including their mistakes. An independent checker follows the actual wires
before FPGA mapping.

The four processor rebuilds lost to a single writable circuit. A small
timing advantage even survived replacing every input with zeros. That
control changes the interpretation of the result. See the [review](pulse/REVIEW.md)
or run `make pulse`. A clean [rebuild](pulse/reproduction/comparison.json)
matched 68 checkpoints, 68 transcripts, eight firmware images and 21 bitstreams.

## Earlier compression studies

[How much did the clever part save?](analysis/FRAMES.md) We encoded and read back the same circuit data with simpler rivals. Shorter tables and references saved more bits than adding mixed fragments. This exploratory comparison measures the final file contents only.

## The eighth stamp

[Read the revised paper](output/pdf/eighth.pdf) · [Download the interactive replay](https://github.com/CheickDiakite-yikes/recursive-hardware/raw/refs/heads/main/eighth/eighth.html) · [Check the proof](eighth/README.md) · [Circuit results](eighth/RESULTS.md) · [Manuscript review and response](eighth/REFEREE.md)

Two jobs require changing every entry in a box of eight stamps. In one job, **every** route to a cheaper box goes over budget even with a spare place. In the other, **every step** of a particular eight-swap route reduces the price.

* **A sharp threshold.** Start with whole four-letter words. If no pair of distinct incoming stamps serves two outgoing words in a chosen optimal final printing, one spare always suffices through seven changes. At eight, two can be necessary and always suffice. The order costs 852 presses today and 846 after the change. Even the best route with one spare reaches 858. [How a repeated stamp improved the example](eighth/MARGIN.md).
* **A finite guarantee on outside data.** In 12,616 block-and-capacity cases from 20 EPFL circuits, every best whole-word start can reach every global optimum with one spare. Sixteen cases need it. Ties let us move to a different starting box at the same price. The proof counts presses. It leaves the time to plan, write and verify an update unpaid.

* **What changed under review.** Six-letter words already permit failure at six entries. Charging one byte per letter instead of one slot per stamp, the four-letter example needs exactly 36 bytes to move safely from 32 to 22. A cheaper box may differ in just two stamps yet require four moves. Of the 30 saved distant destinations, 29 tolerate every direct swap order. At the other, 9 in 70 orders exceed the initial bill. [Evidence and scope](eighth/REFEREE.md).

The 15-page paper includes both integer tables and a plain-text verifier. Page 15 gives the offline commands. Run `make eighth-audit` with Python 3.10+ and a C++17 compiler. [Commands, raw data and checks](MANIFEST.md) · [Clean rebuild](eighth/receipts/rebuild/rebuild.out). The result concerns a constrained update problem. We have not shown a net advantage from recursive hardware redesign.

## The seventh stamp

[Read the nine-page paper](output/pdf/seven.pdf) · [Download the interactive proof](https://github.com/CheickDiakite-yikes/recursive-hardware/raw/refs/heads/main/seven/seven.html) · [Check the mathematics](seven/PROOF.md) · [See the failed prediction](seven/SENSITIVITY.md) · [Read the review](seven/REVIEW.md)

A printer has seven stamps. It can save a press by trading them all away. The old job takes 2,082 presses. The better box takes 2,081. Even with an extra place to keep a stamp during the exchange, every route costs at least 2,083 somewhere along the way.

**Seven is the first such failure.** For four-letter words, begin with a full dictionary of distinct whole words. Choose any same-size destination that prints for the same price or less. With one atomic replacement per move, one spare slot suffices for every update changing at most six entries. At seven, two can be necessary and always suffice. The proof covers arbitrary positive weights. [A weighted coverage version](seven/COVERAGE.md) explains why the order of the letters matters.

Try **Add one copy of abcd** in the demo. The same step that was one press over budget comes in two under. In all 46 single-copy additions or deletions the win either vanished or became reachable with one spare. [Moving a copy between words](seven/TRANSFERS.md) preserved both the win and the obstruction in 52 of 506 directions. In 22 of those, at least one of the 58 decisive prices changed. The hardware studies below still show no net compounding advantage.

Run `make seven` to check both sides in about two seconds with Python 3.10+ and its standard library. [All commands and clean reruns](MANIFEST.md).

## One empty slot

[Read the nine-page paper](output/pdf/one-slot.pdf) · [Try the barrel shifter](bridge/one-slot.html) · [Inspect the proof](bridge/STAGING.md) · [Check the evidence](bridge/README.md) · [Read the skeptical review](bridge/REVIEW.md)

A piece of EPFL’s barrel shifter takes 62 presses to print in our dictionary model. We can do it in 60. With four stamps, every one-at-a-time route to a cheaper printing passes through at least 65. **Borrow one slot and the same answer fits under the starting limit the whole way.** The four stored frames use 695, 623, 668 and 677 bits, including the borrowed stamp.

That escape has a [general explanation](bridge/STAGING.md). For four-letter words, one spare suffices to install any chosen no-worse dictionary changing up to four entries from an all-whole start. A [different result](bridge/LENGTH.md) explains why allowing a letter pair to occur in three distinct words instead of two can make the required number of changes unbounded. For [large constructed examples](bridge/HARD.md), even starting over with greedy purchases cannot escape the need for extra room or a temporary loss.

The original test on 8,425 blocks of 16 tables found **zero** forced losses. Larger blocks from the same 20 public circuits produced 39. Allowing raw storage removed two. In all 37 remaining cases the spare fit inside the original bit budget, but sending every update took 192,054 simulated ticks against 61,527 for sending the answers directly. Our host planned the updates. These data cannot establish recursive compounding or a faster processor.

Run `make bridge-audit` for the archived checks or `make bridge-full TAG=first1` for the full offline analysis. Open the downloaded HTML file in a browser. [Commands, tools and original runs](MANIFEST.md).

## Six choices left

[Read the illustrated report](output/pdf/six.pdf) · [Download the interactive example](rewire/six.html) · [Inspect the data](rewire/README.md) · [Read the skeptical review](rewire/review.md)

A simulated RISC-V processor designed the connections of its next circuit. We built 18 new FPGA designs and used 17 of them to search for the next answer. Against the strongest fixed machine we tested, every later search saved exactly one cycle per two-step call. **Rebuilding lost 26.52 seconds per complete history.** The savings did not compound. The configuration files are real. Execution was simulated.

One history ended with 2,432,990,670 legal switch settings and only six possible maps. [Why can't two settings that agree everywhere ever separate again?](rewire/CONTRACTION.md) A follow-up distinguished an exhausted machine from a poor choice of questions. In a fresh sample, asking again recovered 33 tasks. [Random retries](rewire/RETRIES.md) would recover 32.98 in expectation at a similar number of comparisons.

We also challenged the earlier clock result. [A single bit can change whether the answer needs the previous invention](rewire/ATTACK.md) while the winning program, final answer, timestamps and memory addresses stay the same. The new example allows alternative ways to express the answer. The values read during setup give it away.

Run `make rewire-all` for the offline checks. Open the downloaded HTML to try the five switches and change the one-bit example. See the [reproduction manifest](MANIFEST.md).

## What the clocks missed

[Five-page illustrated paper](output/pdf/clocks.pdf) · [Try the experiment offline](unseen/clocks.html) · [Counterexample](unseen/IDENTIFICATION.md) · [Evidence and costs](unseen/README.md) · [Internal review](unseen/review.md)

Two simulated machines found different fourth rules. Only one needed its third invention in the answer. We switched their older rules in and out of fast memory in every combination. **The clocks agreed every time.** In one machine the third rule helped make the right answer. In the other it helped reject the wrong one.

Both sides faced functions that could never occur in development. Keeping the earlier rules cost 77 extra cycles on the first job and saved 433 over four jobs against reloading. A fixed processor could choose the same policy and tie. In the primary sample, 83% of the extra savings from using two rules together came from rejected guesses. The experiment found no unexplained compounding.

Run `make unseen-all` to check the logs. Open the downloaded HTML to try all 32 pairs. A deliberate fault can produce a correct table with a false history. Pair 29 also shows a guess that passed twelve examples while failing 28 of 32 possible inputs. These are simulated results, pending independent review.

## One stamp comes home

[Five-page illustrated note](output/pdf/sixteen.pdf) · [Try the decision offline](crossing/sixteen.html) · [Exact result](crossing/REVERSAL.md) · [Proof attack](crossing/BOUNDARY.md) · [Experiments and replays](crossing/README.md)

A machine can learn when to make its next job harder. In one small printing problem **every optimal plan must put back an old stamp before any new information arrives**. With a 60.5% chance of a long order that raises the next batch from 247 presses to 250, plus one for the trade. The need survives removing the instruction to restore the original box. It disappears when the old work never returns.

That is a result about a decision. On a separate simulated processor test the tuned learner beat the faster of two fixed arrangements in 27 of 32 streams before training cost. **A permanent circuit for all 24 known jobs won every time.** Neither recursive compounding nor a one-shot hardware advantage has been established.

Run `make crossing-audit` for the math and archived evidence or `make crossing-live TAG=fresh` to see both possible futures from each of six saved checkpoints. The work is exploratory and awaits independent review.

## The fourth plan

[Read the illustrated paper](output/pdf/shared.pdf) · [Try the sixteen trades](turning/desk.html) · [Check the proof](turning/PROOF.md) · [Replay the hardware experiments](turning/README.md)

The machine found a plan on the fourth try that no other plan could beat. It checked another 52. Could it have known sooner?

We built a program that could stop when the arithmetic ruled out a better answer. Then we asked it to choose instructions for its own use. Twice in succession a new instruction helped it choose the next one. **One search had already found all three.** Installing them together gave the identical finished program for 7,957 cycles of planning, against 20,655 for three searches. A direct scan with a host check took 835 cycles. Only one installation passed the agreed test for usefulness. All runs were simulated.

The paper also follows a printer who has room for sixteen stamps. A new arrangement saves one press a day. To get there one trade at a time takes at least 22 extra presses on the hardest day. A [proof draft](turning/PROOF.md) explains why the number of changes needed can grow without bound when three-letter words become four-letter words. The result is specific to the stated model and awaits independent review.

Run `make turning-audit` for the checks, or `make turning-full TAG=fresh` to rerun the hardware. Download the HTML illustration and open it locally. The first eight pages of the paper can be read without a background in computing.

## When does a shared instruction pay?

[Working paper](output/pdf/shared.pdf) · [Interactive replay](shared/replay.html) · [Mathematical argument](shared/WEIGHTED.md) · [Evidence](shared/README.md) · [Reproduction](shared/reproduction.md) · [Internal review](shared/reviewer.md)

A simulated processor used its first invention while selecting the next one. It finished **1,408 cycles earlier**. All 56 portfolio scores matched the disabled arm. The successor was already in the original plan, and its deployment gain of 0.614% missed the 1% qualification threshold.

The software control suggests a more useful result. When independent blocks have exactly three operations and each definition costs one slot, **a pair needs a third distinct use** to beat private triples under equal weights. With unequal frequencies there is an exact local test for whether any budget benefits from sharing. A simple consequence sped up exact branch and bound in 77 of 80 fresh guest tasks, with a median ratio of 1.19. The full weighted filter usually cost more than it saved.

The follow-up gives reuse a stronger compiler and redesign a fixed hardware challenger. Register aliasing recovered five apparent zero-use cases. A two-shift fixed implementation tied the learned replacement. The common 25 MHz cycle ranking and estimated per-layout time ranking can differ. Nothing here demonstrates compounding or a physical chip speedup.

Run `make shared-all` to verify the evidence offline. Open `shared/replay.html` locally or run `make shared-live` with the [hardware tools](#commands-and-dependencies). The paper, protocol, code and trial-level evidence are public. The work is exploratory and has not undergone independent review.

## A fourth instruction used the first. Software could plan both in advance.

[Five-page working paper](output/pdf/frontier.pdf) · [Full proof](frontier/LEMMA.md) · [Sharp bound](frontier/TIES.md) · [Evidence and replay](frontier/README.md) · [Skeptical review](frontier/reviewer.md) · [Current status](STATUS.md)

A simulated processor used three instructions it had selected while searching for a fourth. The fourth incorporated the first. Turning on the intermediate hardware saved 3,772 guest cycles during staged discovery. On the original processor, a dynamic program reached the same final set of rewrites in **116,843 cycles**, compared with **216,227** for the accelerated stages. Both final implementations took 42,962 cycles on the fixed task. The fourth step was an exploratory follow-up to a three-step comparison.

Why was joint planning possible? For a restricted class of two-input register chains, we give an argument that a greedy rule with earliest-address tie-breaking maximizes removed instructions at every rewrite budget. An arbitrary greedy tie choice retains at least three quarters of that score. A six-word example attains the bound on the simulated processor. This claim assumes fixed execution counts and a charge per site. Sharing a circuit across many sites for one charge changes the problem. The proof has not had independent review.

Run `make frontier-audit` offline with Python 3.10+, `make frontier-quick` to independently check the bound through length ten with C++17, or `make frontier-live` with the hardware tools to replay the nested discovery and a deliberate error.

## Three hardware upgrades led to a design software could choose in one pass

[Read the three-page note](output/pdf/self.pdf) · [Methods and evidence](bootstrap/README.md) · [Skeptical review](bootstrap/reviewer.md) · [Reproduction](bootstrap/README.md#reproduce)

A simulated RISC-V processor found instruction pairs in its own selector. We turned them into circuits and measured how they changed the next search. All three helped locally. The final search took **41,027 cycles versus 42,287** from the same saved machine state. An unmodified processor also recovered every decision by projecting instruction counts onto the rewritten binary.

The stronger control changed the conclusion. One guest pass selected the same three instructions in **86,075 cycles including profiling**, compared with **257,322** through staged selection. The original profile already contained all three winners. Twenty triples tied on the guest score and five failed the area limit. This exploratory pilot identifies a way to test whether intermediate hardware contributed to a design decision. It provides no evidence of compounding.

Run `make self-audit` with Python 3.10+ or `make self-live GEN=1` with the hardware tools. The live demo proves a unit, reproduces a deliberate error and forks a fresh simulator. The [command record](bootstrap/README.md#record-and-artifacts) explains the hardware and software boundaries.

## A software shortcut removes the apparent benefit of switching hardware

[Read the capacity report](output/pdf/drift.pdf) · [Download the interactive replay](https://raw.githubusercontent.com/CheickDiakite-yikes/recursive-hardware/main/output/drift.html) · [Methods and evidence](drift/README.md) · [Study status](research/drift-status.md)

A simulated processor learned which of eight binary filters to accelerate. Across 32 new streams the primary comparison tied. A fixed circuit that served all candidates with zero extra waits fit below the 2,260-cell budget. We then examined the prespecified 2,120-cell comparison, where none of the tested full circuits fit.

| Guest search, 2,120 cells | Fixed | Update after each batch |
|---|---:|---:|
| Score eight filters and refine the best two | 5,849,952 cycles | 5,240,672 cycles |
| Stop after the first screen | 1,733,935 cycles | 1,744,175 cycles |

Before installation charges the full adaptive search saved an average 10.32% of fixed cycles per stream. Most of the savings came from recurring winners. The shorter fixed search removed that advantage and kept all 384 synthetic choices. It changed nine of 36 winners on the handwriting test. The [diagnostic](drift/protocol/diagnostic.md) and [results](drift/tables/risk.json) explain when optimizing this filter family hurts quality.

Run `make drift-audit` to replay the archived evidence offline with Python 3.10+. Run `make drift-live` for two fresh hardware forks with the local tools installed. The guest selects the filter, the host supplies a prebuilt implementation, and hardware changes are costed separately. These experiments establish no compounding or physical-board gain.

## Previous result · 96 paired processor lineages

[Read the nine-page report](output/pdf/ring.pdf) · [Download the interactive replay](https://raw.githubusercontent.com/CheickDiakite-yikes/recursive-hardware/main/output/replay.html) · [Methods and evidence](ring/README.md) · [Status](STATUS.md)

A simulated RISC-V processor used a rule it had discovered to speed its search for a different rule. Across 96 assigned lineages, enabling that instruction saved **9.64% of a 500,000-cycle deadline** on average. The paired 95% interval was 8.78% to 10.46%. A late or rejected successor cost the entire deadline.

| Mapping | Verified G2 by the deadline | Cost over 88 fully admitted chains |
|---|---:|---:|
| Optimized software | 82 / 96 | 123,896,458 cycles |
| Staged hardware | 84 / 96 | 108,576,634 cycles |
| Fixed programmable unit | 88 / 96 | 82,647,507 cycles |

The fixed design won all 264 individual fixed-work searches in that subset. Reducing its width to four output cells per cycle still saved 15.21% over staging. The tasks deliberately reuse earlier rules. The data support a local benefit of inherited computation. They give no evidence that repeated physical redesign was necessary or economical.

Save [replay.html](output/replay.html) and open it locally. Try the adverse case and the hardware stress controls. For a terminal replay use `make ring-replay`. With the [tools installed](#commands-and-dependencies), run `make ring-live` for a fresh proof and RTL replay, `make ring-audit` for independent checks or `make ring-paper` to rebuild the PDF. Cache the fonts once with `tectonic -o output/pdf ring/paper/ring.tex`.

## Earlier three-operation pilot

An exploratory study of bounded processor specialization. A simulated PicoRV32 guest searches Boolean circuits, counts the operations it uses, and proposes one of three instruction forms. A host builds and checks the hardware. Both arms of a replay start from the same saved machine state.

**Interim finding.** An inherited instruction shortened the search in a narrow simulated experiment. A fixed pair of fused instructions beat the staged implementation on every adaptive workload comparison so far. There is no evidence here of compounding or an end-to-end win.

## Offline replication

Python 3.10+ suffices for the archived example. The fixture is one QiMeng output bit. All assignment counts overlap. A shared design error can survive equivalence.

```sh
python3 -B fixtures/qimeng-bit88/check.py
python3 -B tools/check_pilot.py
python3 -B -m unittest discover -s tests -v
```

The two Python paths use bit-parallel enumeration and ordered decision diagrams. To run the Verilog miter with Yosys and Icarus installed, use `python3 -B tools/miter.py runs/local-miter`. Supply an unused directory. The checker proves agreement and then requires a counterexample for a wiring fault and replays it in simulation.

See [fixture provenance](fixtures/qimeng-bit88/README.md) for the earlier generator run and its limitations. Retain attribution and CC BY-SA 4.0 terms for the supplied fixture and derivatives. The symbolic check follows [Bryant (1986)](https://doi.org/10.1109/TC.1986.1676819).

## Original experiment

[Read the five-page interim paper](output/pdf/main.pdf) · [Current status](STATUS.md) · [All pairs](analysis/pairs.csv) · [Hardware](analysis/hardware.csv) · [Prior work](research/prior_art.md) · [Review](research/reviewer.md)

Run from the repository root. Python 3.10+, a C11 compiler named `cc`, POSIX process controls and Make are sufficient for the offline minimum.

```sh
make minimal
make demo
```

The demo checks the evidence hashes, recomputes admissions and prints a concrete decision. On the pinned Verilator toolchain, `make live` builds a fresh simulator, restores a shared checkpoint, and requires all four traces to match byte for byte. Run `python3 -B analysis/demo.py --seed 441` for an adverse case. Use `. tools/env.sh` first and append `--live` for a fresh simulation of that case.

| Adaptive first fork, seed 693 | Cycles through emission | Custom operations | Before 180,000 |
|---|---:|---:|---|
| Inherited population count | 117,664 | 1,260 | Yes |
| Same core, optimized packed software | 183,297 | 0 | No |
| Fixed XOR-count plus AND-count | 112,613 | 1,260 | Yes |

The first two arms chose the same AND-count successor under equal work. Adding it improved the 12-task validation workload by 3.05%. On the next step, adding XOR-count fell short of 2%. Across ten revised comparisons the fixed pair used 582,603 cycles versus 601,247 for the staged path. Those comparisons include one counterfactual branch after rejection. The six first-stage streams yielded just two parent designs. These are descriptive pilots. The study did not measure a physical FPGA or run a locked test. The strongest objection is executable in [adaptive/classifier.inc](adaptive/classifier.inc). A faster software predictor recovers the same instruction ranking while skipping the circuit answers.

### Commands and dependencies

| Command | Purpose |
|---|---|
| `make env` | Check the local compiler and HDL tools |
| `make miter` | Prove fixture equivalence, mutate and simulate the SAT witness |
| `make pilot` | Build RV32I, prove, simulate, synthesize and route eight configurations, with three placement seeds each |
| `make adaptive TAG=trial1` | Resume the pilot and run the revised workloads, software predictors and fixed controls under a new tag |
| `make formal` | Reuse the pilot hardware for a 42-step bounded check and negative witnesses |
| `make audit` | Check the published evidence and rebuild CSVs and schedule estimates |
| `make paper` | Regenerate the tables and PDF from saved evidence without rerunning the study |

Use a new tag for each adaptive replay. The serial pilot verifies stage hashes before resuming and preserves interrupted attempt directories. Keep a run directory tied to one checkout and toolchain. Saved simulators and checkpoints are build-specific. Rebuild from source for a different platform. The archived evidence is immutable input to the audit. New runs stay under ignored `runs/`. See [manifest](MANIFEST.md) for the origin of each artifact. No cloud services are required for the study.

Test host was a 12-core Apple M4 Pro with 24 GiB RAM, macOS 26.7.4, Python 3.14.6 and Apple Clang 21.0.0. The first complete serial sweep spent 117.2 s in recorded subprocesses. The largest reported peak per child was 234.4 MiB. That figure does not measure simultaneous system memory. Reserve about 3 GiB for dependencies and a few hundred MiB for fresh study outputs. The checkout contains no tool installations or host executables.

For Apple Silicon, install Xcode command line tools, Python and uv, then run these commands if the pinned tools are absent. Check the [OSS CAD Suite release](https://github.com/YosysHQ/oss-cad-suite-build/releases/tag/2026-12-20) and [version log](evidence/start/versions.txt) for provenance. Other platforms require corresponding binaries. The suite includes Yosys, Icarus, Verilator, nextpnr, SBY and Bitwuzla. The RISC-V driver is Zig 0.14.1 with Clang 19.1.7. The Python scripts use the standard library.

```sh
mkdir -p .local
curl -fLsS https://github.com/YosysHQ/oss-cad-suite-build/releases/download/2026-12-20/oss-cad-suite-darwin-arm64-20261220.tgz -o .local/oss.tgz
echo '8646351b93f4ab0f1487f81e46dd227c5c934168f02e47c1456b0c7cd5fdf41c  .local/oss.tgz' | shasum -a 256 -c - && tar -xzf .local/oss.tgz -C .local
uv pip install --no-cache --target .local/compiler ziglang==0.14.1
make env
```

For paper builds, install Tectonic 0.17.0. Run `tectonic -o output/pdf paper/main.tex` once with network access to cache TeX dependencies. Subsequent `make paper` uses only the cache with a fixed build timestamp. The original PicoRV32 notice is in [vendor/picorv32.v](vendor/picorv32.v). No project-wide license is inferred from third-party files.
