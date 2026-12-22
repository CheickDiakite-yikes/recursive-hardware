# Status · 22 December 2026 UTC

[Full paper, 28 pages](output/pdf/successor.pdf) · [Interactive figure](flagship/figure.html) · [Methods](flagship/README.md) · [Second full review](flagship/READER_REVIEW.md) · [Earlier checks](flagship/REVIEW.md)

Across 96 paired simulated searches, using a circuit the processor
had chosen saved 9.64% of the next deadline. Two extra searches
delivered a useful answer in time. The programmable rival won every
full search in 88 accepted three-stage sequences. We have no evidence
of compounding after costs.

**Review changed the interpretation of page 15.** Only the custom
program prepared rule lists inside the timer. We ran 54 fresh simulations
on the same hardware models. The fastest tested custom routine beat
the fastest tested programmable routine on all nine batches by
1,153–1,220 ticks per 32 drawings. [Reading evidence](flagship/matched/README.md).
The original schedule bound holds only at the earlier rates and prices.
Pulse II failed its prespecified accuracy requirement. [Drawing audit](flagship/handwriting.json).

Run `make successor` next. From a clean export of `251181f` this took
13.945 s. `make successor-paper REPORT_PY=python3` with ReportLab 4.4.10
produced identical bytes in 0.668 s. Largest child used 239,501,312 bytes.
We ran `make test` (281 passed), `python3 -B -m flagship.navigation`
and `node flagship/figure.test.cjs` (396 offline comparisons).
[Commands and evidence](MANIFEST.md). Local logs are in `runs/review28/`
and `runs/flagship/replay-251181f.log`.

No replay blocker. The revised routines still need full schedules with
search, missing rules, program changes and repeated build measurements.
No new routing, physical board, human comprehension study, outside
replication or peer review in this revision.
