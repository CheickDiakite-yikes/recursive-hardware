# Why the order of two pieces matters

A word made from two different pairs has room for those pairs in only two orders. Is that detail doing any work in the proof? We can remove spelling from the problem and change just this one bound. The first failure changes with the allowed number of copies.

## The coverage problem

Each item has a nonnegative weight. A selected set covers its items. Count the weight of the union once, however many times an item is covered. Start with r old sets and end with r different new sets, with no sets in common. The new sets together cover at least as much as the old sets. We want the covered weight to stay at least as high as at the start. Use the same moves and the same extra slots as in the [dictionary theorem](PROOF.md).

Assume the old sets are pairwise disjoint and the new sets are pairwise disjoint. They may overlap across the two sides. For old set i let d[i] be the weight it covers outside all new sets. Impose the following bounds on its positive overlaps.

* An old set meets at most two new sets. With two, each overlap weighs at most d[i]. With one, that overlap weighs at most 2d[i].
* No pair of distinct new sets meets more than m of the same old sets. An old set meeting just one new set does not count toward this limit.

We allow unrelated choices during the update. The upper proof never needs them. The examples offer only the two specified sides. This is a restricted family of weighted coverage instances.

## Exact first failures

| Allowed maximum m | One spare always suffices through | First r where two can be necessary |
|---|---:|---:|
| [1](../eighth/README.md) | 7 | 8 |
| 2 | 6 | 7 |
| 3 or 4 | 5 | 6 |
| 5 or more | 4 | 5 |

Two always suffice at each stated first failure. The [follow-up](../eighth/README.md) closes the m = 1 case that was open in the seven-entry paper. Its proof and examples have a separate checker.

**Upper bound.** Set b[j] to the weight new set j covers outside the old sets. Then sum b >= sum d. After removing old sets R and adding new sets S, the loss of covered weight is exactly the private loss on R plus the overlaps of R with missing columns minus the outside gains on S. Charge each of the two overlaps at d[i], a single one at 2d[i] and a missing one by any loop. The [same argument and integer checker](upper.py) apply. The [extended certificate](extra.jsonl.xz) supplies 30 further classes, covering every pattern through four, and through five when m <= 4. The existing six-set proof requires m <= 2. To add one more row and column, use the largest d and smallest b argument in the main proof. It adds one spare and no new distinct pairs.

**Lower bounds.** Construct one private item of weight d for each old set and two more items of that weight each shared with one indicated new set. Each new set also gets its own bonus item of weight b, omitting zeros. The following examples each have just one better finished selection. A pair such as AB specifies the two new sets that receive overlaps.

| r | Rows grouped by pair, with weight per item | Bonus weights in alphabetical order |
|---:|---|---|
| 5 | Five AB at 4 | 0, 0, 7, 7, 7 |
| 6 | Three AB and two AC at 15, one BC at 11 | 7, 7, 7, 22, 22, 22 |
| 7 | Two AB and two AC at 97, AD at 78, BC at 72, BD at 108 | 48, 48, 48, 71, 144, 144, 144 |

At five, any path must first lose two old sets. At most three new ones can be present with one spare. If a of A and B are present, the two lost rows cost 8(3 - a) and the bonuses supply at most 7(3 - a). This is strictly short.

For a finished selection missing x old sets, at most x new ones fit. Thus the gain is at most 7(x - a) - 4x(3 - a). For x = 1, 2, 3, 4 the respective upper bounds after maximizing over a are -5, -8, -5, -2. For x = 5 a gain requires both A and B and all three bonuses. Keeping all the old sets can only tie. This proves uniqueness at five.

At six, watch the first of the five weight-15 sets to leave. Write S for the installed members of A, B and C. Give each vacated slot a credit of 22, and charge 15 per member of S for taking a slot worth 22 and giving only 7. For each lost row of weight d add d(3 - ends present) - 22. Minimize this sum with exactly one weight-15 row gone, allowing the BC row to be kept or dropped. In order empty, A, B, C, AB, AC, BC, ABC the minima are 23, 23, 23, 23, 23, 23, 27, 27. Even the extra credit of 22 from one spare falls short.

At seven the rows and bonuses reproduce exactly the bill differences in the [16-row proof](PROOF.md) when the only available stamps are the seven old and seven new ones. The actual dictionary problem offers 101 additional stamps. The projection and boundary arguments there show why those do not help.

## Check on all three examples

[The independent calculation](coverage.py) builds the weighted items, prices every subset and uses a widest-path search on all legal additions, deletions and swaps. The priority queue always expands a selection with the largest certified lower bound on its path minimum. A better path to it would need to leave the already expanded region at a higher value and would have been processed first. It permits arbitrary detours. Scores below are covered weights, so **higher is better**.

| r | All subsets priced | Start | Target | Best minimum with 0, 1, 2 spares |
|---:|---:|---:|---:|---|
| 5 | 1,024 | 60 | 61 | 52, 59, 60 |
| 6 | 4,096 | 258 | 259 | 235, 257, 258 |
| 7 | 16,384 | 1,938 | 1,939 | 1,793, 1,937, 1,938 |

Run `make seven-coverage` to check the [numbers](coverage.json) and the extended proof. Rebuild the extra 30 cases with `make seven-extra TAG=first` using Z3 4.15.5.

The upper bound uses coverage as a conservative estimate of a chosen printing. General dictionary savings need not be submodular. On ABCD, with BC already purchased, CD alone adds no saving. Once AB is also present, CD saves one more press. Reconfiguration under a value threshold and dictionary selection both have substantial precedents. See [the literature record](../research/prior_art.md). We make no priority or complexity claim.
