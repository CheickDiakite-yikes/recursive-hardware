# Reproduction manifest

## Do two shortcuts make each other faster?

[Note](output/pdf/compound.pdf) · [Protocol](compound/PLAN.md) · [Compiler control](compound/BARRIER.md) · [New test](compound/FORECAST.md) · [Full commands](compound/REPLAY.md)

Run `make compound` to reconstruct the timing comparisons, candidate
decisions, 49,344 predictions and cost bounds from public archives.
Run `make compound-proof` for the 288 circuit comparisons and two
counterexamples. Run `make compound-paper` with ReportLab 4.4.10 to
build the illustrated note. These additions preserve the 44-page paper.

## When is a faster circuit worth the wait?

[Article](output/pdf/when.pdf) · [Study and protocols](journal/README.md) · [Price controls](journal/MECHANISM.md) · [Adversarial review](journal/REVIEW.md)

| Command | Outputs and checks |
|---|---|
| `make journal` | Recompute schedule costs, exact intervals, two independent arithmetic checks, parameter bounds and 123 manuscript checks. |
| `make journal-audit` | Add archived build times, all 390 primary launches, 288 extra-batch runs, 64 and 260 changed-program launches, the saved-state deadline experiment, and rejection controls. |
| `make journal-paper REPORT_PY=python3` | Regenerate [the PDF](output/pdf/when.pdf) and [standalone arithmetic supplement](output/journal/evidence.zip). |
| `make journal-figures REPORT_PY=python3` | Regenerate [eight vector drawings with captions](output/journal/figures.zip). |
| `python3 -B -m journal.mechanism` | Verify [the equal-price experiment](journal/mechanism.json), multi-seed prices and the continuous bound in Figure 7. |
| `python3 -B -m journal.deadline.dense` | Check every tick of the new fork and reject [the original faulty run](journal/deadline/rejected.zip). |

## Integrated paper

[Full paper](output/pdf/successor-full.pdf) · [Audit](flagship/REVIEW44.md) · [Study guide](flagship/STUDIES.md) · [Earlier edition](flagship/EDITION.md) · [Original](output/pdf/successor.pdf) · [Methods](flagship/README.md) · [Full review](flagship/READER_REVIEW.md) · [Earlier objections](flagship/REVIEW.md) · [Claim ledger](paper/claims.csv)

| Command | Outputs and checks |
|---|---|
| `make returns` | [Two independent calculations](journal/RETURN.md) check arbitrary later queues, the shared allowance and price stress tests. Check [offline figure data](flagship/delivery.py). |
| `make cut-bound` | [Walk and cycle bounds](bridge/CUT_BOUND.md) on the two examples, plus the original certificate and small cases. |
| `python3 -B -m tools.reading_kit tmp/reading.zip --revision c99acc9` | Pack [the reader's copy](tools/reading_kit.py) with 16 reports and verify both scheduling and printing calculations in a new directory. |
| `make report-replay` | [Export a clean commit](tools/replay_reports.py), run checks for 16 reports serially and keep only receipts and logs under tmp. See [rebuild options](flagship/REVIEW44.md). |
| `python3 -B -m flagship.pause` | Check the [two-delay figure](flagship/pause.html) against [the proof](journal/windows/JOINT.md). Use `node flagship/pause.test.cjs` for four browser widths. |
| `make windows` | Recalculate the [fixed job](journal/windows/decision.json), [window bounds](journal/windows/PARTIAL.md), [price ranges](journal/windows/BOX.md) and [counterexamples](journal/windows/pressure.json). |
| `make windows-traces` | Also decode [216 simulator launches](journal/windows/traces.zip) and recheck them against the [frozen inputs](journal/windows/PLAN.md). |
| `make successor` | Check 14 reports and 92 original hashed inputs, then verify the new drawing and reading studies, schedule tests, both figure views and printed claims. |
| `python3 -B -m flagship.handwriting` | Recreate [the digit results](flagship/handwriting.json) from the three raw tables and check choices, ties, pixel witnesses, accuracy and repeated grids. |
| `python3 -B -m flagship.matched.study` | Check [54 simulator runs](flagship/matched/traces.zip) from three intervals, three datasets, three scoring routines and two processors. See [instructions for new runs](flagship/matched/README.md). |
| `python3 -B -m flagship.matched.check` | Check compiled shifts, timing at each comparison and prediction, and six deliberate faults. |
| `python3 -B -m flagship.schedules` | Reconstruct every install-or-wait plan in [schedules.json](flagship/schedules.json) and compute the equal-price thresholds. |
| `python3 -B -m flagship.service` | Check [service.json](flagship/service.json) including the second startup timing, three-gap comparison and unmatched-price reversal. |
| `make successor-paper REPORT_PY=python3` | Draw [successor-full.pdf](output/pdf/successor-full.pdf) from [paper.py](flagship/paper.py), [new chapters](flagship/extension.py) and the saved records. Include [the new figures](flagship/decisions.py). Check 44 pages, including [the new follow-up](flagship/changes.py) and deliberate changes. |
| `python3 -B -m flagship.certificate` | Reconstruct two 1,440-place examples and verify the two lower bounds from [edges](bridge/hardened.json). |
| `python3 -B -m flagship.navigation` | Optional inspection of the PDF and pinned Git objects with pypdf and pdfplumber. |
| `node flagship/figure.test.cjs` | Optional offline tests of 216 schedule states and 180 reading comparisons with Playwright and Chrome. |

[The design note](flagship/PLAN.md) and [later stress tests](flagship/STRESS.md)
distinguish this exploratory work from the primary Ring experiment.
See the [source registry](flagship/evidence.json) for hashes of the
source studies. The larger reruns remain under their original commands.

## Pulse II

[Protocol](edgepulse/PROTOCOL.md) · [Lock](edgepulse/lock.json) · [Follow-up](edgepulse/TERMINAL.md) · [Review](edgepulse/REFEREE.md)

Use `make edgepulse` for the full offline replay. All commands below
start at the repository root. Fresh builds require the [hardware tools](README.md).
Archives retain command events and hashes. Host executables, full build
trees and large intermediate files stay in ignored local run folders.

| Command | Outputs and checks |
|---|---|
| `python3 -B -m edgepulse.audit` | [Primary archive](edgepulse/evidence.zip), [native timings](edgepulse/host.json), [57 forks and all primary scores](edgepulse/results.json) |
| `python3 -B -m edgepulse.report` | [Packed popcounts](edgepulse/paired.zip), [same-core fast program](edgepulse/race.zip), [two-phase fixed control](edgepulse/serial.zip), [costs](edgepulse/comparison.json) |
| `python3 -B -m edgepulse.ticks` | [Clock savings in each comparison](edgepulse/ticks.json) from aligned instructions in the original and rewritten programs |
| `python3 -B -m edgepulse.terminal` | [Fresh final builds](edgepulse/terminal.zip) and [event times, bitstream matches and price sensitivities](edgepulse/terminal.json) |
| `python3 -B -m edgepulse.horizon` | [G4 program, RAM, states and transcripts](edgepulse/service.zip), [projected payback](edgepulse/horizon.json) |
| `python3 -B -m edgepulse.separate` | [Separating examples and emulation](edgepulse/EDGES.md) |
| `python3 -B -m edgepulse.probes` and `python3 -B -m edgepulse.fault` | [Bound and queries](edgepulse/PROBES.md), [guest substitutions](edgepulse/fault.zip) |
| `make edgepulse-test` | Circuit, arithmetic, trace, corruption and timing tests |
| `make edgepulse-rebuild TAG=mine` | Rebuild and compare the primary and fixed controls, service and faults under `runs/edge-rebuild-mine`. [Earlier clean comparison](edgepulse/repeat.json) |
| `make edgepulse-terminal TAG=mine` | Rebuild from the programmable guest's actual last choices under `runs/edge-terminal-mine` |
| `python3 -B -m edgepulse.lab --write` | [Offline experiment](edgepulse/lab.html) with fault controls and projected service costs |
| `make edgepulse-paper REPORT_PY=python3` | [Illustrated paper](output/pdf/pulse-ii.pdf), 15 pages with [bundled fonts](edgepulse/fonts/README.md), data checks and one rejected edit per page |

## Pulse

[Commands, raw outputs and three cost ledgers](pulse/reproduction/README.md)
· [Primary freeze](pulse/PROTOCOL.md) · [Service control](pulse/ISOLATE.md)
· [Transfer freeze](pulse/TRANSFER.md) · [Adversarial review](pulse/REVIEW.md)

| Command at the repository root | Evidence and product |
|---|---|
| `make pulse` | Offline recheck of all bundles, [timing](pulse/results.json), [predictions](pulse/predictions.csv), [workbench](pulse/studio.html) and [kit](pulse/pulse-kit.zip) |
| `make pulse-test` | Product tests, including input corruptions, forged traces and circuit mutations |
| `make pulse-compile TAG=mine` | New template export, four Verilog files, certificate and independent witness check |
| `make pulse-rebuild TAG=mine` | Serial fresh hardware, firmware and transfer replay. [Clean comparison](pulse/reproduction/comparison.json) |
| `python3 -B -m pulse.structure --rebuild runs/new-graphs` under tools/env.sh | Re-elaborate the four classifiers and check all input wires before mapping |
| `make pulse-paper REPORT_PY=python3` | [Five-page PDF](output/pdf/pulse.pdf), rendered text test and mutation |

## Final frame comparison

[Design and results](analysis/FRAMES.md) · [Fixed table](analysis/frames.json) · [Variable count](analysis/compact.json) · [Clean replay](analysis/frames-replay.json).
Run `python3 -B -m analysis.frames`, `python3 -B -m analysis.check_frames` and `python3 -B -m analysis.compact`. The two frame encoders accept `--rows`. The separate C++ check covers fixed-table tagged prices. Both experiments reuse the published EPFL data.

## The eighth stamp

[Theorem](eighth/README.md) · [Margin proof](eighth/MARGIN.md) · [Full circuit tables](eighth/RESULTS.md) · [Review](eighth/REVIEW.md) · [Paper](output/pdf/eighth.pdf) · [Replay](eighth/eighth.html) · [Claims](paper/claims.csv)

| Command from the repository root | What it verifies |
|---|---|
| `make eighth` | Python 3.10+ standard library. Check the [prior six-change certificate](seven/layer.jsonl.xz), [1,143 classes](eighth/proof.jsonl.xz), [three full examples](eighth/examples.json), [two route bounds](eighth/margin.py) and [all 12,616 classifications](eighth/blocks.zlib). |
| `python3 -B -m eighth.moves` | Reprice the 2,948 improving cases and verify the [shortest move counts](eighth/moves.json) at minimum space and with one spare. Included in `make eighth`. |
| `make eighth-test` | Twenty regression tests including the second checker, route orders, six-letter capacity, shortest paths, a corrupted bill, false uniqueness, a solver false lead, invalid prefixes, omitted orbits, clause logic and brute force on tiny dictionaries with ties. |
| `make eighth-optimum` | Python and C++17. [Count all tied completions](eighth/ties.py), [independently enumerate every subset](eighth/enumerate.cpp), [verify saved global optima and high-distance paths](eighth/verify_optimum.py) and [recompute both extreme targets](eighth/edge.py). |
| `make eighth-review` | A second [certificate verifier](eighth/referee.py), [six-letter counterexample](eighth/six_letters.json), [bytes instead of slots](eighth/bytespace.json) and [all direct swap orders](eighth/orders.json) to the 30 saved distant targets. |
| `make eighth-audit` | The preceding commands, receipt digests, links, claims and demo reconstruction. No solver, downloads or model service required. |
| `make eighth-rebuild TAG=cold` | A fresh archive of a4732b7 regenerated all nine evidence files byte for byte. Requires Z3 4.15.5, a C++17 compiler and Python. Starts with the pinned [EPFL cells](bridge/cells.zlib). It does not run circuit mapping again. Use a fresh tag or resume an interrupted tag against identical tools and inputs. See [events](eighth/receipts/rebuild/raw-events.jsonl), [output](eighth/receipts/rebuild/rebuild.out), [failed attempts](eighth/receipts/development/attempts.jsonl) and [host](eighth/receipts/README.md). |
| `make eighth-paper REPORT_PY=python3 eighth-demo` | Rebuild the PDF with ReportLab 4.4.10 and the self-contained HTML file with standard Python from saved data. Open the HTML locally to step through four routes and reject an altered bill. |

The first circuit endpoint was [frozen](eighth/PROTOCOL.md) at 29e5e15. The [global optimum](eighth/OPTIMUM.md) and [tie analysis](eighth/TIES.md) followed at 0918bda and c38388f. The latter two are exploratory. The new certificate generator uses Z3 hints and exact arithmetic. Z3 is outside the proof checker. See the [review procedure](research/gemini_review.md).

The [manuscript review](eighth/REFEREE.md) led to exploratory move, order, byte and word-length tests. The [clean runs at 933d863 and 30a4832](eighth/receipts/manuscript/README.md) include an isolated replay of the proof table from each revised PDF. The three embedded files match their [source digests](eighth/receipts/manuscript/30a4832/digests.out). With Poppler installed, run `python3 -B -m eighth.receipts.manuscript.readback` to check the final typeset tables against the data.

## The seventh stamp

[Model and evidence](seven/README.md) · [Paper](output/pdf/seven.pdf) · [Demo](seven/seven.html) · [Claims](paper/claims.csv) · [Review](seven/REVIEW.md)

| Command from the repository root | What it reproduces |
|---|---|
| `make seven` | No solver. [Upper checker](seven/upper.py) and [899 records](seven/layer.jsonl.xz), [seven-change checker](seven/check.py), [input](seven/instance.json), [paths and cuts](seven/cert.json). [Proof and conversion to separate writes](seven/PROOF.md). |
| `make seven-audit` | Run the two dictionary checkers, regression suite, coverage check and [receipt, file and claim checks](seven/audit.py). [Reviewed edition](seven/receipts/referee/events.jsonl). |
| `make seven-test` | [Regression and fault controls](tests/test_seven.py), including an independently calculated printed table, prices, boundaries, illegal graphs, multipliers, the 46 edits and six scale factors. |
| `make seven-coverage` | [All three set systems](seven/coverage.json) from [weighted unions](seven/coverage.py) and [30 additional classes](seven/extra.jsonl.xz). [Statement and proof](seven/COVERAGE.md). |
| `make seven-sensitivity` | [Census](seven/sensitivity.json) from [two evaluators](seven/sensitivity.py). [Plan, failed prediction and exact radius](seven/SENSITIVITY.md). Plan committed at d6c3496 before testing the variations. |
| `make seven-transfer` | [Unprojected inventory](seven/transfer.py), [58 crossings and all 506 transfers](seven/transfer.json), [proof](seven/TRANSFERS.md) and [alternate projected search](tests/test_seven_transfer.py) via `make seven-test`. The review covers the [earlier PDF](seven/receipts/referee/f2de93f.pdf) and the follow-up. |
| `make seven-rebuild seven-extra TAG=fresh` | Requires Z3 4.15.5. [Generate candidate schedules](seven/hints.py), [integer certificates](seven/generate.py), [full seven-entry boundary](seven/search.py) and [additional classes](seven/extra.py). Compares both compressed archives and the uncompressed witness byte for byte. For an interrupted build reuse the tag on identical code and inputs. Otherwise use a fresh one. |
| `make seven-demo seven-paper REPORT_PY=python3` | [HTML](seven/demo.py) with [template](seven/template.html) and [paper source](seven/paper.py). ReportLab 4.4.10 for the paper only. |
| `. tools/env.sh && python3 -B -m seven.screen` | Ancillary [24-pattern screen](seven/receipts/screen.log) with three timeouts. An exploratory negative query rules out an obstruction in its relaxation. A timeout rules out nothing. |

Same Apple M4 Pro, 24 GiB, arm64 macOS 26.7.4 as the previous study. Python 3.14.6 for the checks, bundled Python 3.12 for ReportLab, Z3 4.15.5 from the local OSS CAD Suite. The [first archive of ea8c783](seven/receipts/events.jsonl) reproduced the original fixtures, 105 tests, the bridge audit and the two dictionary certificates. Regeneration took 148.7 seconds. The [archive of a9d12cc](seven/receipts/final/events.jsonl) adds the coverage extension, single-copy census, all 108 tests, negative controls and [output digests](seven/receipts/final/hashes.json). These are separate Git exports with only the tool suite linked, on the same machine. The final HTML command prints an absolute local path, so its stdout is represented publicly by its digest alone. Reruns on a different solver or compression library can produce different encodings. The stand-alone integer checkers do not require byte-identical search output.

After the [automated review](seven/REVIEW.md), a [clean export of 8c9d140](seven/receipts/referee/events.jsonl) passed 114 tests in 12.6 seconds of host time. It rebuilt the nine-page PDF and transfer table byte for byte. The [updated digests](seven/receipts/referee/hashes.json) identify the new files. The stdout of the generate step is exactly [transfer.json](seven/transfer.json). These follow-up runs use the archived solver certificates and do not repeat synthesis or hardware measurements.

## One empty slot

[Methods](bridge/README.md) · [Claim register](paper/claims.csv) · [Failures and review](bridge/REVIEW.md) · [Evidence directory](bridge/receipts) · [Paper](output/pdf/one-slot.pdf) · [Interactive replay](bridge/one-slot.html)

| Command or derivation | Inputs and outputs |
|---|---|
| `make bridge-map TAG=final` | [Prospective test](bridge/PROTOCOL.md) and [pins](bridge/protocol.json), frozen e477b15. [Mapped table digests](bridge/sources.json), [tool events](bridge/map.jsonl), [actual records](bridge/cells.zlib). External [EPFL source](https://github.com/lsils/benchmarks/tree/82d8cc6910419298e713a46644ed59fd3df53038) under [MIT](bridge/EPFL-LICENSE). |
| `make bridge TAG=quick1` | [Frozen outcomes](bridge/counts.json), [rows](bridge/blocks.zlib), [path checker](bridge/check.py), [full-fragment certificates](bridge/certificates.json), [proof examples](bridge/math.json), [graph](bridge/hardened.json), [packed states](bridge/packed.json) and [AIG/BLIF archive](bridge/networks.xz). |
| `make bridge-full TAG=final` | Includes the above. [Follow-up](bridge/FOLLOWUP.md) at 6cd36b9, [paths](bridge/paths.zlib), [larger sets](bridge/extensions.json), [all orders](bridge/cover.json), [scan](bridge/scans.zlib), [verification](bridge/verification.json), [sizes](bridge/storage.json), [ledger](bridge/storage.zlib), [competitors](bridge/rivals.json), [greedy rows](bridge/greedy.zlib), [installations](bridge/install.zlib) and [counts](bridge/install.json). |
| `make bridge-rtl TAG=final`, then `make bridge-cec TAG=final` after mapping | [Two complete-stream readers](bridge/live.json), [ABC results](bridge/cec.json), [local proofs](bridge/local.json), [detected error](bridge/receipts/counterexample.txt). [Comparison](bridge/compare.py) requires exact BLIF bytes outside the date in the first comment. |
| `make bridge-readers TAG=final` | [Bit accounting](bridge/PACKED.md), draft d63f4d1 and extension 25c808c. [RTL](bridge/stager.v), [matched routes](bridge/receipts/readers), [every frame length](bridge/readers.json). |
| `make bridge-lemma TAG=book` and `make bridge-solvers TAG=final` | [Hand proof and correction](bridge/STAGING.md), [bound challenges](bridge/lemma.json), [solver generator](bridge/stage_solver.py), [verdicts](bridge/solver.json) and [timings](bridge/receipts/solvers.json). |
| `make bridge-audit`, `make bridge-demo`, `make bridge-paper` | [Claim checks](bridge/audit.py), [HTML generator](bridge/demo.py), [paper source](bridge/paper.py). ReportLab 4.4.10 for the PDF. The other commands use local tools and saved inputs. |

The first export, 1e44634, has [initial logs](bridge/receipts/clean). The [complete rerun](bridge/receipts/replay/events.jsonl) used a fresh git archive of 9be2549 on the same Mac. The linked local dependencies were the compiler, pinned EPFL input and OSS CAD Suite 20261220. Stage stdout and stderr are beside the events. The [final publication check](bridge/receipts/book/events.jsonl) used a separate archive of 9ed7bdd after the proof correction. [Output hashes](bridge/receipts/book/outputs.json) include the compiled paper and the demonstration. A clean directory on the same machine does not constitute an independent replication.

Mac host recorded as an Apple M4 Pro with 12 CPU cores, 24 GiB RAM, arm64 macOS 26.7.4 and about 19 GiB free during verification. Python 3.14.6, Apple Clang 21, Verilator 5.055, Yosys 0.72+34, nextpnr-ecp5 0.11.1, Z3 4.15.5 and cvc5 1.0.1-dev.2.77d0bec48. The unrelated i10 parser pilot used ABC input from 521895a99ddf76bd886c1dfb742a41fba0ec3b3b. Measured host times and peak RSS appear in the logs. At 9be2549 the full offline job took 83.4 s, remapping 9.5 s, full-stream simulation and routes 13.3 s, equivalence 34.6 s, spare-reader simulation and routes 10.4 s, and the two solver encodings 344.9 s. These are stage costs, separate from simulated tick counts. Hardware reporting covers standalone readers on ECP5-25k CABGA381 speed 6, 25 MHz, seeds 7, 19, 41. No board or cloud job was used.

## Six choices left

[Methods and tools](rewire/README.md) · [Scope of each claim](rewire/claims.csv) · [Original protocol](rewire/PROTOCOL.md) · [Deviations](rewire/DEVIATIONS.md) · [Counterexample](rewire/ATTACK.md) · [Exact count](rewire/CONTRACTION.md)

The first run of `python3 -B -m rewire.study run runs/rewire-eval` hit the generator limit in [history 2](rewire/first-attempt.log). We continued with `python3 -B -m rewire.resume runs/rewire-eval`. The freeze / draw commits for study, screen, dual and questions are 98bce66 / c338291, 3ead341 / 5289e26, af9400e / 0622e37 and 72bd1c8 / eaa4982 respectively. Each pair used separate `freeze` and `draw` commands before the recorded run. Never redraw published inputs.

| Stage | Evidence | Repeat from repository root |
|---|---|---|
| Circuit generation, proof, synthesis, routing, checkpoint and guest logs | [Raw archive](rewire/evidence.zip), [designs](rewire/circuits.csv), [trial costs](rewire/runs.csv), [forks](rewire/transitions.csv), [history costs](rewire/histories.csv) | `make rewire-live TAG=fresh` |
| Integrity of all compressed configurations | [Bitstream digests](rewire/roundtrip.json) | `make rewire-bits` |
| Mean effects, resource ledgers and route sensitivity | [Estimates](rewire/analysis.json), [costs](rewire/costs.json), [placement projections](rewire/frequencies.csv) | `make rewire-audit`, `python3 -B -m rewire.costs` |
| Stalled graph | [Capacity counts](rewire/capacity.json) | `python3 -B -m unittest discover -s tests -p test_rewire.py -v` |
| Earlier witnesses and adversarial alternatives | [Clock](rewire/attack.json), [boundary](rewire/boundary.json), [aliases](rewire/aliases.zlib), [one-bit logs](rewire/unused.xz) | `make rewire-audit rewire-aliases rewire-unused TAG=fresh` |
| Native host | [Measured batches](rewire/native.json) | `make rewire-native` |
| Guest stopping rules | [Simple](rewire/screen.zip), [compact](rewire/dual.xz), [first table](rewire/screen.csv), [second table](rewire/dual.csv) | `make rewire-screen-live TAG=fresh` |
| Host probe choice and processor verification | [Exploration](rewire/repair.csv), [fresh evidence](rewire/probe.zip), [results](rewire/probe.csv), [exact retry comparison](rewire/retries.csv) | `make rewire-probes rewire-probes-live TAG=fresh` |
| Report and standalone example | [PDF](output/pdf/six.pdf), [HTML](rewire/six.html), [report checks](rewire/check_report.py) | `make rewire-paper REPORT_PY=python3` |

For a read-only check run `make rewire-all rewire-demo`. The archives preserve original machine times. To reproduce those records from the original run directories, archive the hardware-only tree before follow-ups using `python3 -B -m rewire.archive runs/rewire-eval`. Launch the subsequent modules `rewire.screen`, `rewire.dual`, and `rewire.questions` with `run runs/rewire-eval`. Their corresponding audit modules are `rewire.screen_audit`, `rewire.dual_audit` and `rewire.probe_audit`, each originally run with `--pack runs/rewire-eval --write`. Those authoring switches replace outputs. Use only in a disposable copy. The published replay targets compare against the archives without replacing them.

Clean export logs cover [circuit builds](rewire/reproduction.log), [stopping rules](rewire/reproduction-screens.log), [additional hardware checks](rewire/reproduction-final.log), and the [byte-identical report and demo](rewire/reproduction-paper.log). The full protocol record is in [the study directory](rewire/).

## Earlier studies

[What the clocks missed](unseen/README.md) connects [the freeze](unseen/freeze.json), [draw](unseen/draw.json), [observations](unseen/lineages.csv), [analysis](unseen/results.json), [costs](unseen/costs.json), [matched witnesses](unseen/twins.json), [faults](unseen/fault.json), [claims](unseen/claims.csv) and [clean export](unseen/reproduction.log). Run `make unseen-all` to check the three raw archives and first pilot. Use `make unseen-paper` with ReportLab for [the illustrated note](output/pdf/clocks.pdf). Run `make unseen-full unseen-twins-live unseen-fault-live TAG=fresh` for fresh simulation.

[One stamp comes home](crossing/README.md) links the [learning protocol](crossing/PROTOCOL.md), [conditional experiment](crossing/ODDS.md), [all-path proof](crossing/REVERSAL.md), [two solvers](crossing/all_paths.json), [timing archive](crossing/evidence.zip), [six paired forks](crossing/forks.zip), [claims](crossing/claims.csv) and [clean reproduction](crossing/reproduction.log). Run `make crossing-audit` or `make crossing-full TAG=fresh`.

[The fourth plan](turning/README.md) maps its [protocol](turning/PROTOCOL.md) to [paired hardware traces](turning/evidence.zip), [audited measurements](turning/results.json), [swap census](turning/distance.json), [all-box count](turning/boxes.json), [proof](turning/PROOF.md) and [paper ledger](shared/claims.csv). Run `make turning-audit`.

The [shared-definition reproduction ledger](shared/reproduction.md) maps commands and protocol commits to [main evidence](shared/evidence.zip), [transfer](shared/transfer.zip), [redesign and placement](shared/migration.zip), [native timing](shared/native/trial.out) and [claim ledger](shared/claims.csv). Verify with `make shared-all` and `python3 -B -m shared.claims --pdf`. Run `make shared-live` for the rebuilt causal fork and fault check.

The [nested instruction study](frontier/reproduction.md) includes [proofs](frontier/README.md), [archive](frontier/evidence.zip), [digest](frontier/evidence.sha256), [claims](frontier/claims.csv) and [reconstructed tables](frontier/results.json). Run `make frontier-audit`, `make frontier-quick` or `make frontier-live`.

The [self-mining experiment](bootstrap/README.md#record-and-artifacts) has its own [archive](bootstrap/evidence.zip), [digest](bootstrap/evidence.sha256), [tables](bootstrap/results.json) and [claim ledger](bootstrap/claims.csv). Run `make self-audit` or `make self-live GEN=1`.

The 96-lineage study has a separate [command and artifact manifest](ring/README.md#original-execution-manifest), [archive schema](ring/results/README.md) and [claim ledger](ring/paper/claims.csv).

## Earlier pilot

The publication subset lives under `evidence/`. Raw paths in records start with `runs/`. Replace that prefix with `evidence/` for exported files. Export excludes host executables, linker intermediates, local assembly, bulky netlists and unrelated environment details. `evidence/hashes.json` contains per-file SHA-256 values. When home, temporary or checkout paths were normalized, a second digest records the local source. `analysis/export.py` created this subset in a fresh directory. `analysis/host.csv` indexes 310 serial commands with process timings, RSS and stage names. The high-level invocations below establish the lineage.

| Invocation from root | Output and interpretation |
|---|---|
| `sh tools/starter.sh runs/start/native` | All three original commands, stdout, exit codes and stderr including native time accounting. Additional aborted sandbox attempt stayed local. |
| `python3 -B tools/miter.py runs/miter01` | Original and mutant SAT results, renamed modules, simulator witness. SHA-256 public source cross-check in start/public.v. |
| `python3 -B tools/smoke.py runs/smoke01` | Native deterministic trace and row oracle, including the bad expression. |
| `DEBUG=1 python3 -B tools/probe.py runs/probe01 0` and `python3 -B tools/probe.py runs/probe02 1` | Bare-metal smoke, SW then P. Different inherited knowledge, no fork inference. |
| `python3 -B tools/pilot.py runs/pilot01` | Inputs, source lock, per-stage attempt logs, all proposals, accepted and rejected masks, timeouts, clock and area. |
| `python3 -B adaptive/run.py runs/pilot01 runs/adapt01` | Recompiled search, static shortcuts, variable profiles and all adaptive pairs. |
| `python3 -B adaptive/controls.py runs/pilot01 runs/adapt01 runs/controls01` | Prediction-only and fixed mask 6 controls, native C batches. |
| `python3 -B analysis/reclock.py runs/pilot01 runs/adapt01 runs/reclock01` | Fixed masks 5 and 7 on the same streams. |
| `sby -d runs/formal01/bmc formal/check.sby` and `python3 -B formal/negative.py runs/fault01` | PA integration, logic mutation and dead/stalled traces. The first command was wrapped by tools/record.py to capture sby.out. |
| `make audit` and `make paper` | CSVs, schedule, generated TeX, claims and report. The claim ledger is manually maintained. |

Run HDL commands after `. tools/env.sh`. The exact initial filenames assume an empty local runs directory. For ordinary replay use the Make targets, which avoid overwriting existing pilot evidence. Generated validation and study inputs are in each initial.json, with the complete loaded memory in image.bin. The mode is supplied only after restoring checkpoint. No RNG advances after generation. Inputs use LSB-first row order with variable a toggling fastest. E rows hold event type, value and time. Type 2 starts measurement, 3 reports a circuit, 4 and 5 are counts, 6 packs operation ID and score, 7 reports the choice. X records acceptance and retirement cycles, PC, operation, operands, value and destination. M reports elapsed cycles, two counter readings, retirements, accepted and retired custom operations, data reads, writes, fetches and PCPI waits.

Masks use bits P=1, X=2, A=4. Zero is software or no addition. For each stage, `coreM/attempt0/` provides extension.v, proof.out, synth.out, placement reports and critical paths. The physical target uses the same loadable RAM interface. The harness writes contents before execution. Deployment excludes RVFI instrumentation. Fixed work replays always run before a new pair with a deadline. For stage two only the last inherited addition is disabled. A rejected addition costs the deadline even if it appears early. The pseudo-random fixed comparator drawn in pilot01 was mask 6. The exact area is reported, without an exact area match requirement in this pilot.

The native bench uses an observable volatile accumulator and a warmed in-process C loop. Wall times mix tool startup and execution. The pipeline does not isolate every in-process Python operation, generate a board bitstream or measure reconfiguration. Only synthesis, combinational SAT and three routes enter the optimistic setup model. The stimulus and proof assumptions are in the checked-in source. Direct mapping to the evidence for substantive conclusions is in [paper/claims.csv](paper/claims.csv).
