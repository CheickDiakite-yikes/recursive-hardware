# Status · 22 December 2026 UTC

## Pulse II

[Paper](output/pdf/pulse-ii.pdf) · [Offline lab](edgepulse/lab.html) · [Methods](edgepulse/README.md) · [Terminal comparison](edgepulse/TERMINAL.md) · [Proof](edgepulse/PROBES.md)

**Building only the final design reached the same circuit sooner.**
Four builds lost 36.34 s on Optical and 41.48 s on Semeion to searching
on the programmable processor and building once, using matched prices
after startup. The gap persists for identical subsequent G4 service.
Each added layer saved 76,800 search cycles even on blank input.
The paid compounding and accuracy gates failed. Two previously studied
histories, simulated at 25 MHz with free transfer. No board or human review.

Ran `make test` (270 passed), `make edgepulse-test` (66 passed),
`make edgepulse-rebuild TAG=integrated`, `python3 -B -m edgepulse.terminal runs/edge-terminal`
and `make edgepulse-paper` with ReportLab 4.4.10. A clean export of
`c8f844b` replayed the archives and reproduced the PDF byte for byte.
Start with `make edgepulse` or rebuild the last-choice experiment with
`make edgepulse-terminal TAG=mine`. No known blocker to local replay.
We have yet to test costly service between generations or a family too
large for the fixed core under the same cap.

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

Run `make pulse` or `make pulse-compile TAG=mine` for a new export.
[Earlier reproduction](pulse/reproduction/comparison.json).

## Earlier work

[The eighth stamp](output/pdf/eighth.pdf) · [Proof](eighth/README.md) · [Review](eighth/REFEREE.md) · [Frame costs](analysis/FRAMES.md)

**One spare first fails at eight changes when no two outgoing words use the same pair of distinct arriving stamps.** Start with whole four-letter words and allow atomic exchange. An order goes from 852 presses to 846. The minimum peaks with zero, one and two spares are 942, 858 and 852. [Repeating a pair improved the margin](eighth/MARGIN.md). The [earlier threshold of seven](seven/PROOF.md) holds when a distinct pair can repeat.

On 12,616 block-and-capacity cases from 20 EPFL circuits, one spare suffices from **every** best whole-word start to **every** cheapest box. Sixteen cases need it. A cheaper box always exists within three entries when improvement is possible. [Eight cases require four moves at minimum space](eighth/RESULTS.md), six even with one spare. Thirty cases needed seven or eight changes for an optimum from the byte-order start. Each admits a direct descent without a spare. Some other orders fail. Equal-price swaps explain how to reach the six-change guarantee.
