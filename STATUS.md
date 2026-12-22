# Status · 22 December 2026 UTC

[Focused manuscript](output/pdf/when.pdf) · [Reproduction](journal/README.md) · [Review](journal/REVIEW.md) · [28-page overview](output/pdf/successor.pdf) · [Manifest](MANIFEST.md)

**Strongest result.** With a programmable processor available, two
jobs with the same present and total demand can require opposite
immediate upgrades. This holds in a model with one change per gap,
5–32 s build prices and 99.5–100% overlap, even with equal prices.
A paid temporary return to the programmable machine removes the
conflict at recorded prices and full overlap. See page 10 and
[price controls](journal/MECHANISM.md).

Each newly wired rule saved 66,662 simulated ticks in the next search
versus keeping the previous circuit. The programmed rival finished
the short job sooner when both starting machines were ready. The
handwriting quality gate failed. No compounding after costs, measured
board, implemented overlap controller, outside replication, human
readability trial or journal submission.

**Run next** `make journal-audit`. From a clean export of `7b454e1`
this took 87.967 s on the M4 Pro (24 GiB, macOS 26.7.4, arm64).
`make journal-paper REPORT_PY=python3` with ReportLab 4.4.10 took
1.669 s. PDF and evidence archive matched byte for byte. Largest
child RSS was 362,708,992 bytes. Log in `runs/journal/replay-7b454e1.log`.
`. tools/env.sh && make test` passed 281 tests. The focused audit
adds 20 unit tests, trace replays and adversarial checks. The original
64-run recorder used too small an offline decoder. The [bounded
replay](journal/replay_unequal.py) recovers all 64 saved hashes.

The next physical test needs a board and controller that can serve
batches while a host builds an update. Time the switch back to P,
including state movement. The present article is ready for author
review as an exploratory scheduling study. The private Word file
remains outside Git. Restore disk headroom before new large builds.
