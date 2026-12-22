# Status · 22 December 2026 UTC

[Full paper, 28 pages](output/pdf/successor.pdf) · [Interactive figure](flagship/figure.html) · [Methods](flagship/README.md) · [Review](flagship/REVIEW.md) · [Original study notes](https://github.com/CheickDiakite-yikes/recursive-hardware/blob/b245b5e556df6fbadfb7fd12337e2a38bb6606a9/STATUS.md)

A circuit chosen by the simulated processor saved 9.64% of its next
search budget across 96 paired trials. The fixed programmable design
finished first in all 264 full comparisons across 88 accepted histories.
We have no evidence that redesign compounded after costs.

The new handwriting comparison holds the final circuit fixed. All
seven early schedules lose to waiting. At the original and repeated
matched prices, no distribution of additional batches across the
three gaps makes early building beat both ways of waiting. The identity
of the faster waiting strategy depends on workload and startup.
[Page 25](output/pdf/successor.pdf#page=25) shows an adverse price change.

Run `make successor` next. A clean export of `b245b5e` checked 14 source
papers and 92 inputs in 17.48 seconds. `make successor-paper REPORT_PY=python3`
with ReportLab 4.4.10 rebuilt identical bytes. Also ran `make test`
(277 passed), `python3 -B -m flagship.navigation` and
`node flagship/figure.test.cjs` (216 offline states). Local logs are in
`runs/flagship/`. [Full reproduction commands](MANIFEST.md).

No new routing, physical tests, independent replication or formal
review in this synthesis. The open hardware test needs unfamiliar
work with useful operations that cannot all fit in a single fixed
design and prices measured for those changes. No blocker to replay.
