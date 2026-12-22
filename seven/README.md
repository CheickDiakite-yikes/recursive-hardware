# Seven is the first failure

22 December 2026 UTC · Computer-assisted result in the four-letter model

[Read the nine-page report](../output/pdf/seven.pdf) · [Download the offline demonstration](https://github.com/CheickDiakite-yikes/recursive-hardware/raw/refs/heads/main/seven/seven.html) · [Read the review](REVIEW.md)

Start with distinct whole four-letter words in a full dictionary. Choose a destination of the same size whose weighted printing cost is no higher. Change one entry at a time. One extra usable slot suffices for **every destination changing up to six entries**. At **seven**, it can be impossible even to reach *any* improvement with one spare, however many detours are allowed.

**Two spares always suffice at seven.** The [full proof](PROOF.md) includes a 16-row argument for the obstruction and a [small certificate](layer.jsonl.xz) covering every case from three to six. Check both sides in about two seconds with `make seven`. The two checkers use only Python 3.10+ and the standard library. They import no project code and need no solver. The breakpoint counts replaced entries, regardless of the number of operations along the path.

## The seven-entry example

A press prints any single letter or one purchased substring. Words are printed separately and repriced optimally after every move. We allow all 115 possible substrings of length two through four, including ones useful on just one word. A step adds, removes or swaps at most one entry on each side. The cost ceiling compares each state with the start. The extra space must be returned.

| Copies per word | Words |
|---:|---|
| 97 | AABB, BBAA, AACC, CCAA |
| 78 | AADD |
| 72 | BBCC |
| 108 | BBDD |
| 48 | abcd, efgh, ijkl |
| 16 | AAmn, AAop, AAqr, BBst, BBuv, BBwx, CCyz, CC01, CC23 |
| 17 | DD45 |
| 18 | DD67, DD89, DDEF |

Start with the seven words in the first four rows. This is the unique set of the seven heaviest words. The only better dictionary holds AA, BB, CC, DD, abcd, efgh, ijkl. Printing the old words takes 646 more presses. The other words save 432 + 215 = 647. The bill falls from 2,082 to 2,081.

| Extra slots | Lowest possible peak | Loss above start | States reachable one below the peak |
|---:|---:|---:|---:|
| 0 | 2,227 | 145 | 39 |
| 1 | 2,083 | 1 | 244 |
| 2 | 2,082 | 0 | The starting state exceeds that lower ceiling |

For the endpoints, only AA, BB, CC and DD help on two or more distinct words. Upgrade any other stamp to the whole word it serves and pad if necessary. After each of the 16 shared subsets, buy whole words by their remaining savings. Only one completion beats the start. It uses all four shared stamps and three private whole words. Replacing any of those three with a shorter private piece loses its one-press printing. This proves uniqueness even before projection.

For the peak, [cert.json](cert.json) contains three actual paths and two closed sets. Each path attains the claimed peak. For the first two peaks, drop the ceiling by one. Starting in the listed set, **every** add, removal or swap leading outside it breaks that ceiling. No state inside it is a cheaper finished box. This rules out cycles, alternate private pieces, extra intermediate states and attempts to free a slot early. For the last peak, use the starting cost itself as a lower bound.

## Check directly

From the repository root, run `python3 -B seven/check.py`. It needs only Python 3.10 or later and the two JSON files in this directory. It checks every one of the 23 words under every subset of its possible pieces against a second segmentation algorithm. Then it checks the endpoints, transitions, both boundaries and the upper paths. It imports no search code. [search.py](search.py) regenerates the evidence using the earlier eight-segmentation evaluator.

Run `make seven-test` for the negative controls. To regenerate the evidence with the original solver, use `make seven-rebuild TAG=fresh` with Z3 4.15.5 on the path. Allow several minutes. Keep the tag to resume an interrupted job and use a new one to start over. [hints.py](hints.py) asks Z3 for small schedule families. [generate.py](generate.py) builds integer certificates using exact pivots. Different solver versions can select different families. The rebuild target tests byte identity on the original stack. A different valid proof can be checked directly with `seven.upper.verify` on the decompressed lines.

This example is a mathematical construction. It uses the exact same rules as the one-spare theorem. It does not measure industrial frequency, physical area, search time or recursive speedup.

## What changes the answer?

Try **Add one copy of abcd** in the one-spare demonstration. The same move goes from one over the limit to two under. Across [all 46 single-copy edits](SENSITIVITY.md), exactly half eliminated all wins and half let one spare work. None preserved both the gain and the obstruction. The edit distance for c repetitions is exactly ceil(c/3). Run `make seven-sensitivity` to check the full table.

When the print run stays at 1,005 copies, [52 of 506 one-copy transfers](TRANSFERS.md) preserve both the gain and the obstruction. Of those, 22 change a price in the decisive set of 58 boxes. For c repetitions it takes at least ceil(c/5) transfers to open a winning route and ceil(c/4) to erase every win. Both bounds are attained. Run `make seven-transfer` to regenerate the table.

The [coverage version](COVERAGE.md) isolates the effect of the two possible orders of a pair of pieces. It gives sharp first failures at seven, six and five as more repeated overlaps are allowed. It comes with [30 more cases](extra.jsonl.xz) and a separate exhaustive test of three weighted set systems. If operations must be separate insertions and deletions, [one more slot](PROOF.md#what-if-a-write-and-a-deletion-must-be-separate) exactly reproduces each of the atomic-swap peaks.

A [fresh export of ea8c783](receipts/events.jsonl) passed 105 tests, both archived QiMeng checks, the bridge audit and a byte-for-byte regeneration of both dictionary certificates. This was a same-machine rerun. The expanded coverage checker came later.

The [second clean export](receipts/final/events.jsonl) at a9d12cc checks all 108 tests, the extension, sensitivity analysis and the generated HTML and PDF. The [published digests](receipts/final/hashes.json) cover the eight key files. Run `make seven-audit` to check the results and receipts offline. To regenerate just the report and interactive file use `make seven-demo seven-paper REPORT_PY=python3` with ReportLab 4.4.10.

The [reviewed edition](receipts/referee/events.jsonl) at 8c9d140 passed 114 tests and reproduced the nine-page paper and transfer data byte for byte. The [original eight pages](receipts/referee/f2de93f.pdf) remain available for comparison. See the [response to both automated reviews](REVIEW.md).
