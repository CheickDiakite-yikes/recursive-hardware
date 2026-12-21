# Status · 21 December 2026 UTC

**Latest.** [The fourth plan](output/pdf/shared.pdf) and [interactive puzzle](turning/desk.html). Two incremental switches saved 152 and 160 simulated search cycles. Only the first installation cleared 1% on both jobs. The same final binary took 7,957 cycles to plan once versus 20,655 in stages. No evidence of compounding. [Evidence](turning/README.md).

**Mathematics.** [Draft proof](turning/PROOF.md) of a sharp swap bound at length three and unbounded distance at length four with bounded repetition. The small square goes from 223 to 222 presses via an unavoidable 245. [Exact checks](turning/boxes.json). Independent proof review and a realistic workload remain open.

**Executed.** `make turning-audit turning-full TAG=review` in a separate checkout on the same Mac. The table matched. `make minimal` and `make shared-paper REPORT_PY=python3` with ReportLab 4.4.10 and pdftotext check the tests and regenerate the paper. [Earlier study](shared/reproduction.md) · [All claims](shared/claims.csv).

**Resume** with `make turning-audit`. The next proposed study uses unrelated programs with overlapping instruction opportunities and measured implementation costs. No such test, blind confirmation, independent replication, physical measurement or venue submission has taken place.
