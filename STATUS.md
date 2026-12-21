# Status · 21 December 2026 UTC

**Current finding.** A simulated RV32I selector mined and used three operations from its own program. Each reduced the next search by 420 to 428 cycles. Software alone reconstructed every decision. A post hoc one-pass guest selector reached the same final executable in 86,075 cycles including profiling versus 257,322 for staged discovery. Five of 20 tied designs failed the area cap. This is a development result on one algorithm.

[Report](output/pdf/self.pdf) · [Commands and evidence](bootstrap/README.md) · [Review](bootstrap/reviewer.md) · [Claims](bootstrap/claims.csv) · [Earlier experiment](research/drift-status.md)

**Executed.** `make self-audit`, `make self-live GEN=1`, `make self-live GEN=2`, `make self-live GEN=3`, `make test`. A fresh public clone at 0d9863f passed 44 tests, rebuilt the same PDF, audited 74 forks and reran `make self-study TAG=clean` with 168 matching files and 12 identical routing summaries. Same Mac and toolchain. The complete [invocation list](bootstrap/README.md#record-and-artifacts) includes the second compiler build and census. All local compute.

**Resume** with `make self-live GEN=1`. The [next discriminating test](bootstrap/reviewer.md#test-that-could-change-the-conclusion) needs fresh selectors with overlapping chains and an equal-depth software competitor. No confirmatory deadline, independent lineage population, deployment, physical-board test, compounding result or venue submission. No access blocker.
