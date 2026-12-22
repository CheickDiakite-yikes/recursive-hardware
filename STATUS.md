# Status · 22 December 2026 UTC

[The eighth stamp](output/pdf/eighth.pdf) · [Offline replay](eighth/eighth.html) · [Proof](eighth/README.md) · [Circuit analysis](eighth/RESULTS.md) · [Manuscript review](eighth/REFEREE.md) · [Manifest](MANIFEST.md)

**New cost check.** On the same overlapping cases, allowing smaller tables and shorter references saved 4.42% of the simple format's bits. Adding mixed fragments saved a further 0.367% before search or installation. [Methods, rival formats and clean replay](analysis/FRAMES.md). Run `python3 -B -m analysis.compact` (11.2 s). No live update or new hardware trial. The clean export at 760e44a passed 140 tests.

**One spare first fails at eight changes when no two outgoing words use the same pair of distinct arriving stamps.** Start with whole four-letter words and allow atomic exchange. An order goes from 852 presses to 846. The minimum peaks with zero, one and two spares are 942, 858 and 852. [Repeating a pair improved the margin](eighth/MARGIN.md). The [earlier threshold of seven](seven/PROOF.md) holds when a distinct pair can repeat.

On 12,616 block-and-capacity cases from 20 EPFL circuits, one spare suffices from **every** best whole-word start to **every** cheapest box. Sixteen cases need it. A cheaper box always exists within three entries when improvement is possible. [Eight cases require four moves at minimum space](eighth/RESULTS.md), six even with one spare. Thirty cases needed seven or eight changes for an optimum from the byte-order start. Each admits a direct descent without a spare. Some other orders fail. Equal-price swaps explain how to reach the six-change guarantee.

The [clean rebuild](eighth/receipts/rebuild/events.jsonl) regenerated nine outputs. Review added a six-letter counterexample at six entries, an exact minimum payload of 36 bytes for the 852 job and the 9/70 adverse order count at mem_ctrl block 75. Run `make eighth-audit` to include all checks. Page 15 carries a standalone verification route using the PDF attachments.

The [clean export of the final 15-page edition at 30a4832](eighth/receipts/manuscript/README.md) passed `python3 -B -m unittest discover -s tests -v` (134 tests), `make eighth-audit`, `make seven-audit`, `make eighth-demo` and `make eighth-paper REPORT_PY=python3`. Both outputs matched byte for byte. Running `pdfdetach -saveall eighth.pdf` then `python3 -B referee.txt` reproduced page 10 from the PDF alone.

The claim concerns presses. The [processor history](rewire/README.md) still loses 26.52 seconds after modeled routing. No net recursive compounding, physical-board result, human peer review or venue submission. The true margin beyond the stated uniform family remains open. The next hardware comparison needs a live writer with identical storage, bandwidth and installation budgets.
