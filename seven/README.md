# Seven is the first failure

22 December 2026 UTC · Computer-assisted result in the four-letter model

Start with distinct whole four-letter words in a full dictionary. Choose a destination of the same size whose weighted printing cost is no higher. Change one entry at a time. One extra usable slot suffices for **every destination changing up to six entries**. At **seven**, it can be impossible even to reach *any* improvement with one spare, however many detours are allowed.

The upper side combines the [hand proof for up to four changes](../bridge/STAGING.md) with the [five- and six-change calculation](../bridge/stage_solver.py) over arbitrary nonnegative real charges. Both Z3 and cvc5 returned unsatisfiable for obstructions in every legal graph class. Those results depend on the common reduction. The seven-change side below has a stand-alone, integer-only verifier. The breakpoint counts entries changed, not letters in a word, pair support, or the number of operations along a path.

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

Start with the seven words in the first four rows. This is the unique set of the seven heaviest words. The only better dictionary holds AA, BB, CC, DD, abcd, efgh, ijkl. The old words lose 646 presses. The other words gain 432 + 215 = 647. The bill falls from 2,082 to 2,081.

| Extra slots | Lowest possible peak | Loss above start | States reachable one below the peak |
|---:|---:|---:|---:|
| 0 | 2,227 | 145 | 39 |
| 1 | 2,083 | 1 | 244 |
| 2 | 2,082 | 0 | The starting state exceeds that lower ceiling |

For the endpoints, only AA, BB, CC and DD help on two or more distinct words. Upgrade any other stamp to the whole word it serves and pad if necessary. After each of the 16 shared subsets, buy whole words by their remaining savings. Only one completion beats the start. It uses all four shared stamps and three private whole words. Replacing any of those three with a shorter private piece loses its one-press printing. This proves uniqueness even before projection.

For the peak, [cert.json](cert.json) contains three actual paths and two closed sets. Each path attains the claimed peak. For the first two peaks, drop the ceiling by one. Starting in the listed set, **every** add, removal or swap leading outside it breaks that ceiling. No state inside it is a cheaper finished box. This rules out cycles, alternate private pieces, extra intermediate states and attempts to free a slot early. For the last peak, use the starting cost itself as a lower bound.

## Check directly

From the repository root, run `python3 -B seven/check.py`. It needs only Python 3.10 or later and the two JSON files in this directory. It checks every one of the 23 words under every subset of its possible pieces against a second segmentation algorithm. Then it checks the endpoints, transitions, both boundaries and the upper paths. It imports no search code. [search.py](search.py) regenerates the evidence using the earlier eight-segmentation evaluator.

This example is a mathematical construction. It uses the exact same rules as the one-spare theorem. It does not measure industrial frequency, physical area, search time or recursive speedup.
