# How much is the right instruction worth?

[Six-page report](../output/pdf/drift.pdf) · [Offline replay](../output/drift.html) · [Claim and evidence ledger](paper/claims.csv) · [Internal review](reviewer.md) · [Protocol](protocol/confirmatory.md)

The two-stage designer picks a binary denoising filter. Its previous output can determine which filter is cheap to evaluate in the next search. It can also keep one circuit forever. In this study the next batch never has to use the previous answer as an input. A processor selects from eight human-defined topologies. The Mac builds and verifies circuits externally.

| Comparison on 384 synthetic batches | Fixed cycles | Online cycles | Interpretation |
|---|---:|---:|---|
| 2,260 cells, primary | 2,620,832 | 2,620,832 | Both assignments select the same 2,248-cell zero-wait circuit |
| 2,120 cells, one resident, prespecified secondary | 5,849,952 | 5,240,672 | Mean saving 10.32% across 32 streams before installation cost |
| 2,120 cells, screen only, exploratory | 1,733,935 | 1,744,175 | All 384 winners match the full search. Each slot has the same use count |

Every comparison uses simulated guest cycles. The percentage averages stream-specific fractions, so it need not equal the ratio of totals. The full one-slot gain depends on predictable reuse and a spending decision inside the search. A fixed implementation using the shorter search saves 66.91% against that full adaptive workload. The shortcut cannot be assumed safe on harder tasks. Changing software eliminated an apparent reason to change hardware.

## Reproduce the evidence

Run these commands at the project root. No external data or synthesis service is required after installation for the archive checks. The largest evidence archive is about 46 MiB. The working tree includes all of the derived inputs needed for analysis.

| Command | What is recomputed |
|---|---|
| `make drift-audit` | Contract receipts, routing, raw scores and transactions, timing, control data, exact conditional risks, result tables and central claims |
| `make drift-test` | Full repository test suite including deliberately wrong evidence |
| `make drift-demo` | Single-file browser replay. Open output/drift.html locally |
| `make drift-live` | Build two simulators, prove the selected unit and replay two real pairs using fresh checkpoints |
| `make drift-figures REPORT_PY=python3` | Optional vector figures and manuscript values with ReportLab 4.4.10 |
| `make drift-paper` | Audit and compile the PDF from the bundled figures with Tectonic and its cached dependencies |
| `make drift-resume` | Resume an existing full experiment using its original build paths. See [reproduction](reproduction.md) first |

The portable audit uses Python 3.10+ and a C compiler for some earlier repository tests. The original environment used Python 3.14.6 on an M4 Pro with 24 GiB. For RTL tools see the [installation instructions](../README.md#commands-and-dependencies). Cache fonts and LaTeX packages once using `tectonic -o output/pdf drift/paper/drift.tex`. The [reproduction log](reproduction.md) contains version checks and a public-clone replay. For a new simulation use the matching Verilator release. The same simulator version is needed for exact checkpoint bytes.

## What to inspect

* [Primary](tables/primary.csv), [secondary](tables/resident.csv), [all searches and quality](tables/trials.csv) and [all 352 transitions](tables/transitions.csv). Rows in a stream share the same sequence. Individual jobs and image pixels do not count as independent replications.
* [Capacity ranges](tables/capacity.csv) cover every integer from 2,000 through 2,400 for the predeclared bank policy. At low caps this policy stays fixed. The one-slot policy in resident.csv is a separate comparison. [Placement results](tables/placement.csv), [control areas](tables/controls.csv), [hardware setup](tables/setup.csv) and [ideal subset sensitivity](tables/covers.csv) expose resource assumptions.
* [Early exit](tables/early.json) is a later control. At 2,120 cells all eight fixed choices have exactly the same per-batch timing for the first screen. The adaptive path pays a cold-start penalty. Full search has excess work because each of two finalists receives 88 more evaluations.
* [Image risks](tables/risk.json) and [per-example diagnostics](tables/diagnostic.csv). An unfiltered bypass avoids the damage observed in all 36 original image batches. A model learned from 943 previously unused training examples used 69 reserved images for a separate test. See [data attribution and references](sources.md).
* [Experiment design](design.md), [frontier amendment](protocol/frontier.md), [locked inputs](protocol/confirm-lock.json), [later mechanism test](protocol/diagnostic.md) and [limitations](reviewer.md).

## Why a filter can fail even with perfect search

Let a be the proportion of clean triplets with three equal bits and c the proportion with an isolated center. Under independent flips of probability p, subtract the error of copying the noisy input from that of the median.

```text
R_median − p = (1 − 2p) [ c − p(1 − p) (2(a+c) − 1) ].
```

Condition on whether zero, one or two neighbors disagree with a clean center. The three expected errors are 3p²−2p³, 2p−3p²+2p³ and 1−2p+3p²−2p³. Weight by a, 1−a−c and c. Consequently, for any fixed radius, some noise rate strictly between zero and one half can benefit from majority filtering exactly when 2(a−c) > 1. This follows by maximizing p(1−p) at the boundary. The criterion concerns conditional mean bit error, not the likelihood of improving a particular image. It uses the clean data only as a diagnosis. It would be leakage to choose the deployed filter with the evaluation answers.

An early derivation mishandled the isolated-center case by treating a center flip as if it had the same conditional law as an agreeing neighbor. Exhaustive enumeration rejected that equation before obtaining the diagnostic results. The corrected identity matches all eight triples at 51 noise levels. Independent tuple-based summation also reproduces every image risk for both position-sensitive rules. The result uses a known noise model and supervised calibration. We make no priority claim.

## Evidence scope

The evaluation ran locally with one hardware build worker, a 6 GiB reserve and per-command timeouts. The 420 main batches took 234.09 seconds elapsed after the build phase, writing 906,719,457 bytes of measured batch files. Host setup, measured simulation runtime, projected target time and switching cost are separate quantities. No paid compute, FPGA board or venue submission. Actual programming cost and out-of-family search performance remain open.
