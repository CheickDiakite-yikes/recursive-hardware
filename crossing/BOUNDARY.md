# The third word changes the answer

Draft mathematical note · 21 December 2026 UTC · independent review outstanding

Take a stamp that says AA. It can print AAAA in two presses. If the very same stamp also helps with AABB and CCAA, it has four uses in just three different words. This is the wrinkle that matters.

We tried to break the [previous proof](../turning/PROOF.md) by counting words instead of disjoint uses. The proof survives as written. The substitution fails, and gives a sharper question. How many different words must a pair reach before an improvement can require replacing everything?

**Claim.** In the four-letter model, two words per pair guarantee a strict improvement within two swaps whenever an improvement exists. The two is tight. At three words per pair, every original entry may have to change, for arbitrarily many slots. There are also families at that same support with a fixed positive fractional improvement where every path to any improvement incurs a temporary loss growing linearly in the number of slots.

All statements concern the best private start. Words are distinct, weights are positive, letters are always available, and each distinct purchased substring costs one of k slots regardless of length. Assume 1 ≤ k ≤ the number of distinct words. We start with any k heaviest whole words. Each word is printed separately with a shortest sequence of presses, with new boundaries allowed after each trade. An improvement means fewer weighted presses. A swap changes one resident stamp. Support counts different words containing a given two-letter string. It ignores copies and repeated appearances within a word.

## Why two is safe

A pair t can print twice in a single word only if that word is tt. There is just one such distinct word. At support two, each pair therefore has at most three disjoint uses. In an improving printing, let p be the number of purchased pairs. Each word printed with pairs uses no triple or whole word. Its saving in presses per copy is one or two. Summing these unweighted savings gives at most 3p. Thus buying the p heaviest of these words whole instead, or all of them if fewer, covers at least as much weighted saving. Indeed, even allowing up to three units of saving per word, the best use of 3p units assigns them to those heaviest words first. Keep the other printings, then pad with unused whole words if needed. Reparse every padded word with its own stamp and set aside all retained originals before grouping.

Only triples and private words remain. Each triple reaches at most two words since it contains a pair. Group each new stamp with the words printed by it and charge it any discarded starting stamps for those words. Unused new stamps also get groups. Give each uncharged discard a group of its own. The groups have disjoint assigned words. Slot changes are +1, 0 or −1. Pair opposite changes, leave balanced groups alone. Each balanced exchange drops at most two stamps. Their signed savings sum to the strict improvement, so one exchange wins, even before reparsing. Whole words retained from the start can always keep their original printing.

For tightness take ABCD and ABCE seven times each, FGHI and FGHJ five times each. With two slots the minimum press counts at distances zero, one and two are 54, 55 and 48. The two triples ABC and FGH win together.

## Why three can require every stamp

Arrange n different letters in a circle, n ≥ 3. For each letter i and its clockwise neighbor j, use the two words iiii and iijj. Add n spare words, each with four fresh letters. Set k = 2n. Give the circle words weight six except for one neighbor word of weight five. Give the spares weight four. At n = 3 the circle might read

    AAAA  BBBB  CCCC  AABB  BBCC  CCAA

The only shared proper stamps are the n double letters. Each occurs in exactly three words. A stamp confined to one word can be upgraded to that whole word or discarded if redundant. This cannot increase distance from the start.

Select a set S of s double letters. Think of each iiii as a loop with two ends at i, each iijj as an edge with ends i,j. Let e count words with both ends selected. A crossing word has just one end selected. Every vertex has four ends, including the two on its loop. Hence 4s = 2e + c, where c counts crossings.

A spare word saves 12 presses. Price every released slot at 12 even if we run out of spares. An ordinary full circle word would lose 18, 12 or 6 units of saving when removed with zero, one or two selected ends. We can keep it if removal hurts. So the net credit from releasing it is at most 0, 0 or 6. The exceptional word raises those upper bounds by 0, 2 or 1. Charge 12 per selected double letter. The total gain is at most

    6e − 12s + bonus = −3c + bonus.

A nonempty proper subset cuts at least two neighbor edges. It loses at least four presses. The empty subset cannot improve the best private choice. With all double letters, spares save 12 per slot while restoring a circle word saves at most six. The unique winner buys all double letters and all spares. Its one-press gain disappears if any spare is omitted. In particular no closer dictionary, including one with private fragments, can win. The initial cost is 28n − 1, the final cost 28n − 2.

The [exhaustive table](boundary.json) includes dominated fragments. At six slots, the best press counts at distances zero through six are 83, 86, 87, 87, 87, 87 and 82. At twelve slots the calculation covers 43,430,966,148,115 dictionaries by counting groups with the same printing costs. This is a count of possibilities, not a count of physical experiments.

## A proportional prize behind a proportional loss

The circle has only a one-press reward. Here is a different family. The constants are conservative. The proof is existential.

Start with a simple cubic graph on n vertices. Insert a marker in each of its 3n/2 edges. Give every original vertex and marker a fresh letter. For every incident original i and marker j make iijj. Also make jjjj for each marker. This gives 9n/2 main words of weight 80. Set k = 9n/2. Add 2n spare words of weight 61 using four fresh letters per word. The only shared proper stamps are again double letters. Originals touch three incidences each. Markers touch two incidences and a loop. Each has support three.

Let x originals and y markers be selected, s = x + y. Let c count incidence words with just one selected end. A spare pays 183. Releasing an incidence word after zero, one or two of its ends are selected gives a maximum credit of 0, 23 or 103 after allowing the option to keep it. A loop has zero or two selected ends. Since the number of doubly selected words is (3x + 4y − c)/2, total gain G satisfies

    G ≤ 103(3x + 4y − c)/2 + 23c − 183(x + y)
      = −28.5x + 23y − 28.5c
      ≤ 4y − 19c
      ≤ 6x − 17c.

The last two steps use 2y − 3x ≤ c by counting the two incidence ends on each marker. The all-selected plan uses 5n/2 slots for double letters, leaves 2n slots for spares and attains 6n, the largest possible gain by the penultimate bound. This is 1/180 of the initial saving of 1080n presses. The denominator is saving relative to single letters.

Choose the graph so every subset of x original vertices, 1 ≤ x ≤ δn, spans fewer than 6x/5 edges, for δ = 2⁻³⁵. Its edge boundary exceeds 3x/5. Each boundary edge forces at least one crossing incidence regardless of its marker. Thus for 0 ≤ s ≤ δn, c ≥ 3x/5, including x = 0. Consequently G ≤ −7c and s ≤ (5x + c)/2 ≤ 14c/3. At every such s the loss is at least 3s/2. Private fragments cannot help because upgrading them leaves S unchanged. Padding to k with private words also leaves S unchanged. Starting at zero, a single swap changes s by at most one. Every path to any improvement must pass through s = floor(δn), paying that linear penalty. This very small δ says little about practical sizes.

For existence take n/2 vertices per side and three independent uniform perfect matchings. For any fixed x-set to span at least t = ceil(6x/5) edges, at least t of at most 3x left slots must land inside the selected right vertices. For a given selection the probability is at most (2x/n)^t by sampling without replacement in each matching. A union bound over choices and sets gives

    (en/x)^x  8^x  (2x/n)^(6x/5) ≤ [50 (x/n)^(1/5)]^x,

where e is Euler's number. Sum up to sqrt(n) using ratio 50 n^(−1/10), then through δn with ratio 50/128. Both sums vanish in the limit. The chance of simplicity stays positive. With r disjoint matchings already fixed, r = 1 or 2, the forbidden positions for the next permutation form a board with r per row and column. For fixed j the number of unordered nonattacking j-sets is (rn/2)^j/j! + O(n^(j−1)) uniformly, since any collision fixes one index up to a bounded choice. Each set is present with probability 1/[(n/2)(n/2−1)…(n/2−j+1)]. The two inclusion-exclusion bounds at fixed even and odd orders tend to partial sums of exp(−r). Let the orders grow. The probability of simplicity tends to exp(−3), so suitable simple graphs exist.

## How we tried to break it

* [Binary census](attack.cpp) covers every nonempty four-letter binary list with present weights 1 through 3 and at most three disjoint uses per pair. It checks every budget and all tied starts. The global optimum uses enumeration of every relevant proper subset and exact whole-word completion. The local check enumerates all potential improving exchanges up to three. Of 525,726 starts, 252,846 had no improvement, 246,655 needed one swap and 26,225 needed two. None needed three. This checks the earlier disjoint-use statement on a finite domain. It does not prove a two-swap theorem for that domain at arbitrary weights.
* [Word-support checker](boundary.py) calls a separate shortest-printing and exact-count routine for n = 3 through 6 and the two-word witness. For the cubic construction it compares two different parsers and tests each cut inequality on all 1,024 and 32,768 selections over the subdivided K4 and K3,3. Neither finite graph tests the asymptotic existence calculation.
* An independent reviewer should try ties, repeated stamps, private upgrades and paths using temporary fragments. A cut argument by itself is familiar. The scope here is the exact short-word representation, support threshold and quantifier over all paths. [Literature](../research/prior_art.md). No claim of priority or inference about the hardness of arbitrary hardware design.
