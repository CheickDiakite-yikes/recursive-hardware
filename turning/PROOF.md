# How many choices have to change together?

Draft mathematical note, 21 December 2026. This is a claim about an exact objective for short strings. No independent proof review. The [predictions](PROTOCOL.md) preceded the finite tests. The occurrence bound, the random graph argument and the corrected spare-word term below are subsequent deductions.

The [follow-up](../crossing/BOUNDARY.md) treats the number of distinct words containing a pair separately from the number of disjoint uses. At length four the distinct-word threshold is two versus three.

## The question

We have distinct words of a common length, each with a positive weight. A word of weight seven can be thought of as seven printed copies. Single letters are always free to keep. We can buy up to k distinct stamps, one slot each. Every consecutive substring of length at least two is available directly, including a whole word. Each copy is printed with as few presses as possible using the purchased stamps and the letters. Words are separate. A letter position belongs to just one press. Score is the number of presses saved relative to single letters, summed with weights.

Let B be **any** best private dictionary, the k heaviest whole words. Take 1 <= k <= number of words. A swap replaces one of B's entries with a different stamp. For a dictionary of size k its distance is the number of members of B it lacks. We seek the *first strict improvement*, not necessarily an optimum. An improvement can always be padded to size k.

## Three letters

**Theorem 1.** If each pair occurs in at most d distinct words and any dictionary beats B, one within d swaps beats B. For every d >= 3 there are instances requiring d swaps. Intersections and weight ties are allowed.

**Proof.** Fix any improving dictionary of size k and a best printing of each word. Every word uses at most one purchased stamp. A whole word kept in both dictionaries prints its own word and can be set aside.

For each new stamp make one group. Assign it the words on which it is used, and charge it the old private stamps on those words. An unused new stamp still has a group. Give every remaining discarded private stamp its own group with no new stamp. Groups concern disjoint words. Their signed changes in score add up to a positive number. Their signed changes in slots sum to zero. A group buys at most one stamp and discards at most d.

A group discarding r >= 1 stamps and buying one frees r-1 slots. Attach exactly that many groups that buy one and discard none. A lone discarded stamp takes one such group. This is always possible since all positive slot changes are +1. Keep zero-change groups separate. We have partitioned the changes into equal-slot exchanges of at most d swaps each. At least one has positive score change. Performing just that exchange from B realizes at least its assigned score, since we can keep every other original printing. Further changes of placement can only help. This proof also works for independent items whose payoff is the maximum of individual offers with a full private offer for each item.

**Tight examples.** Use d slots and d heavy words of weight H = 6d - 9. They share one prefix. Add d - 1 groups of three words each, weight L = 2d - 1, with their own common prefix per group. Use fresh letters so no other pair repeats. A single-word substring can always be replaced by its whole word or discarded if already covered. Such replacements can only move a plan closer to B or leave its distance unchanged.

B saves 2dH. Without the heavy prefix no slot can earn more than 2H. Buying all d prefixes saves dH + 3(d - 1)L = 2dH + 3. Once the heavy prefix is bought, each remaining slot earns at most 3L. Using any remaining slot on a private word instead earns at most max(H,2L), losing at least five of those units. Thus improvement needs all d replacements. At d = 3 the best achievable scores with exactly zero, one, two and three shared prefixes are 54, 51, 52 and 57. All three private stamps must go. With d <= 2 at most two equal-price units are saved per pair across words before weighting, and exchanging each used pair for the heaviest word actually printed with it in the fixed parsing suffices. The assigned word sets are disjoint.

## Four letters

**Theorem 2.** Suppose each pair has at most three disjoint uses in total across the distinct words, counted once per possible disjoint position, ignoring weights. If any improvement exists, there is one within three swaps. If we raise this bound from three to four, examples require replacing *every* private stamp for arbitrarily large k. In the examples each pair occurs at most once per word.

**Why three is safe.** In an improving printing separate all the words that actually use pairs. They use no longer stamps. If p pairs were purchased, let c_i count pair presses in distinct word i. Then 0 <= c_i <= 2 and the sum is at most 3p. The sum of c_i times the weights is at most three times the sum of the p largest weights among these words, padding with zero if needed. Replace the pairs by those whole words and pad with other whole words as needed. This preserves improvement. Each remaining proper stamp is a triple. It reaches at most three words, since it contains a pair, and now each word uses at most one purchased stamp. Apply the grouping argument above. On AAAA the pair AA can be used twice. Counting it once in this step would be unjustified.

**Construction at four.** Start with a connected simple four-regular bipartite graph on N vertices, with 2N edges. For example, with m = N/2 >= 4, connect left i to right i, i+1, i+2, i+3 modulo m. Give every vertex two unique letters. Concatenate the left and right labels on each edge to form one word. The only shared proper stamps are the N vertex pairs. Any middle pair or triple identifies a unique edge. As above, a private proper stamp is dominated by the full word.

Give one edge weight 5 and the rest weight 6. Include N unrelated words of weight 4, each with four fresh letters. Set k = 2N. B contains all edge words. Its score is 36N - 3. Buying the N vertex pairs and the N spare whole words scores 36N - 2.

To see why a smaller change cannot improve, fix a set S of s vertex stamps. Let e count edges with both ends in S. Give each remaining slot a price of 12, the value of a spare whole word. This bounds the extra benefit of removing each full edge after paying for replacements. On an ordinary edge of weight 6 the three best changes for zero, one and two selected ends are 0, 0 and 6. On the one lighter edge they are 0, 2 and 7. Thus for any private completion

    surplus <= 6e - 12s + bonus,     bonus in {0, 2, 1}.

For a nonempty proper S the cut has positive even size 4s - 2e. Hence e <= 2s - 1 and surplus is at most -4. With all vertices selected the extra saving from restoring any edge stamp is at most 6, strictly below 12. Omit even one spare and the one-unit gain is lost. Exactly 2N swaps are required.

The price calculation is attainable here. There are 4s - e touched edges. Removing all their private stamps frees 3s - e slots after charging for S. If this exceeds N, keep full words on the excess singly touched edges. There are 4s - 2e such edges and at least N + s - e >= N - s can remain singly printed this way, so we can always leave the special edge singly printed when it has one selected end. Retaining an ordinary single costs zero relative to its price.

## Does the effect have to be tiny?

**Proposition 3.** There are arbitrarily large four-letter examples of pair support four with an improvement of 1/24 of the private score, yet no improvement within N/4096 swaps. This claim is existential. The small cyclic graphs in the tests need not enjoy that neighborhood size.

Use the same construction with every edge of weight 4 and every spare of weight 3. The private score is 24N. The price per spare is nine. A singly touched edge can gain one, a doubly touched one five. There are 4s - 2e singly touched edges. Subtracting 9s gives the upper bound 3e - 5s, at most s since e <= 2s. At s = N this gives N, attained by all vertices and all spares. The exact surplus at S is

    3e - 5s - max(0, 3s - e - N).

Indeed we prefer a spare to restoring a single by one unit and to restoring a double by five. Every required excess restoration can use a single by the count above. The last term was absent in our initial enumeration. On the eight-vertex graph at s = 7 it changes a predicted +1 to a tie. The simple upper bound suffices for the proof.

We give the existence argument to make the graph assumption checkable. On m = N/2 vertices per side take four independent uniform perfect matchings. For a fixed set of s vertices and t = ceil(5s/3), t internal edges require at least t of at most 4s left slots to land on the selected right vertices. For specified slots, sampling without replacement in each matching gives probability at most (2s/N)^t. A union bound over slots and vertex sets for s <= N/4096 is at most

    (exp(1) N/s)^s * 16^s * (2s/N)^(5s/3)
    <= [139 (s/N)^(2/3)]^s.

The sum tends to zero. Up to sqrt(N) use the geometric ratio 139 N^(-1/3), above that use 139/256. Simplicity has probability bounded away from zero. Given r previous disjoint matchings, the forbidden board has r entries in each row and column. For each fixed j >= 1 there are (rm)^j / j! + O(m^(j-1)) unordered choices of j nonattacking forbidden entries, since any row or column conflict removes a free index. Each occurs with probability 1 / [m(m-1)...(m-j+1)]. The two alternating inclusion-exclusion bounds at fixed orders converge, as the orders then grow, to exp(-r) uniformly in the board. Multiply for r = 1, 2, 3. Thus simple graphs avoiding all dense small sets exist. Connectivity is unnecessary for this proposition. On such graphs 3e - 5s cannot be positive for any set of size up to N/4096. Every improving plan therefore changes more than that many entries.

## What was checked

Run `python3 -B -m turning.distance`. The [checker](distance.py) and [tables](distance.json) preserve the distinction between number of shared stamps and total swaps. For the binary census it computes minimum **swaps** from a fixed best private solution (lexicographic ties), including nonoptimal private completions. For the constructed families the displayed curves condition on the number of **shared stamps** and complete optimally. They cannot be read as minimum swaps without the proofs.

The binary calculation covers all nonempty assignments of absent or weights 1, 2, 3 to the eight three-letter words, at every positive budget. It checks 393,216 cases. The smallest improving distance was one in 139,129 cases, two in 16,819 and three in 265. The other 237,003 had no improvement. Literal cut patterns verify the sharp family at d = 3 through 12 and the graph calculations for N = 8, 10, 12. Integer subset counts continue through N = 18 by twos. The empirical checks use exact private completion after dropping dominated private substrings. A second researcher should review the exchange, the estimate for simple graphs and this reduction before relying on the claims.

The direct dictionary model grants an entire four-letter stamp for one slot. A rule requiring paid intermediate stamps, a cost per site, a restriction to two register inputs or a limit on actual circuit area changes the problem. A large necessary change from this specific starting plan does not imply computational hardness, a gap for every local optimum or an advantage for sequential redesign.

## The least pain on the way to a better box

This section reports a follow-up after inspecting the square. A swap removes one stamp and adds one. Evaluate each resulting dictionary with a fresh shortest printing. A path may backtrack and may use stamps absent from both endpoints. Its cost here is the **largest** press count along the path. This is a condition on intermediate performance, not elapsed time spent searching.

**Corollary 4.** For the square in the paper the smallest possible peak along any one-swap path to improvement is exactly 245 presses. It starts at 223 and ends at 222.

Every path must own exactly four of the eight row or column pairs at some point. If x are rows, at most x(4 - x) <= 4 edges have both ends selected. The bound from Theorem 2 gives surplus at most 6 times 4 minus 12 times 4 plus 2, or -22. It is valid for every other stamp the path might use, since private partial stamps can always be upgraded. Thus at least 245 presses are unavoidable. A [sixteen-step path](boxes.json) attains 245. The lowest possible count conditional on eight of the original stamps having gone is only 244. That weaker bound cannot establish the cost of an entire path.

The [second checker](boxes.py) handles every available substring. It partitions boxes by the subset of repeated stamps, then partitions all private stamps by their sole word. For each word it enumerates every subset of private stamps and computes the shortest printing by prefix distances. The table of partial solutions is indexed by places used and old whole stamps retained. Each entry retains the minimum, the number of ways to achieve that minimum and the total number of choices. Combining independent groups adds press counts and multiplies multiplicities. Equal minima add their multiplicities. Dominated states still contribute their full count. Totals at distance i must agree with C(k,i) C(M-k,i), where M is the number of available stamps. No dominance lemma or graph formula is used here. The 16-stamp case accounts for all 31,044,058,215,401,404,845 possible dictionaries through this calculation. Exactly one beats the original. Each spare uses four fresh symbols. All stamps are direct, useful substrings. Counting alternatives for an alphabet with extraneous stamps would change the count.

**Corollary 5.** Some arbitrarily large four-letter jobs admit a gain of 1/24 of the initial private saving but require a temporary loss growing linearly with the number of slots on *every* one-swap path to *any* improvement. Both bounds hold in the same instance, with just the two weights 4 and 3.

In the existence proof above replace 5/3 by 8/5 and 4096 by 8192. The probability bound is now at most [132 (s/N)^(3/5)]^s because exp(1) times 16 times 2^(8/5) is less than 132. The geometric ratio at the cutoff is below 0.60. Use the same split at sqrt(N). Thus there are simple graphs with e < 8s/5 whenever 1 <= s <= floor(N/8192). At any such s the price bound is strictly below -s/5. A path ending in a strict gain must cross s = floor(N/8192). It must therefore incur more than floor(N/8192)/5 additional presses at some step. This argument uses no ordering assumption. The constant is deliberately conservative. We do not claim that this is the typical cost of searching for instructions.

**Relation to other work.** In the special-edge example the cost relative to the original equals three times the number of crossing edges, up to a correction of zero, one or two, after optimizing the private stamps at fixed S. This resembles the cut barriers in [Montanari and Saberi, PNAS, 2010](https://web.stanford.edu/~montanar/RESEARCH/FILEPAP/pnas_games.pdf) and their [supplement](https://stanford.edu/~saberi/SI.pdf). A dictionary swap may exchange two vertex labels or change a private completion. We use a direct counting argument and exhibit a path, without assuming equivalence to their dynamics. [Kerkkamp and Aardal, Operations Research Letters, 2016](https://doi.org/10.1016/j.orl.2016.03.001) study worst-case coverage ratios for local optima under several simultaneous swaps. Our starting dictionary, allowed strings, replacements and endpoint differ. Neither comparison establishes priority.
