# Execution and reproduction record

## Portable artifact

At [c924a31](https://github.com/CheickDiakite-yikes/recursive-hardware/commit/c924a31) a fresh shallow clone of the public repository used the original Mac toolchain and cached TeX dependencies. We sourced tools/env.sh in the tool installation directory before changing directories to that clone. The working tree stayed clean after the following commands.

```sh
make drift-test
make drift-figures REPORT_PY=python3
make drift-paper
make drift-demo
make drift-live
git diff --exit-code
```

Use a Python interpreter with ReportLab 4.4.10 for the optional figure rebuild. All 38 tests passed. The original PDF and HTML SHA-256 digests were 216318afb2366047fd961c22cc3c57a927f1cf0a233c5080f8a64245d2a0af37 and 8be237d1d1850595559f1395e9586cc78783568ccf503f9f06dff8b6ee793a15 respectively. This reruns the archive checks and two RTL forks on one host. It does not constitute independent laboratory replication. Both the 1200- and 390-pixel headless Chrome checks passed stream changes, switch costs, early stopping, job playback, primary tie, digit selection and overflow detection.

The [checksum inventory](evidence/SHA256SUMS) is relative to the repository root. Use `shasum -a 256 -c drift/evidence/SHA256SUMS`. The Python audit verifies the locked task hashes, per-run receipts, score traces, operations, memory image construction and selected proof and route reports. The archive is split into trials.zip and bank-ops.zip. Hardware reports remove machine-specific project path prefixes. The local original run is append-only. The public zip omits object files, duplicate RAM images, most checkpoint copies and empty simulation errors. Checkpoint hashes remain available, with at least the initial task of each stream saved. The live command rebuilds a checkpoint from RAM, compares its digest, restores it twice and checks the events.

## A fresh hardware campaign

Use a new checkout with installed tools. Retain the relative paths below. The earlier 96-stream paper and its protocol under ring/ are independent. The new full build is much more expensive than the archive audit. Reserve at least 4 GiB beyond the enforced 6 GiB free-space margin. Do not write into an earlier run. Commands are serial. Interrupted builds using per-attempt receipts and the main study resume by repeating the same command. Feasibility sweeps without per-attempt receipts require a new directory.

The two pilot commands and first 20 screens are recorded in [pilot.md](protocol/pilot.md) and [design.md](design.md). The development version of the runner was 57ed5e7 before adding the early exit and compact unit. It is unnecessary to rerun the pilot or regenerate the freeze to use the locked schedule. The UCI raw zip is required for fresh generation only. Its source and checksum are in [sources.md](sources.md).

```sh
. tools/env.sh
mkdir -p runs/drift
curl -fsSL 'https://archive.ics.uci.edu/static/public/80/optical+recognition+of+handwritten+digits.zip' -o runs/drift/optdigits.zip
python3 -B -m drift.build runs/drift/cores s2 d0 d1 d2 d3 d4 d5 d6 d7 d
python3 -B -m drift.bank runs/drift/cores m15 m3 m5 m7 m9 m11 m13 n3 n5 n7 n9 n11 n13 n15
python3 -B -m drift.sweep runs/drift
python3 -B -m drift.chisel runs/drift/rewrite
python3 -B -m drift.admit runs/drift
python3 -B -c 'from drift.freeze import *; p=Path("runs/drift"); h=select(p); qualify_extra(p,h); require(h==load("drift/protocol/confirm.json")["hardware"],"different mapping or timing")'
make drift-resume
python3 -B -m drift.export runs/drift runs/drift/trials.zip confirm01
```

A version-specific routing or tool mismatch must be recorded as a different engineering environment. Never replace the original protocol to force agreement. The original trial command was `python3 -B -m drift.study runs/drift runs/drift/confirm01 drift/protocol/confirm.json drift/protocol/confirm-lock.json`. Actual measurements used the eight-way kernel loops for hardware and a separate four-way build as an extra RV32I comparison. The hand-built direct challenger has the same counter and interface for every specialization. One odd multiplier changes physical connections in each rotating bank. The direct all-operation circuit 101 is proven and simulated from its actual RTL. Its timing is identical to a zero-wait implementation with a different population counter used for the 2,400-cell short-search diagnostic.

For offline correctness on new outputs compare job names, clean-input hashes, choices and cycle values in each new outcome.json with the corresponding member of trials.zip. Wall times, paths and receipts containing them are intentionally run-specific.

## Additional controls and failure log

The parameterizations with high area are retained in hardware.zip. The other engineering commands used in generating the screen archives were as follows.

```sh
python3 -B -m drift.layout runs/drift/layout q1 q3 q5 q7 q9 q11 q13 q15 p1 p3 p5 p7 p9 p11 p13 p15
python3 -B -m drift.cross runs/drift/cross
python3 -B -m drift.study runs/drift runs/drift/dry01 drift/protocol/dry.json
python3 -B -m drift.control runs/drift
python3 -B -m drift.short_control runs/drift
```

The exploratory short-control replay reads the public trials.zip. The original supplement command `python3 -B -m drift.supplement runs/drift` writes a new controls archive and intentionally refuses to overwrite a previous one. Run without arguments to recheck the existing archive. The original diagnostic split was created once with `python3 -B -m drift.diagnostic runs/drift/optdigits.zip`. Use `python3 -B -m drift.diagnostic` on the public copy.

Two early summary attempts failed because a script imported a function from the wrong module and a control record was nested one level deeper than the reader expected. The original measurement files were unchanged. A subsequent invalid risk expression failed its isolated-center test. Corrected code and negative tests are retained. We tested a duplicate-bit counter mutation, corrupted instruction operands, absent evidence, changed timing and adverse seed 52014. Fresh reproduction uses exactly the chosen eight radii. Alternative compiler maps and larger search spaces can change the area breakpoints.
