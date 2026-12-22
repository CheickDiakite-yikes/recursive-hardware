# Pulse II · Building only the final circuit saved time

[Read the illustrated report](../output/pdf/pulse-ii.pdf) · [Download the offline experiment](https://github.com/CheickDiakite-yikes/recursive-hardware/raw/refs/heads/main/edgepulse/lab.html) · [Inspect a run](results.json) · [Read the review](REFEREE.md)

The first drawing Pulse used to compare new rules was an eight. It
differed from the reference eight in seven squares. Could a processor
do a better job of reading handwriting if it looked at pairs of squares
as well?

We gave a simulated processor eight ways to pair the squares. It chose
one new pattern in each of four rounds. The winner of the first round
got 91 of 128 drawings right, just one more than the runner-up. We built
a circuit for the winning pattern and let it help choose the next one.

### What did we gain by rebuilding?

Each new circuit saved 3.072 milliseconds on the next search. Building
it took seconds. We tried letting a programmable processor change its
settings after each choice and building only the final circuit. It made
exactly the same choices in the same order. The files for configuring
the final chip, memory, saved processor state and record of the final
run matched byte for byte. Building once saved **36.34 seconds on Optical
Digits and 41.48 seconds on Semeion** under the same assumptions after startup.

Once both routes reach that identical circuit, a million more drawings
would take the same time on either one. To earn back its cost, an early
circuit would have to do enough useful work **before we replace it**.
We gave it just 32 drawings and one more search.

### Did speed tell us anything about accuracy?

We replaced every drawing and reference picture with an empty grid.
We set every answer to zero. Every pattern got a perfect score. Even
though Pulse could no longer tell the patterns apart by accuracy, each
new circuit still saved exactly 76,800 clock ticks on the next search.

We [checked the timing](ticks.json) of all 1,280 comparisons in each
search. The new circuit cut out work that took 60 ticks per comparison.
Rewriting the program reduced that advantage to 39 ticks. We checked
69,120 matching instructions per program across the nine paired searches.
The saved time tells us how much work the processor skipped. To tell
whether it picked better rules, we had to check its answers.

### Would we build even one custom circuit?

Open `lab.html` locally. Compare the real handwriting with empty grids.
Then use the slider to estimate how many drawings a custom circuit would
need to read before it saved time over keeping the programmable processor.
The answer [depends on the program](TERMINAL.md). The demo replays recorded
searches. You can also change switches and test a faulty reply in your browser.

## Scope

This is an exploratory, fixed-work study of a simulated processor on
two previously used handwriting collections and one synthetic control.
One ordered history per collection. The [protocol](PROTOCOL.md) and
[inputs](lock.json) were committed in [4871b7e](https://github.com/CheickDiakite-yikes/recursive-hardware/commit/4871b7e)
before these measurements. We required two consecutive paid marginal
wins, at least 5% lower total time than the fastest eligible fixed
alternative, and success on the accuracy gates on both histories.
**No transition paid for itself.** We do not have a race to discover
a useful successor by a common deadline, an estimate of independent
lineage variability, a physical board run or a proof about all designs.

### What the processor designed

Each picture has eight rows of eight bits. The closest of ten digit
templates wins. Start by counting mismatches. A layer pairs each bit
of the first half with one in the second. It adds another point for
each pair with exactly one mismatch. For layer k the partner of i is
i XOR k in the other half.

We supplied eight such matchings. An RV32I [guest](guest.c) tried
every unused matching, counted correct answers and picked the best
one, breaking ties by index. The Mac [generated RTL](hardware.py)
from the guest's output and verified, integrated and routed it. The
new processor executed the next search. This is a choice of connections
in a small grammar. The machine did not invent the grammar, the search
algorithm or the programmable rival.

A [comparison of four scores](EDGES.md) separates every nonempty choice
from any additive score on the original pixels. We give examples with
256 different decision rules and with just one, using distinct templates
in both. Scores alone cannot tell these cases apart. The old count
instruction can emulate the new score on transformed words. A new
programmable circuit fits the entire choice set on the same device.

| Input | Four layer choices | G0 correct | G4 correct | Pooled four-layer rival |
|---|---|---:|---:|---:|
| Optical validation | 2, 1, 0, 5 | 128 / 152 | 127 / 152 | 127 |
| Optical test | 2, 1, 0, 5 | 1,395 / 1,797 | 1,397 / 1,797 | 1,390 |
| Semeion evaluation | 0, 3, 5, 6 | 230 / 312 | 216 / 312 | 216 |
| Blank control | 0, 1, 2, 3 | all tied | all tied | inapplicable |

Each round begins with 32 service images without labels, followed by
128 labeled design images. No evaluation labels enter guest RAM. The
pooled selector saw all 512 design rows up front and evaluated all 70
four-layer masks. It is a quality comparison with extra information.
The G4 rule had to improve strictly on G0 and finish within two percentage
points of that selector on every evaluation. It failed on Optical
validation and Semeion. On the Optical test, 126 predictions changed.
G4 fixed 44 errors and introduced 42. Five thresholded test inputs had
appeared in design and one in validation. Semeion has no repeated
design inputs in its evaluation. Neither split guarantees new writers.

### Which comparison answers which question?

* Restore the same saved state and change the mode at the first input
  read. Compare the installed instruction with a byte-table software
  path, the original count instruction and an identical-path sham.
  Within each fork, compare the entire ordered output to an [independent
  oracle](oracle.py) that builds a longer binary vector. Check PCPI
  operands, values, stalls and retirement. Disabled software retires no
  custom instruction. [Harness](../pulse/bench.cpp) · [Checker](check.py).
* Keep the immediately preceding circuit and the same accumulated
  choices. Run on the same window. The physical circuit changes between
  runs. This measures one more installed layer, separate from having
  fewer candidates left. The three marginal savings on each history
  were 3.072 ms each at 25 MHz. The three net effects on Optical were
  −11.16, −8.63 and −16.52 s after charging the corresponding build.
  On Semeion they were −8.02, −7.32 and −26.11 s.
* Give the original processor a [better loop](paired.py). It can count
  two missing layers together. The observed margin shrinks to 49,920
  cycles even when a single layer is missing and pairing is impossible.
  On Optical the previous circuit gained 16,417 cycles and the newest
  lost 10,463. Loop specialization and code layout matter. Keeping G0
  across four windows really does allow pairing. Search then saved
  151,428 cycles on each digit history, including the other loop changes.
* Give the static design equal access to all matchings, a writable
  selector and room to optimize its program. It performs the same choices
  online with a single built processor. The one-cycle version with a
  complete score and four candidate counts used 2,729 cells, over budget.
  A version with two partial scores fit in 2,355. [Packed arithmetic](race.c)
  compares four candidates in parallel. [A second hardware phase](serial.py)
  returns the whole score and four counts with a one-cycle wait. That
  variant uses 2,303 cells and 467 registers. These later interventions
  change the program and the interface. They do not isolate either effect.

### The cost of four rounds

| Schedule after startup | Optical | Semeion |
|---|---:|---:|
| Rebuild at every choice | 87.20475 s | 51.83078 s |
| Just the four packing jobs | 1.12255 s | 0.99311 s |
| Just the rebuilt guest | 172.970 ms | 172.941 ms |
| Fastest original fixed processor | 178.701 ms | 178.671 ms |
| Same split hardware with packed comparison and revised check | 48.407 ms | 47.786 ms |
| Later two-phase fixed processor, three verification reads | 44.331 ms | 43.713 ms |
| Native Mac, resident data | 6.063 µs | 6.094 µs |

The three-read policy tolerates one bad verification reply. There is
also a lower-assurance one-read variant. The [comparison](comparison.json)
contains all three policies and separate service, search, wait and
installation counts. These improvements came **after** the original
comparison. Even a free rebuild leaves the original guest slower than
the later fixed program. Giving the rebuilding arm free computation,
proof, synthesis and routing also fails. Packing alone costs more than
the complete fixed history. The latter argument only requires two
entries of the table and does not depend on a particular synthesis time.

We priced serial deployment at a common 25 MHz. The initial circuit
and program are ready. Charge each new hardware description, proof,
mutant and replay, synthesis, placement, routing and packing on the Mac
at seed 7. Add the simulated processor cycles including a full 8,193-cycle
memory load per start. The fixed core runs continuously. G4 receives its
image. Its subsequent service test falls outside the four rounds. With
startup, the rebuilt and two-phase totals are 92.21 and 11.75 seconds
on Optical, 56.84 and 11.75 on Semeion. Clock estimates at placement
seeds 7, 19 and 41, plus transfer prices at 1, 10 and 100 MB/s for
the new bitstreams, appear in [results](results.json).

The base case grants zero board transfer delay. Programming downtime,
physical I/O, host orchestration between stages, energy, labor and
offline method development are unpriced. Simulator build and execution
belong to the host research ledger. The primary stage recorded 244
child commands, 454.86 seconds summed wall time, 131.33 seconds for
building and running simulators and 306,659,328 bytes peak reported
by any one child. The [native program](native.c) uses Apple Clang 21
at -O3 and NEON. Times are medians of 16 warm batches of 64 histories,
including expansion and decisions, excluding process launch, file I/O
and initial template fitting. [Native receipts](host.json).

### Verification and mistakes

Whole PicoRV32 cores with 32 KiB RAM target ECP5-25F CABGA381 speed
grade 6 with hypothetical pins. Limits are 2,400 combinational cells,
650 registers, 16 block memories and no DSP. Every eligible placement
must meet 25 MHz. The estimates do not measure silicon. The [proofs](hardware.py)
compare instruction logic with a second specification, including
[selector behavior](fold.py) and the [two-phase transition](serial.py).
A deliberately damaged implementation must yield a witness, replayed
in Icarus. The full processor check is a simulation. No unbounded proof
of the CPU or post-route implementation is claimed.

A count-only installation test missed equal-size swaps. We found
[optimal questions](PROBES.md) for a stable setting accessed through
the full score byte. One read verifies an order and two identify an
unknown setting. With one arbitrarily corrupted byte, three and four
reads respectively are necessary and sufficient. The guest checks a
known order. The Python decoder identifies an unknown one. A separate
four-bit result counts wrong switches. The [fault experiment](fault.py)
changed replies in software after instruction retirement. All 1,536
one-error decisions were correct. With two targeted changes, the
checker falsely accepted 256 times and falsely rejected 256 times.

The first fit-only pilot wrote the physical selector at address zero
and damaged the program. The corrected version puts it at 0x4800 and
checks the instructions. The 8-design, 2-service pilot used 7 MiB and
11 recorded commands totaling 10.32 seconds with peak 238,813,184
bytes in one process. An early proof timed out. We decomposed the
check and retained explicit negative controls. The review also caught
two holes in archive validation. Replacing RAM and supplying negative
generation time now fail. A mutation test first hit the sham branch
and stopped there. It now explicitly alters the enabled branch.

## Reproduction

From the repository root, replay saved evidence locally with Python
3.10 or later. No network or paid services are needed for this replay.

```sh
make edgepulse
python3 -B -m edgepulse.probes
python3 -B -m edgepulse.check_paper
```

The last command requires Poppler. For a fresh simulation build, use the
[tool setup](../README.md) and a new tag. The Mac used here ran macOS
26.7.4 on an Apple M4 Pro with 12 cores and 24 GiB. We used Python
3.14.6, Zig 0.14.1, Verilator 5.055, Yosys 0.72+34, nextpnr-ecp5 0.11.1
and Icarus. Allow several minutes, a C++ compiler and two GiB of spare
disk. The scripts use one heavy job at a time, command timeouts and
content-checked resumable processor stages. A partial archive export
can require a fresh tag. Exact byte matches depend on tool versions.

```sh
make env
make edgepulse-test
make edgepulse-rebuild TAG=mine
make edgepulse-terminal TAG=mine
make edgepulse-paper REPORT_PY=python3
```

The illustrated paper uses ReportLab 4.4.10 and bundled
[Source Serif](fonts/README.md). The print check compares the typeset results
against the evidence and rejects a deliberately altered number on each of the
15 pages. To regenerate the interactive file, use `python3 -B -m edgepulse.lab --write`. The [manifest](../MANIFEST.md)
maps the commands to the archives. The [repeat](repeat.json) used clean
Git exports on the same Mac with existing tool caches. It matched
16 extensions, 99 checkpoints, 99 transcripts, 9 programs and 48
bitstreams byte for byte. The original price of 87.20 seconds changed
to 83.94 on Optical. Semeion changed from 51.83 to 51.55. Matching
artifacts do not imply identical costs or independent replication.

### Sources and assistance

The original files are preserved under [Optical Digits](../pulse/data/README.md)
and [Semeion](../pulse/data/SEMEION.md) with creator credits, CC BY 4.0
terms and data transformations. See [PicoRV32](../vendor/picorv32.v)
for the processor notice and [prior work](../research/prior_art.md)
for context. Codex and its subagents designed, implemented and challenged
the experiments, checked traces, and drafted the report. Gemini Neon
Extra High in Antigravity reviewed the design, mathematical statements
and draft, and pressed for stronger competitors and negative controls.
Automated review and same-host reruns do not constitute peer review.
