# Can a learned local rule help recover a different one?

[Technical report](../output/pdf/ring.pdf) · [Download the replay](https://raw.githubusercontent.com/CheickDiakite-yikes/recursive-hardware/main/output/replay.html) · [Protocol](protocol/confirmatory.md) · [All paired outcomes](tables/pairs.csv) · [Claims](paper/claims.csv) · [Critical review](paper/reviewer.md)

**Yes, within this simulated family.** Enabling an inherited instruction saved an estimated 9.64% of a 500,000-cycle search deadline (paired 95% interval 8.78% to 10.46%). The count of on-time, verified successors went from 82 to 84 of 96. A fixed programmable bank reached 88 under the same qualification rule. It also finished each of 264 fixed-work comparisons in fully admitted chains earlier than the staged design. A narrower implementation retained a lead despite seven extra wait cycles. Repeated redesign has no demonstrated advantage here.

## Watch a fork

Save [replay.html](../output/replay.html) locally and open it in a browser. The page works offline. It starts on the first assignment where only the enabled arm beats the deadline. Click **Adverse case** for the first rejection. Under **Stress test** vary service time and the number of outputs a fixed unit computes in parallel. All timestamps come from simulation logs. The page does not simulate a processor in JavaScript.

Run `make ring-live` from the repository root to build a fresh parent implementation, run its proof, restore one saved checkpoint for four RTL replays, compare exact instruction transaction hashes and inject a deliberate wiring fault in a separate SAT check. For a different example, run `. tools/env.sh` then `python3 -B -m ring.demo.live --live --seed 10008`. Full build-specific checkpoints require the recorded Verilator release. Rebuild a whole lineage from its inputs with `make ring-replicate`.

| Stream 10012 | Full cycles | Qualifies by 500k |
|---|---:|---|
| Fitted rule 216 enabled | 444,302 | Yes |
| Same CPU, optimized RV32I | 531,590 | No |
| Programmable bank | 357,016 | Yes |

All paths select rule 104. It improved future validation cycles by 17.14%. The rejected case, stream 10008, produced six equal minima. The oracle verifies that any progress attributable to hardware is compatible with the same candidate decisions. [How the system works](summary.md).

## Check the evidence

All commands run from the repository root. Python 3.10 or later, Make and C and C++ compilers suffice for the archive checks. Use Python 3.14.6 for the exact original environment. See [installation](../README.md#commands-and-dependencies) and [versions](../evidence/start/versions.txt). HDL replays also need the pinned OSS CAD Suite and Zig 0.14.1. Run `tectonic -o output/pdf ring/paper/ring.tex` once to cache the TeX inputs. No synthesis service, API credentials or board are needed.

| Command | Work |
|---|---|
| `make ring-smoke` | Tests and two console replays |
| `make ring-audit` | Recompute full candidate scores in C, parse traces, verify scope, rebuild all CSVs including follow-ups |
| `make ring-theory` | Check minimum inputs, classification and eventual observability independently |
| `make ring-demo` | Rebuild the interactive page from the archives |
| `make ring-paper` | Audit, check the paper assertions, regenerate figures and compile the PDF offline |
| `make ring-env` | Check versions and frozen sources |
| `make ring-live` | Rebuild and prove the primary example, check both modes and a mutant |
| `make ring-formal` | Run the 42-step integration check and three broken implementations |
| `make ring-replicate TAG=fresh` | Rebuild and compare all three searches and 15 placements for the opening example |
| `make ring-batch TAG=fresh` | Run or resume the entire frozen study in a fresh local directory |

The 96-stream batch ran serially in 4,304.84 seconds and used about 2.4 GiB of raw storage on a 12-core Apple M4 Pro with 24 GiB RAM. Allow 5 GiB plus a 6 GiB reserve and a separate allowance for installed tools. Use the same output path for resumption. It checks source, manifest and stage file hashes. Do not edit source files that are part of the freeze. Keep revised experiments and their hypotheses separate.

## Original execution manifest

Before the following steps, run `. tools/env.sh`. These are the original command paths. Fresh reruns should use new run directories. The first three development studies tune the implementation. The test protocol was locked at [4811cbc](https://github.com/CheickDiakite-yikes/recursive-hardware/commit/4811cbc). Do not rerun the lock generator against an existing lock.

```sh
python3 -B -m ring.feas runs/ring/screen01
python3 -B -m ring.probe runs/ring/probe01
python3 -B -m ring.lineage runs/ring/size01 ring/protocol/size.json
python3 -B -m ring.packed.tune runs/ring/size01 runs/ring/tune01
python3 -B -m ring.packed.study runs/ring/dry01 ring/protocol/dry.json
python3 -B -m ring.development runs/ring tmp/development.json
python3 -B -m ring.results.export runs/ring/dry01 tmp/dry.zip
python3 -B -m ring.packed.study runs/ring/confirm01 ring/protocol/confirm.json
python3 -B -m ring.infer runs/ring/confirm01
python3 -B -m ring.results.export runs/ring/confirm01 tmp/study.zip
python3 -B -m ring.results.native tmp/study.zip runs/ring/native01
python3 -B -m ring.results.analyze tmp/study.zip tmp/tables runs/ring/native01/native.json
python3 -B -m ring.formal.check runs/ring/formal01
python3 -B -m ring.latency.run ring/evidence/study.zip runs/ring/delay01
python3 -B -m ring.latency.run pack runs/ring/delay01 tmp/latency.zip
```

The actual new study archive was written under runs/ then moved to evidence by [next.sh](next.sh). The same applies to [test-delay.sh](test-delay.sh). Use `mkdir -p tmp` before replays. The exact core implementations, admission records, raw events and hashes are in [study.zip](evidence/study.zip). Read [archive format](results/README.md) and [cost assumptions](results/metrics.md). Original detailed timings are in [host.csv](tables/host.csv). Original failed attempts remain under ignored local runs/.

* [Independent timing model](protocol/latency.md) and [measured delay results](tables/delay.csv) use seven delay settings and disabled controls.
* [Reduced-width alternatives](folded/README.md) and [compiler sensitivity](sensitivity/reproduce.md) are post hoc and use the same tasks. They do not supply independent inferential replication.
* [Active unrelated instructions](peer/reproduce.md) saved 0.033% against optimized software. [Six clean rebuilds](reproduction.md) document trace and placement identity.
* [Finite identifiability results](theory/RESULTS.md) use exhaustive population calculations with no sampled outcomes. [Adverse matches](tables/alias.csv) and [alternative deadline cuts](tables/budget.csv) are explanatory diagnostics.
* [Literature](../research/prior_art.md), [session record](STATUS.md), [per-placement measurements](tables/routes.csv), [raw metrics](tables/work.csv), [deployment scenario](tables/deployment.csv), [portable aggregate](tables/summary.json) and [firmware tuning](tables/compiler.csv) support the report.

PicoRV32 retains its original permissive notice. The QiMeng fixture and earlier three-operation pilot are outside this study. No peer review, independent laboratory or silicon measurement is implied.

## Why a deadline can change the apparent result

The frozen deadline yielded **two extra successes**. A retrospective analyst could have reported **52 extra successes** from those same traces simply by choosing a different cutoff. The largest gaps occur at 321,590–323,975 and 325,008–325,604 cycles, inclusive. By 955,767 cycles all three policies have finished the same 91 eligible cases. The five rejected candidates never count. These are counterfactual cuts of fixed-work traces, with no new samples or change to the primary decision.

The comparison with fixed hardware is stronger. On each of the 91 eligible primary searches, the fixed programmable unit finished before the inherited path, which finished before software. Thus no common deadline can give staging a strictly higher success count than the fixed unit on these traces under common admission. This argument covers all nonnegative deadlines, including those outside the plotted range.

Run `python3 -B -m ring.results.deadlines` for the [exact calculation](tables/deadlines.json). For any deadline B, summing the difference in on-time counts over integer deadlines 0 through B−1 gives the total capped cycle saving. A completion at t contributes max(0, B−t) to this sum. At the locked cutoff this recovers 4,628,227 cycles divided by 96 × 500,000 for the reported mean fraction. The script compares changes at event times with a dense integer sweep and checks all 57 earlier grid points.
