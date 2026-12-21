# Reproduction ledger for the sharing study

21 December 2026 UTC. Development research. No submission, paid infrastructure, independent replication team or physical board. The owner authorized frequent public GitHub commits. The protocols were recorded in Git before their corresponding measurements. There was no prospective registration at an external registry.

The current edition of the paper adds [the fourth plan](../turning/README.md). Its additional archive, mathematical checks and interactive example have [separate commands](../turning/README.md#rebuild-from-the-repository-root). The PDF target runs both audits and uses pdftotext to check the generated claims. The shared archive and its original outcome are unchanged.

## Start from the repository root

Apple M4 Pro, 24 GiB, macOS 26.7.4. Python 3.14.6 and Apple Clang 21.0.0. Zig 0.14.1 targets RV32I with no floating point. OSS CAD Suite 20261220 includes Yosys f91aacab1, Verilator 82c52b78e, nextpnr 0989c9d4 and Icarus. See [installation, digest and pins](../README.md#commands-and-dependencies), [environment records](../evidence/start/versions.txt), [PicoRV32 revision](../vendor/pico.revision) and [source notice](../vendor/picorv32.v). Existing upstream terms apply. No external benchmark data, GPU or network needed after installing dependencies. Use one process at a time. The full new study used about 206 MiB in runs/ with dependencies already available. Stages reserve 2 GiB free. Use a new tag for changed inputs. Subprocess timeouts, event logs, per-stage digests and atomic stamps let completed stages resume. Short enumeration jobs are restarted in a fresh directory after interruption.

| Command | Result |
|---|---|
| `make minimal` | Unit tests, independent archived checks, smoke search and earlier demonstration |
| `make shared-all` | Audit the three archives, cost ledger and offline replay with Python. No hardware installation needed. Tested with Python 3.14. Primary archive audit also passed on 3.12. |
| `make shared-live` | Rebuild the parent and rerun the shared fork, including SAT fault discrimination in Icarus |
| `make shared-quick TAG=fresh` | Enumerate short words and both 90,000-word four-operation examples |
| `make shared-full shared-compare TAG=fresh` | Rebuild the first archive study and compare path-independent outputs. Allow a few minutes. |
| `make transfer-full migration-full TAG=fresh` | Replay all firmware transfers and rebuild the redesign and placement panel. Allow several more minutes. |
| `make shared-native TAG=fresh` | Rebenchmark the native selector on this host. Timings are expected to change. |
| `make shared-paper REPORT_PY=python3` | Reaudit the evidence and generate [the vector PDF](../output/pdf/shared.pdf) with ReportLab 4.4.10 |
| `make shared-replay` | Rebuild [the standalone interactive demo](replay.html) with no browser dependencies at runtime |

The earlier LaTeX report remains in paper/. This study uses [paper.py](paper.py). Hardware builds are specific to a checkout. Move neither the saved simulator nor its checkpoint to another version of Verilator. The live demo makes a fresh checkpoint from the archived image. Deployment builds exclude tracing. Pin assignments are unconstrained.

## Commit and evidence map

| Commitment | Generated data within the archive | Interpretation |
|---|---|---|
| f09a06e and d355b4e | evidence.zip / s1, h1 | Three- and four-operation tests. Literal three-operation enumeration uses independent cuts through k=3 and coupon unions through k=4. |
| 47a2f40 | evidence.zip / closed | Guest builds its candidate list from symbols, scores the next design and validates it. Strict and mirrored workloads, followed by 12 new streams. |
| 6d425ac | evidence.zip / xc, scale | Unit census, preliminary weighted checks, 35 cells of 2,000 trials. Independent positions are a control, not another 70,000 independent hardware experiments. |
| d6dd67b | evidence.zip / wstudy | All 65,535 nonempty assignments of weights 0..3 on eight words with zero meaning absent. Five cells of 4,000 weighted corpora at c=1. |
| 32e8fc2, 7a80a40 | evidence.zip / engine, prune | Two different sets of 80 tasks. Fresh tasks for the second study start with n in prune/grid.json. |
| 8914249 | transfer.zip / transfer2 | Literal expression matcher. Original checker failure remains under transfer. |
| 6012cfb | migration.zip / migrate | Alias-aware mapping and old-guest redesign for a different software implementation. |
| 7c885ef | migration.zip / routes | Matched comparisons for placement seeds 101..112. Two hand controls use knowledge of observed workload structure. |
| ba50193 | shared/native | Native cost comparison and projections from migration.zip |

[Main evidence](evidence.zip) · [digest](evidence.sha256) · [summary](results.json) · [transfer](transfer.zip) · [digest](transfer.sha256) · [summary](transfer.json) · [redesign](migration.zip) · [digest](migration.sha256) · [summary](migration.json) · [native blocks](native/trial.out) · [claims](claims.csv)

The original paths were runs/shared/ followed by the archive paths. Raw simulator logs use E for monitor events, P for retired PC counts and M for counters. In E records the fields are event ID, value, cycle, retired count and custom count. Stores 3 and 4 carry keys and scores. Event 7 carries the final total. Transaction logs contain seven little-endian 32-bit fields per retirement, in order of issue cycle, retirement cycle, PC, opcode, first operand, second operand and result. The simulator rejects traps, duplicate handshakes, unexpected stalls, bad retirement and counter disagreement. Trace stores on self-selection tasks cost cycles in both arms. The host codec cannot represent all possible register graphs. It rejects unsupported operand patterns on lookup, certificate and price firmware when asked to reconstruct the full self-design task.

Archives omit native executables, transient netlists and build directories. The logs, HDL, raw guest images, checkpoints, measurements, witnesses and command records are preserved. Local paths inside synthesis and routing messages are normalized. Original stdout hashes therefore differ from the public digest for the six normalized main synthesis logs. The public index covers the normalized versions. Some Yosys wrapper messages mention an unavailable home configuration directory. This did not suppress the proof or routing verdicts.

To regenerate the public snapshot from the original raw directories, use `python3 -B -m shared.export`, `python3 -B -m shared.audit --save`, `python3 -B -m shared.transfer_archive --export` and `python3 -B -m shared.migration_archive --export` in that order. Export refuses to replace an existing archive. A clean audit or rerun does not require exporting.

## Costs and raw run sequence

Successful measured stage commands were run serially with explicit timeouts. Individual peak RSS values are per child process. Times exclude orchestration, provisioning, unsuccessful attempts, paper generation, audits and independent reproduction. They are host measurements. They are not target execution time.

| Scope | Commands | Wall seconds | Maximum RSS in bytes |
|---|---:|---:|---:|
| Main archive | 2,108 | 190.815 | 244,727,808 |
| Literal transfer | 363 | 32.770 | 238,567,424 |
| Migration and additional routes | 814 | 242.837 | 252,411,904 |

Primary commands are the Makefile expansions with SHARED_RUN=runs/shared, with literal transfer under transfer2 and the baseline feedback run initially invoked as `python3 -B -m shared.feedback runs/shared/closed`. Source inputs for the early stages are pinned in the corresponding completion stamps. In the native experiment `python3 -B -m shared.cost runs/shared/native` used Apple Clang on the same laptop. Each of 21 blocks measured 500,000 identical calls following a short warmup. The raw median fell between the strongly declining early and late samples. The empty harness median was 0.839 ns per call. No subtraction. The native and guest inputs were preaggregated. No money was spent on external compute.

The timing model uses 3,404 fewer cycles per 20-task panel than the inherited implementation at 25 MHz, saving 136.16 microseconds. One-time measured host work for proof, fault check, synthesis and the first route was 5.372 seconds. Add 9,701 simulated planner cycles at 25 MHz. At zero, 0.1 and 1 second of additional reconfiguration delay, the ceilings are 39,457, 40,191 and 46,801 full panels. All three initial routes change these to 87,129, 87,863 and 94,473. The serial scenario excludes host extraction, validation, data transfer and bitstream creation. An already installed fixed design with equal or lower cycle cost gives no finite payback for positive additional setup. The host compilation and Verilator simulation wall times are excluded from these projections.

## Reproduction and deviations

* After an exploratory single-word search the model was changed to shared definitions over multiple blocks. A small strict pilot used about 22 MB and 0.06 seconds. In the exact four-operation example every winning center was checked against every remaining legal direct option. A full word is available earlier in that model, so these comparisons also cover the hierarchical choice along this path.
* The initial lookup compilation used a helper call for multiplication outside the allowed relocatable instruction subset. The program now advances a pointer with a compiler barrier. The old binaries remain in layout. A scratch compiler invocation for pruning failed on the Python package context before any workload ran. The normal module invocation succeeded. An initial cost-report build ran before the native measurement and correctly stopped on the missing input.
* The first transfer checker gave an orientation-restricted prefix plan credit for suffix uses. On q3i0 that would give 10 rather than the emitted 8. The fix changed the verifier alone. All programs and inputs were restarted. Exact selectors retain unrestricted checking. The disabled and enabled binaries still had to agree within each strategy. A separate later protocol changed register binding and reran the seven altered binaries, reusing only verified identical paths for the other five.
* The first public-clone attempt stopped at the inherited 5 GiB disk reserve. The new runner uses 2 GiB after measuring the study. Old protocols retain their own reserve. The clone was fast-forwarded to 4cfceda and a new tag verified used. All scientific code changes at that step were imports of the smaller staging guard. Full computation took 169.50 seconds by the outer timer. The timer itself returned an error reading an OS clock setting after the workload finished. Repeating the plain Make command returned zero. It validated the completed stages. No result relies on that wrapper's exit code.
* For the main comparison, 665 images and checkpoints, 1,330 arm traces and 1,330 transaction logs, 12 guest binaries, 40 trial outputs, five analytical outputs, ten SAT verdicts, four witnesses and 18 route timing/utilization summaries matched. The isolated checkout used the existing pinned toolchain via a symlink. It then advanced to 14442c4. The transfer and migration replay passed including the 48 additional matched layouts and all per-task results. These are same-host rebuilds. A proposed external replication would need another machine and toolchain review.
* The standalone demo is generated entirely from archived monitor data. Its cycle cutoff is for inspection only. Browser checks at widths 390 and 1280 exercised animation, checkpoints, all scores, the mirror, a flipped bit and both clock comparisons. The Icarus fault control in `make shared-live` actually reruns the circuit. Archived I/O stops are not a physical test.

[Prior work](../research/prior_art.md) and [skeptical review](reviewer.md) cover alternative explanations, missed tests and priority. Earlier studies and the source pin for the separate QiMeng replay remain under the [project manifest](../MANIFEST.md).
