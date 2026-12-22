# One copy either way

Exploratory stress test specified 22 December 2026 UTC before running the variations. The seven-stamp example was engineered with a margin of one. The sensitivity question came after the certificate.

For every one of the 23 words, add one copy and remove one copy separately. All 46 weights remain positive. Keep all other weights, words, legal pieces, starting sets and moves fixed. For each altered job first ask whether **any** size-seven dictionary still wins. If so, ask whether any such win can now be reached with one spare without going over the new starting bill. Predict that there will be examples of both feasibility and obstruction among the surviving improvements. Report the full census, including rows with no remaining improvement. No significance test or population inference.

Project single-word stamps to whole words. Use all 16 shared subsets and all possible whole-word choices at each step. Buy the best independent whole words for the endpoint check. Search from the start with capacity eight for the path check. Log early exits with a path and failed searches with a closed component. The projection must preserve adjacency up to repetitions. Check the original case, reprice every success path and verify every failed boundary. Exclude no case. Timeouts remain unresolved.

## Result

The prediction failed. **Zero of 46 single-copy changes kept both a strict improvement and a one-spare obstruction.** Seven increases to an old weight and sixteen decreases to outside weights removed every strict win. In the opposite directions all 23 jobs still had a win, and every one had a safe path with one spare. These are neighbors of one constructed instance. They say nothing about their frequency on independent workloads. [All prices, paths and the original closed set](sensitivity.json) regenerate with `make seven-sensitivity`.

The [analysis](sensitivity.py) enumerates weighted whole-word choices for each shared subset by selecting the largest independent savings. It visits the projected state graph by breadth-first search. [A second segmentation routine](../bridge/check.py) confirms the optimum, reprices every success path and checks all exits from the original closed component. An arbitrary unprojected alternative could be upgraded to a projected one without raising its bill. The pilot ran the original and three variations before the full run. They are part of the census. There were no exclusions or timeouts.

## An exact radius, derived after the census

How many individual copy edits does it take to remove the obstruction? Keep the same words and starting box. Count additions and deletions equally, summing their absolute numbers across the words. Multiply every original count by any positive integer c. Then the smallest number of edits that can eliminate **either** the strict gain **or** the one-spare barrier is

    ceil(c / 3).

The distance to each failure event separately is the same.

**Lower bound.** Against the starting box, every fixed dictionary has a per-word difference of at most three presses in absolute value, because a four-letter word costs between one and four. An edit therefore changes any relative bill by at most three. The scaled goal wins by c. Every scaled one-spare path to an originally cheaper endpoint has some state costing at least c extra. To ensure a new endpoint cannot appear earlier, we also need a gap for the other finished boxes.

In the [hand table](PROOF.md), the only shared sets with M at most zero are empty and ABCD. At empty, dropping any old word contributes at least 72 to H. With all four shared pieces, each of the seven missing terms is strictly negative. Restoring even the least costly adds 36 above -1. With no old words restored, exchanging a top outside word for the next best outside word loses 108 presses in savings. The latter already uses its doubled prefix, so its whole stamp saves at most twice 18, against 144. Hence a tie after projection requires the original box. Before projection, replacing a private whole stamp by shorter pieces strictly raises its cost, as all seven places in either projected endpoint are needed. **Every other finished box is strictly worse than the start.** Integral bills give at least one press of slack, or at least c after scaling. Fewer than c/3 edits therefore preserve the unique winner and a strictly positive barrier. This also gives an open neighborhood for real weights.

**Two matching edits.** Let h = ceil(c / 3). Remove h copies of abcd. The winner saves three presses per copy there, so its advantage is gone. No other dictionary can gain against the start from that deletion, since the start spends four presses per copy. Instead add h copies of abcd. The [one-spare path](cert.json) holds abcd at its only state over budget. That state loses c presses before the edit and gains 3h relative to the start. All other states can only improve relative to it. The goal remains a strict win. The altered weights are positive in both cases.

Rescaling increases the integer edit distance and leaves all relative margins unchanged. This corollary gives a radius for this example only. The formulas and two constructive edits are tested on six scales including a large integer.

## Follow-up with fixed total weight

An [unprojected inventory](TRANSFERS.md) found the next seven-stamp price is 2,110, with three boxes at that price. It checked all 46 outcomes again. **Moving** a copy keeps the total fixed and costs two original edits. Of 506 possible directions, 52 still have a win and a barrier. Thirty leave all 58 crossing prices unchanged. The new test and its two distances were derived after the original census.
