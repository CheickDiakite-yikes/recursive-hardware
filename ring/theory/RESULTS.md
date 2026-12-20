# How many observations identify a rule?

The reversible step on two eight-cell configurations is `(b,x) → (x, b XOR F_r(x))`. The observation at depth d discards the first component after d steps from `(0,x)`. A bijection on pairs does not guarantee identification from an endpoint. All results here concern exact forward predictions on a finite ring, without noise. These are separate from the precommitted processor experiment.

## Finite proposition

For the 256 rules in the benchmark, the first **single** depth greater than one separating every rule is 13. At depth 13 at least four distinct starting states are necessary and four suffice, for example 0, 11, 85 and 127, with the corresponding 8-bit outputs observed. There are 162 minimum sets up to rotating each starting state. At depth 4 even the complete input domain produces just 230 distinct terminal maps. Four states suffice to identify that quotient, for example 1, 7, 91 and 127. A class of 17 includes both rule 72 in the development example and the always-zero rule. Observation depth is not a monotone design parameter. The class count drops again at 14.

## Finite proof and reproducibility

Every update commutes with circular translation by locality and the common lookup table. By induction so does the observation map, including initialization at zero. For any two rules, a particular starting state distinguishes them exactly when any rotation of that state does. The 256 starts reduce to 36 representatives. At a chosen depth evaluate every map, group identical words of 256 outputs, and take all unordered pairs of distinct classes. Mark a pair at a representative if its two predictions differ. A set of representatives works iff the union of its masks includes every pair. Enumerate subsets in order of increasing size, completing the first successful size. This method counts combinations of canonical starts, not different orientations.

`python3 -B -m ring.theory.cover tmp/cover.json` regenerates the certificate in [cover.json](../evidence/cover.json). `python3 -B -m ring.theory.check ring/evidence/cover.json` independently simulates every input at depths 1 through 16 using C++ arithmetic windows. It compares complete words, checks rotation covariance, then checks every combination at depths 4 and 13 by directly sorting outputs and counting distinct tuples. The two implementations agree. At those two depths the cardinality test checks 36 + 630 + 7,140 + 58,905 subsets each. Thus the lower bound on the number of inputs is exhaustive.

Depth one is deliberately excluded from the delayed question. A start containing all eight neighborhoods, e.g. decimal 23, exposes the truth table immediately. A second observation time can be a cheaper solution than a long single trajectory. Among pairs of distinct depths in 2 through 13, the earliest **last** step that permits full separation is 7, using steps 5 and 7 on all starts. Corrupting orbit bits can reverse the order of fitted losses. Even distinct noiseless maps at depth 13 may differ on just 24 of 2,048 output bits, which are correlated within rotations. No claim about noisy optimal experiment design follows from this theorem.

## Relevant work

[Toffoli and Margolus, ch. 14](https://people.csail.mit.edu/nhm/cam-book.pdf#page=154) give the reversible construction. [Formenti and Kamilya, Eq. 1](https://doi.org/10.4204/EPTCS.445.12) describe precisely the elementary second-order family used here and study dynamics of a particular rule. [Bołt, Baetens and De Baets, §II](https://arxiv.org/pdf/1508.05752) formulate identification as recovering the set of rules consistent with partial data. Our question fixes the observation times, restricts initialization and enumerates a bounded family. This literature check does not establish priority.
