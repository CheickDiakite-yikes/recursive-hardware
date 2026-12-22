# Status · 22 December 2026 UTC

## Pulse

[Workbench](pulse/studio.html) · [Circuit kit](pulse/pulse-kit.zip) · [Illustrated report](output/pdf/pulse.pdf) · [Evidence](pulse/reproduction/README.md) · [Review](pulse/REVIEW.md)

**Exactly 35 and 60 of 64 original pixels are necessary and sufficient**
for the two fitted nearest-template classifiers. An independent structural
checker verified all four elaborated circuits before mapping. Dedicated
logic fell from 1,128 to 768 and from 1,312 to 1,274 cells. Keeping the
full count on the Optical processor increased area from 1,831 to 1,917.

The four rebuilds lost to a writable mask, 21.21 s versus 97.45 ms after
startup in the 25 MHz model. The four-row accuracy targets failed. A later
scheduling comparison saved 13,622 cycles on Semeion and 13,624 with no
signal. No evidence of recursive compounding or physical-board speed.

Latest commands included `make pulse`, `make test` (204 passed),
`make pulse-rebuild TAG=clean`, `python3 -B -m pulse.structure --rebuild runs/fresh-graphs`
and `make pulse-paper` with ReportLab 4.4.10. The clean hardware replay
took 206 seconds. [Comparison](pulse/reproduction/comparison.json).
Start with `make pulse` to replay offline or `make pulse-compile TAG=mine`
for a new export. No board, third-party replication or human peer review.

## Earlier work

[The eighth stamp](output/pdf/eighth.pdf) · [Proof](eighth/README.md) · [Review](eighth/REFEREE.md) · [Frame costs](analysis/FRAMES.md)

**One spare first fails at eight changes when no two outgoing words use the same pair of distinct arriving stamps.** Start with whole four-letter words and allow atomic exchange. An order goes from 852 presses to 846. The minimum peaks with zero, one and two spares are 942, 858 and 852. [Repeating a pair improved the margin](eighth/MARGIN.md). The [earlier threshold of seven](seven/PROOF.md) holds when a distinct pair can repeat.

On 12,616 block-and-capacity cases from 20 EPFL circuits, one spare suffices from **every** best whole-word start to **every** cheapest box. Sixteen cases need it. A cheaper box always exists within three entries when improvement is possible. [Eight cases require four moves at minimum space](eighth/RESULTS.md), six even with one spare. Thirty cases needed seven or eight changes for an optimum from the byte-order start. Each admits a direct descent without a spare. Some other orders fail. Equal-price swaps explain how to reach the six-change guarantee.
