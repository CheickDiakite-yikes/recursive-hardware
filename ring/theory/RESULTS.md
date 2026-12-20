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

## When does an inherited rule conceal its successor?

This is a population calculation added after freezing the processor protocol. No assigned outcome enters it. Let F be a known parent and G the unknown suffix. Start every trial with previous word zero and current word x. One period is two reversible steps, F then G. Write the period boundaries as x(t) and the intervening words as b(t), with b(0) = 0. All sums below are bitwise XOR.

    b(t+1) = b(t) + F(x(t))
    x(t+1) = x(t) + G(b(t+1))

Two constant G rules output all zeros and all ones respectively. Both return the initial x for every even period count, independent of F. Thus **no parent** permits complete endpoint identification of all 256 suffixes at the depth-four horizon. Both constants are outside the hidden teacher distribution. The ambiguity extends to the nonconstant teachers.

### Exact criterion with intermediate observations

With noiseless observations of every x(t), compute b(t+1) by induction and read the image G(b(t+1)) from consecutive observations. Each visited three-cell neighborhood forces one truth-table entry. If the union of visited neighborhoods has size k, there are exactly 2^(8−k) compatible rules among all 256. Necessity follows by reading those k entries. Sufficiency follows by induction because changing an unvisited entry cannot change the next observation or generate a new trajectory. This argument works for any ring size with the same local operator. It requires a known parent and known initial history.

Each period is a permutation of pairs of words. For each start either all entries have been exposed or returning to the initial pair proves that the set of visited neighborhoods will never grow. This gives a terminating test with at most 65,536 periods per start on the eight-cell ring. Independently, one can saturate the set of reachable pairs by adding images until there is no change.

### Population counts

Consider all 208 possible study roots and 215 distinct eligible teachers following each, the population before drawing 96 streams. An observable class here always includes the known parent in its key. A singleton among all tested suffixes means only one of the 256 possible IDs produces the given observations.

| Noiseless observations, every start | Singleton teachers / 44,720 | Distinct classes restricted to teachers |
|---|---:|---:|
| Period 4 alone | 41,312 | 42,759 |
| Periods 1 and 2 | 42,463 | 43,457 |
| Periods 1 through 4 | 43,381 | 43,897 |
| Entire trajectory | 43,523 | 43,957 |

Thus 1,197 teachers have a competitor in the full grammar even with an arbitrarily long trajectory. Eight pairs in this population first expose all entries at period 18. At the other extreme, 29,885 are identifiable from period 1. Under uniform sampling within the indicated population and a known true parent, the class count divided by 44,720 bounds expected exact recovery under any tie breaking using these observations alone. Each class can contribute at most one correct prediction in expectation across its members. Independent, identically distributed corruption conditional on the same map cannot improve that bound. These counts do **not** bound our deadline effect. A unique empirical optimum can be the wrong teacher, and an incorrect fitted parent changes the search model.

### A single intervention

If history can be initialized, choose x(0) = 0 and b(0) = F(0) XOR 23. The intermediate configuration becomes 23, containing every three-bit neighborhood. One noiseless observation of x(1) then identifies G. This intervention changes the task. It is a proposed calibration control for the next study, not available to the current optimizer.

### Reproduction

Run from the repository root with an existing tmp directory.

```sh
python3 -B -m ring.theory.suffix tmp/suffix.json
python3 -B -m ring.theory.paths tmp/paths.json
python3 -B -m ring.theory.reach tmp/paths.json
cmp tmp/suffix.json ring/evidence/suffix.json
cmp tmp/paths.json ring/evidence/paths.json
```

The first command uses an unpruned C oracle and groups exact endpoint bytes. The second computes exposure masks for all rule pairs with an independent C++ simulator and checks all completions of unvisited entries. The third performs a separate breadth-first saturation using Python and rotation representatives, checks every eventual mask and the completion-time distributions and tests the intervention.
