# Status · 21 December 2026 UTC

**Latest.** [One stamp comes home](output/pdf/sixteen.pdf) · [Interactive replay](crossing/sixteen.html) · [Methods and evidence](crossing/README.md). In an exact synthetic problem every optimal policy restores an original and worsens current printing before the next observation for 363/601 < p < 38/55. The learner saved 132.745 expected presses when the cue held and lost 235.789 after reversal. [Proof](crossing/REVERSAL.md) · [Separate word-support result](crossing/BOUNDARY.md).

**Hardware.** A compiled controller beat the better fixed endpoint in 27/32 streams before training. The permanent circuit beat it in 32/32. [Costs](crossing/cycles.json). No advantage over one-shot hardware, no compounding or physical measurement. [Earlier processor forks](turning/README.md).

**Executed.** `make crossing-audit`, `python3 -B -m crossing.audit --full`, `make minimal`, `make crossing-paper REPORT_PY=python3` with ReportLab 4.4.10 and Poppler. [Fresh export](crossing/reproduction.log) of d4cd56f matched six paired forks and 288 service traces with `make crossing-full TAG=recheck` in 235.2 seconds on the same Mac. The terminal controls and final paper were checked after that export.

**Resume** with `make crossing-audit`. Rebuild the processor demonstration with `make crossing-live TAG=fresh`. Independent review, natural workloads with unknown future operations, a new confirmatory sample and external publication remain open. No external submission.
