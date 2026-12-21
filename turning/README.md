# The fourth plan

[Read the working paper](../output/pdf/shared.pdf) · [Open the stamp puzzle offline](desk.html) · [Read the proof](PROOF.md) · [Predictions](PROTOCOL.md) · [Data](results.json) · [Evidence](evidence.zip) · [Checksums](evidence.sha256)

The machine found a plan worth 3,392 points on the fourth try. It spent another 52 tries making sure. We wanted to know what it would cost to know sooner.

## Read the paper with a pencil

Pages 1–8 tell the story. Pages 9–16 give the methods, evidence and limits. Download [desk.html](desk.html) and open it in a browser. No server or network is needed to make the trades. The graph shows a possible sequence, and the press totals are recomputed in the browser. Each evening has the same 127 cards.

A printer starts at 223 presses and can finish at 222. Every sequence of one-for-one trades to a better box must visit a box requiring at least 245 presses. The [sixteen trades](boxes.json) attain that peak. The 22 extra presses are the worst temporary cost, not a sum over evenings. This result concerns printing in the specified mathematical model. The chip experiment below did not experience a measured 22-cycle barrier.

The [proof draft](PROOF.md) gives a sharp bound on swaps for three-letter words. For four letters each pair can appear in only four different words and a gain can still require changing every stamp. A separate existence proof gives a temporary cost that grows at least linearly while the final gain remains a fixed fraction of the initial saving. It uses large graphs and should be independently checked. The distinction between being forced to replace many entries and being forced to do worse along the way is essential.

The [all-cuts checker](distance.py) and [counting program](boxes.py) take different routes. The first eliminates dominated stamps. The second considers every useful substring and every possible box, using exact integer counts grouped by shared choices. The second checks the examples directly. Neither computer check proves the general theorem.

## Three different comparisons

1. **The original fork.** Replaying [the original records](../shared/README.md) shows scores of 3,392 at positions 4 and 31. The three largest stand-alone contributions sum to 3,392. The program retained the first maximum. The original hardware effect was 1,408 simulated cycles. Its successor missed the 1% gate.
2. **Paying for the ceiling.** Two software builds of [the same new selector](guest.c) ran on the original extended model. Each received the same packed data. Hardware remained unused. With score logging on, complete enumeration cost 19,613 cycles and checking the bound cost 4,810. Without the intermediate stores they took 19,200 and 4,761. On an overlap control where the bound is unreachable, the latter lost 607 cycles with or without logging. These measurements include code layout differences. The old time stamp for proposal four was never used as a measured stopping time.
3. **Two new interventions.** We profiled the stopping program on the strict 15-word job and gave it its own counts. The Mac extracted, grouped and verified the circuits. The simulated program built the list, scored the plans and returned three definitions. We installed the strongest individual contributor among them and repeated. Each time the latest addition was available on the same core in both paths. We kept earlier instructions enabled on both sides of the marginal comparison.

| What the program selected | Number of plans tried | Software only | Earlier additions only | All so far | Direct scan |
|---|---:|---:|---:|---:|---:|
| First shortcut | 16 of 56 | 7,957 | 7,957 | 7,957 | 835 |
| Second | 10 of 35 | 5,630 | 5,630 | 5,478 | 755 |
| Third | 20 of 20 | 7,664 | 7,380 | 7,220 | 679 |

All times in this table are guest cycles to return a scored plan. Attempts are reconstructed from the deterministic order and stopping condition. Intermediate scores were suppressed in these timed builds. The first two additions ran 32 and 40 times respectively before the first output of the searches for the next instruction. Their total use counts in those searches were 38 and 40. The profile changed each round. Comparing 5,478 to 7,220 does not measure an effect of hardware.

| Installation | Job | Reversed | Incremental saving on job | Logic cells | Slowest of three estimates |
|---|---:|---:|---:|---:|---:|
| Base | 1,771,889 | 1,771,984 | — | 1,956 | 78.23 MHz |
| Shift right then mask | 1,623,477 | 1,623,572 | 8.376% | 2,032 | 77.32 MHz |
| Shift left four and add | 1,610,197 | 1,610,292 | 0.818% | 2,094 | 78.56 MHz |
| Invert, take the top bit and add two | 1,610,077 | 1,610,172 | 0.00745% | 2,115 | 79.06 MHz |

Only the first installation cleared 1% on both jobs. The staged searches used 20,655 cycles versus 21,251 if all hardware was disabled during selection. The first winning set already specified the final three functions. Applying that set at the original addresses produced the same instruction words as sequential installation. Selecting once cost 7,957 cycles. An even simpler [guest scan](scan.c) took 835 using a host check that the six input groups shared no pairs. That check is outside the scan time. The counts supplied to both were identical. At the common 25 MHz, the staged program has higher setup cost and no saving per use over its fixed counterpart. There is no finite payback for extra positive setup cost.

All four builds fit the original caps at seeds 7, 19 and 41. We checked each combinational contract against the source instruction words, used a low-bit fault in positive-depth builds, verified the logged operations and reconstructed the outputs with separate dictionary and mask solvers. The full verification is bounded by those checks. PCPI transactions, layout estimates and recurring arithmetic in a small selector cannot establish speed on a board, a novel instruction set or a self-sustaining improvement process.

## Rebuild from the repository root

```sh
make turning-audit
make turning-full TAG=fresh
make shared-paper REPORT_PY=python3
```

The first command uses Python only. It verifies the shipped archive, paper examples and standalone illustration, and reruns the census. The second uses the [pinned local toolchain](../README.md#commands-and-dependencies), builds the actual guest and four cores, exercises the fork, reroutes them and checks the resulting table. Use a fresh tag for changed inputs. The last command also needs ReportLab 4.4.10 and pdftotext. The [paper ledger](../shared/claims.csv) maps claims to pages. To regenerate the HTML from a checked example, use `python3 -B -m turning.demo --write`.

The recorded runs used an M4 Pro laptop, 24 GiB, macOS 26.7.4. Dates are UTC. Protocol commit 37368e4 preceded the new programs and computations. The original commands used `python3 -B -m turning.study runs/turn-run` in the project tool environment followed by `python3 -B -m turning.audit --export runs/turn-run --write`. The exporter is for a new archive only. The public copy excludes native executables and normalizes local paths in text logs. The 103 recorded child commands took about 68 seconds in aggregate and the largest child peak was about 233 MiB. The run directory occupied 39 MiB. These figures omit Python orchestration, independent censuses and previously installed dependencies. Each folder’s events.jsonl retains separate build, proof, routing and simulation costs. The simulation timings are host costs only.

A fresh copy at 5cfa91c reproduced the numerical hardware table with the same local tool installation. The presentation and additional audit checks followed that run. The added paper illustration and peak proof are retrospective. The study is exploratory, with one program, one training problem, its reversal, no blind test and no other research group verifying it.

## What went wrong and what remains

* A first compilation emitted unsupported call instructions. We padded the item record to 16 bytes and forced the small counting function inline. The validator subsequently accepted the guest without relaxing its instruction checks. Layout can affect all timings.
* The first four-letter formula treated spare stamps as unlimited. The literal test disagreed at seven selected labels on the small uniform square. The [corrected derivation](PROOF.md) retains a full word when the stock of spares runs out. The original +1 prediction becomes zero.
* The sixteen-step path was found by search and subsequently checked by a different calculation. We proved its peak using a necessary intermediate count. An unsuccessful search alone would not have proved optimality.
* The most important scientific objection is that these profiles are separable. A new study should use real programs with overlapping candidate sites and a cost for circuit area. A graph that frustrates local swaps could be easy for an optimizer that changes everything at once. Neither lemma implies that sequential redesign should win.
