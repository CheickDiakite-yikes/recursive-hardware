# Public-checkout reproduction record

20 December 2026 UTC. Same M4 Pro, new directories, no paid service. This is a reproducibility check by the original investigator. It is not an independent study.

## Rebuilds through hardware

A shallow clone of the public repository at [61b7cc1](https://github.com/CheickDiakite-yikes/recursive-hardware/commit/61b7cc1) supplied all design, firmware, tasks and archived traces. The host used the original pinned OSS CAD Suite and Zig toolchain through PATH. Every lineage used a separate new run directory. The selected examples were the first enabled-only deadline crossing and all five rejected G2 cases. No completed state, netlist or prebuilt Verilator executable from the original experiment was copied.

```sh
for seed in 10012 10008 10033 10079 10086 10088
do
  python3 -B -m ring.replicate ring/evidence/study.zip "runs/rebuild-$seed" "$seed" || exit 1
done
```

Each run reproduced the three stage rows, 15 placement results and 171 files, including 75 boot and execution logs. The engineering counts total 1,026 matching files and 90 matching placement reports at the level of utilization and Fmax. Placement inputs and solution hashes are not new independent experimental samples. The [machine-readable receipts](evidence/rebuilt.json) give the original archive digest, revision, counts and per-file hashes. Use the archive's stage receipts to locate originals. Replay on a different simulator build may require a fresh checkpoint.

The opening fork and first rejection also passed standalone `python3 -B -m ring.demo.live --live` and `python3 -B -m ring.demo.live --adverse --live`. These actually restore the archived checkpoint on a freshly built simulator and compare the four traces and operation digests.

## Artifact reproduction

A second fresh clone at [1ad4ccc](https://github.com/CheickDiakite-yikes/recursive-hardware/commit/1ad4ccc) passed `make ring-smoke`, `make minimal`, `make audit`, `make ring-paper` and `make ring-demo`. The report, interactive HTML, tables and generated TeX were byte-identical. A fixed timestamp and cached TeX dependencies were used. All 25 tests passed.

In local headless Chrome, desktop and phone viewports (1200 × 1000 and 390 × 880) passed start, pause, scrubbing, case switches, end, deadline, fault toggle, stress delays, bank width and reset checks. There was no horizontal overflow. These are simulated viewports, not a physical phone test.

## Final archive checks

A fresh public clone at [d089b13](https://github.com/CheickDiakite-yikes/recursive-hardware/commit/d089b13) passed `make ring-smoke` (29 tests), `make ring-paper` and `make ring-demo`. There were no changes to tracked files. Both the PDF and HTML matched the working copy byte for byte. From the repository root, run `shasum -a 256 -c ring/evidence/SHA256SUMS` to check the inputs and deliverables against the published inventory.

A first live run in that clean directory stopped before simulation because its own ignored .local/ tool installation was absent. With the original tool environment sourced **before** changing directories, `python3 -B -m ring.demo.live --seed 10037 --live` matched the four transcripts and transaction hashes, proved the rebuilt parent and detected the deliberate fault. This second enabled-only stream discovered rule 87 from rule 33. The enabled path needed 498,195 cycles and software needed 596,931 for the same work. The fixed unit needed 398,829. The host, toolchain and study inputs were shared.
