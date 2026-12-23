# Status · 23 December 2026 UTC

[Full paper, 40 pages](output/pdf/successor-full.pdf) · [Review](flagship/REVIEW40.md) · [All 14 studies](flagship/STUDIES.md) · [Offline figure](flagship/delivery.html) · [Reproduction](MANIFEST.md) · [Storage](STORAGE.md)

**What we found.** With its earlier invention the simulated processor
met 84 deadlines in 96 searches. Without it the same processor met 82.
The fixed programmable rival met 88. Recognition missed the accuracy
requirement. The evidence does not show compounding after redesign costs.

**When to start building.** With one temporary return, splitting one
delivery in half can change the best first action. For all later
queues and all 20 recorded cost tables, building wins from 129,807
batches waiting now. Allow a return at each build and the cutoff falls
to 24,562. This assumes uninterrupted reading during construction and
charges only transfer and memory load for a temporary return.
[Proof and sensitivity](journal/RETURN.md) · `make returns`.

**Separate printing proof.** Two 1,440-slot examples force losses
of at least 1,115 and 900 presses before any improvement. Both require
single trades and no spare space. [Argument](bridge/CUT_BOUND.md) ·
`make cut-bound`.

**Reproduction.** [One clean export](flagship/replay-40.json) of
`8438883` passed all 16 report checks and rebuilt the paper byte for
byte without the local run archive. We used
`python3 -B tools/replay_reports.py tmp/pdfs/complete-review/unified --rebuild-full`
with REPORT_PY set to Python 3.12.16 and ReportLab 4.4.10.
`. tools/env.sh && make test` passed 302 tests. The offline delivery
calculator matched 3,960 reference values. The kit and full checks have
different scopes. See [the audit](flagship/REVIEW40.md).

**Run next** `make storage` before a large job and `make successor`
to check the paper offline. The next hardware test needs a controller
that can keep reading during a build. Time the return through its
first correct output with live state. No board run, outside replication,
human reader study, peer review or journal submission has taken place.
