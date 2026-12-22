# One spare works through six. Two are enough at seven.

22 December 2026 UTC · Computer-assisted theorem · [Instance and paths](README.md)

## What is exact

Print distinct four-letter words with positive weights. A press prints a single letter or a dictionary entry. Entries can be any substring of length two, three or four of a word in the job. Print each word independently at minimum cost. Start with k different whole words and choose any dictionary of size k whose weighted cost is no larger. Let r count the old entries absent from the destination. In a move at most one stamp leaves and at most one enters. Every stamp present can be used immediately. Each intermediate bill must stay at or below the starting bill. Return the extra slots at the end.

The lower bound would also survive permission to carry unrelated stamps. Delete those stamps throughout the path. Costs stay the same, sizes can only decrease, and adjacent boxes still differ by at most one addition and one deletion. The only cheaper endpoint in the seven-word start example needs all seven places.

The worst-case number of extra slots over updates changing **at most r** entries is zero for r up to one, one for r from two through six, and two for r equal to seven. The seven-change example requires two even if the updater can choose **any** strictly cheaper destination and use any detours. We prove sufficiency first.

## From printed words to charges

Ignore the common whole words. They remain available and print for one press. Fix an optimal destination printing of every other word. A used piece saves its length minus one per occurrence. Missing pieces can always be spelled out in letters.

Let b[j] be the incoming stamp j's weighted savings on words outside the start. For outgoing word i of weight w[i], let d[i] be its increase in cost at the destination, at least w[i]. Put B = sum b and D = sum d. We have B >= D. In a partial update let R be the set of outgoing words already removed and S the set of arriving stamps already present.

On a removed word i, pay d[i] plus the savings of its missing destination pieces. There are at most two pieces of length at least two. Give the row two endpoints, each charging another d[i] when its column is missing.

* With two different stamps, both are pairs and each saves exactly d[i] = w[i]. Use them as endpoints.
* With just one distinct stamp put both endpoints there. Its total saving is at most 2w[i], even if used twice. With none, put both endpoints anywhere on one column.

Thus each row is an unordered edge e[i] on r columns, with loops allowed. A pair of distinct columns can occur at most twice. Only the concatenations in the two possible orders can be old words. The true loss above the starting bill is at most

    L(R,S) = sum over i in R of d[i] * (1 + number of endpoints of e[i] outside S)
             - sum over j in S of b[j].

This also explains why groupings of columns and rows are legitimate. The bound can forget word identities and it allows every nonnegative assignment of the weights with B >= D. That enlarges the set of cases to be proved safe.

## The finite proof for an infinite set of weights

Add one incoming stamp. At every subsequent swap add one more and remove one old word. Delete the final unwanted word. The initial add is safe, and as soon as all incoming stamps are present L <= D - B <= 0. For r = 0 or 1 use no spare. For r = 2 this already proves sufficiency. For r = 3 through 6, the only tests occur at t = 1 through r - 2, with t rows removed and t + 1 columns present. A schedule is one such state per layer with both sets nested. It extends to legal moves by starting with either arrival in the first state, then finishing in either order of the two remaining old words.

For each graph, [the certificate](layer.jsonl.xz) gives a small collection of states and lists of positive integer multipliers. Call a state bad when L > 0. For each list, multiply the corresponding losses by the given integers and add. Write u[i] for the combined coefficient of d[i] and v[j] for the combined coverage of b[j], which enters with a minus sign. The checker requires

    max u <= min v.

Then the sum is at most (max u)D - (min v)B <= 0. At least one member of the list is safe. Equality is enough. This is a statement about all allowed real weights, with no rounding or sampling.

The [checker](upper.py) builds all nested paths in the supplied states. Assume every such path fails. If all but one member of a multiplier list are already bad, mark the remaining member safe. If an entire list is bad, the branch is impossible. Select a path with no known failure and branch on which undecided state is its first bad one, in a fixed order. A fully safe path is a contradiction too. If every path already has a failure and no contradiction was found, reject the file. All cases close. It suffices to cover just these paths because any one successful path gives an actual installation.

For example, the first three-column record has three loops at column 0. One schedule removes row 0 with columns 0 and 2 present. The other removes row 1 with columns 0 and 1 present. Adding their losses gives d[0] + d[1] - 2b[0] - b[1] - b[2] <= 0. Both cannot fail. The larger records use the same arithmetic.

| r | Graph classes | Labeled edge multisets | Schedules used | Integer inequalities |
|---:|---:|---:|---:|---:|
| 3 | 13 | 53 | 27 | 13 |
| 4 | 48 | 655 | 166 | 205 |
| 5 | 173 | 10,428 | 1,068 | 2,186 |
| 6 | 665 | 203,770 | 8,602 | 20,482 |

The checker expands all column permutations, sorts away row names, rejects overlaps between classes, and checks coverage independently. For each edge type it counts ways of distributing r copies over the types so far, allowing zero through two copies of a nonloop and zero through r of a loop. All representatives are legal and the union attains the required count. The older [hand proof through four](../bridge/STAGING.md) and two real-arithmetic solver runs offer separate checks. Neither solver is trusted by the integer checker.

## Why two always suffice at seven

Set aside the row of largest d and the column of smallest b. The six remaining columns have at least 6B/7 credit and the six remaining rows at most 6D/7 cost. Install the set-aside column first and keep that old row to the very end. In the smaller graph replace a missing endpoint on an edge by a second copy of its other endpoint. If both disappeared use any loop. This can only increase the missing charges because the set-aside column is already present. No distinct pair gains a copy.

The six-row certificate now applies. Its one spare plus the already installed column require two extra slots. The ignored credit of that column can only help. Finally drop the last old row. The same argument gives an upper bound r - 5 for r >= 6 by setting aside r - 6 columns and rows. We do not assert that this bound stays sharp.

## Why one can be necessary at two

Take ABCD and ABCE of weight seven, FGHI and FGHJ of weight five. Start with the two heavier whole words. Their joint bill with the other words is 54. With one replacement the best possible price is 55. A stamp serving the light words can save at most 20 against 21 lost, and a stamp on the heavy words has even less to save. The two prefixes ABC and FGH together cost 48. One spare allows their installation.

## Why two can be necessary at seven, by hand

Use the [23 words](README.md) and start at 2,082. For brevity A means the stamp AA, B means BB and likewise for C and D. An edge AB denotes a whole word AABB or BBAA. There are **four protected words**, two AB and two AC, each of weight 97. The three other old edges AD, BC and BD weigh 78, 72 and 108.

Replace each stamp confined to one word by that whole word. Drop duplicates. This never raises the cost or increases the size. Across one move at most one entry disappears and at most one appears after this projection. It therefore suffices to rule out cheap projected paths. The only remaining stamps besides whole words are A, B, C and D.

Write S for the shared stamps present, X for the old words missing, and q for the number of extra slots allowed. A slot used for any outside whole word saves at most 144 presses. There are at most |X| + q - |S| such slots. The four shared stamps save 48, 48, 48 and 71 respectively on the outside words before purchasing outside whole words. An old word of weight w missing its stamp costs w times (3 minus the number of its ends in S) extra presses.

Consequently every bill is at least 2,082 + H - 144q, where

    H = sum over S of the fees (96, 96, 96, 73)
        + sum over X of [w * (3 - ends present) - 144].

Here is the whole calculation. In column P keep the four protected stamps, and include every negative term from AD, BC and BD. In column F drop exactly one protected stamp, taking its least possible term. In column M drop any set of protected stamps by adding all their negative terms to P. Ignoring capacity in these minima only helps the updater.

| S | P | F | M |
|---|---:|---:|---:|
| empty | 0 | 147 | 0 |
| A | 96 | 146 | 96 |
| B | 96 | 146 | 96 |
| C | 96 | 146 | 96 |
| D | 73 | 220 | 73 |
| AB | 192 | 145 | 98 |
| AC | 192 | 145 | 98 |
| AD | 103 | 153 | 103 |
| BC | 120 | 170 | 120 |
| BD | 133 | 183 | 133 |
| CD | 169 | 219 | 169 |
| ABC | 216 | 169 | 28 |
| ABD | 163 | 116 | 69 |
| ACD | 199 | 152 | 105 |
| BCD | 157 | 207 | 157 |
| ABCD | 187 | 140 | -1 |

A cheaper finished dictionary needs M < 0 with q reset to zero. Only ABCD qualifies, and attaining -1 requires all seven old words gone and three outside purchases worth 144 each. These can only be abcd, efgh and ijkl. Shortening even one of those private stamps costs at least one more press per copy. This also establishes uniqueness before projection.

Now suppose H <= 144 throughout. Consider the first disappearance of a protected word. Elementwise projection loses at most one entry in a step, so exactly one protected word is missing just afterwards. This is why the column F applies even though M can be smaller. By F the shared set immediately afterwards must be **ABD or ABCD**. Before the move every set of at least three shared stamps already has P > 144. So ABCD is impossible. To reach ABD the preceding set must be AD or BD, since AB also costs too much.

In ABD the best value 116 requires both AD and BD whole words missing. Keeping either increases it by at least 36. Both therefore had to be absent before the move, since the lost word was protected. In AD omitting BD costs another 72 above 103. In BD omitting AD costs another 12 above 133. The smaller total is **145**. This contradicts the assumed ceiling.

Every successful path therefore reaches at least 2,082 + 145 - 144q for q = 0 or 1. The starting bill itself bounds the peak at q = 2. The [three paths](cert.json) attain all three bounds. This argument handles arbitrary detours. The separate [full boundary check](check.py) skips projection entirely.

## What if a write and a deletion must be separate?

For every integer q >= 0, the best peak with q spare slots and atomic swaps equals the best peak with q + 1 spare slots and **only** individual insertions and deletions. Replace each swap by insertion first and deletion second. The extra intermediate dictionary contains its predecessor, so its bill cannot rise. Conversely, erase each state of size k + q + 1 from a path using separate operations. These states are isolated peaks of size strictly above both endpoints, and the dictionaries on either side differ by at most one exchange. Drop repetitions. All remaining bills already occurred in the path.

Thus the worst-case extra space at two through six replacements becomes two, and at seven it becomes three. For a single change one extra slot can be necessary if a deletion must come first in a full box. Two equally frequent words ABCD and EFGH in a one-entry box give such a tie. No space is needed to do nothing. This conversion assumes insertions immediately become usable and only the bill and capacity matter.
