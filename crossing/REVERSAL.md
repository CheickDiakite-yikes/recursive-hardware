# Why the printer must turn back

Computer-assisted result for an exact finite instance · 21 December 2026 UTC. We chose the example while exploring costs. The claim is about optimal decisions within this model. Both solvers and the exposition came from the same project. Independent review is open.

## Rules

There are sixteen square words. Join one of AB, CD, EF, GH to one of IJ, KL, MN, OP. Add eight unrelated words, each with four fresh letters. The box holds sixteen distinct stamps, any consecutive substrings of length at least two. Every letter remains available separately. A word can be printed in any exact partition into letters and resident stamps. Minimize the sum over copies, without overlap between prints or reuse across word boundaries. All 120 useful stamps are initially legal choices.

The private box holds all sixteen square words. A batch of type A needs seven copies of each square and three of each extra. Type B needs six and five. These counts make 136 cards either way. Start with the private box. There is an initial run of A, frozen at that box. A run of B follows. Its length is 16 with probability 1 − p and 88 with probability p. Either way it is followed by exactly 24 A batches. From the first B onward we may wait or replace one stamp before printing each batch. A replacement costs one press. The last batch has to use the private box. The controller sees the current type before acting. At the seventeenth observation after B begins it learns which future it has. It knows the rules and p. The relevant state of the past is a forecast. The number of original entries absent from a box is its distance.

## Claim

With 363/601 < p < 38/55, **every optimal plan puts back an original on batch 16 and makes the current batch costlier to print.** It does so while still seeing exactly the same work, immediately before the length is revealed. The endpoints are excluded. Between 29/53 and 363/601, every optimal plan ends that batch with four originals out. Just above 363/601 the number jumps to thirteen. The cost itself is continuous.

| Open interval for p | Missing at 15 and 16 | Printing alone at 15 and 16 | Total short | Total long |
|---|---|---|---:|---:|
| 29/53 to 363/601 | 3 to 4 | 262 to 259 | 9,169 | 26,470 |
| 363/601 to 37/61 | 14 to 13 | 247 to 250 | 9,532 | 26,232 |
| 37/61 to 38/55 | 15 to 14 | 241 to 247 | 9,569 | 26,208 |

The totals include trades, the B run and the final 24 A batches. The initial A work adds the same constant to all plans. At 37/61 both adjacent rows win and both require a return. At 363/601 the first two rows tie. At 38/55 a plan holding steady at distance fifteen ties the third. Randomizing between optimal plans cannot avoid their common requirement. On the two sides of the first tie the trade-off is 363 additional presses if short against 238 saved if long. Their expected difference is 363 − 601p.

In one winning route at 60.5%, batch 14 leaves two originals inside. The printer waits one batch, then trades a spare for EFOP. At 65%, one winning route takes CDOP out for OP on batch 15 and puts CDOP back on batch 16. The exact identity of the returning stamp need not be unique.

## Why the finite computation suffices

**1. Remove private fragments without blocking a path.** Every proper stamp other than the eight row and column pairs occurs in only one word. Map it to that word's full stamp. Discard duplicates. The selected set now has at most sixteen items, and every previously printable word costs at most as much. Carry a full box containing this mapped set. On a wait, keep it unchanged. After a swap, at most one newly required item can be absent. If it is absent, there is room to evict a nonrequired item. This online construction does not need to know which branch will occur. It never increases the number of moves. Initial and final private boxes are respected.

For a statement about **every** optimum we need strictness. At the first insertion of a private fragment, if its whole word is absent after the swap, insert that word instead. It saves at least one press on that word and harms no other printing. If its whole word is already present, the fragment adds nothing. Replace it by a missing whole word, which exists because there are 24. Restoring the stamp just dropped is a legal wait. Continue with the containment construction. All words have positive weight. On any branch of positive probability this strictly improves the plan. Thus every optimum in the open interval uses only the 32 remaining stamps.

For the additional constrained comparison below, the rule prohibits any decline in the distance during the first sixteen batches. The containment argument need not preserve that constraint. A separate gap argument below establishes the constrained prices for all forecasts.

**2. Account for symmetry.** There are C(32,16) = 601,080,390 reduced boxes. Eight indistinguishable-in-cost spares can be represented by their count. A 24-bit mask holds the sixteen whole square words and eight labels. The number of spare stamps is sixteen minus the number of set bits. This gives 15,704,906 masks. Permuting rows, columns and interchanging the two sides preserves the two prices, the private start, distances and trades. The resulting graph has 21,149 classes. A quotient move can be lifted from any representative by the same relabeling that maps its source to that representative. This also works separately on the two branches sharing a prefix. Trading within a class is dominated by waiting.

**3. Price the common past only once.** Write f(X) and g(X) for the costs of printing B and A respectively with box X. The cost of each unowned square word is four minus the number of its row and column labels in the box. An owned whole word costs one. Let w(X,Y) be zero for a wait, one for a swap and infinity otherwise. Starting from zero at the private box and infinity elsewhere, iterate

    F[t+1,Y] = f(Y) + min_X ( F[t,X] + w(X,Y) )

sixteen times. For the backward values start at the required final box. Iterate

    V[t+1,X] = min_Y ( w(X,Y) + price(Y) + V[t,Y] )

24 times with price g then 72 with price f. For each box X at the fork, both possible futures pay F[16,X]. The two totals add V[24,X] and V[96,X] respectively. This separation is exact because all observations before branching are common. For each X, any unnecessarily expensive prefix can be replaced without altering either future. Once the new type is known each branch may take its cheapest continuation.

**4. Check all ties.** Discard a pair of totals only if a different pair weakly improves both and strictly improves one. This is safe at every 0 < p < 1. Twenty pairs remain. Evaluate (1 − p) short + p long at every intersection and between consecutive intersections with rational arithmetic. Nine pairs win on open intervals. For each surviving pair collect **all** possible batch 16 boxes and **all** tight predecessor edges, where the first recurrence holds with equality. This last step guards against drawing a universal conclusion from one path. Every such edge for the three rows has the signature in the table. The order of optimal distances is 0, 1, 2, 3, 4, 13, 14, 15, 16. See the complete [pairs, signatures and witnesses](all_paths.json). Only one witness is needed to show attainability, while the predecessor tests check necessity.

**5. Try a different decomposition.** [The second solver](independent.cpp) sorts row patterns, permutes only columns and keeps transposes distinct. Its 41,630 classes of full boxes share 40,591 classes of fifteen-stamp subsets. Dropping then adding one stamp gives the cheapest neighboring value via such a subset. Waiting is always separately available. Any two lifts sharing a subset class can be aligned on that subset. It tries all cuts of each literal word. Its twenty pairs, every tied distance and every last-step signature match [the first solver](routes.cpp). [The Python checker](frontier.py) reprices literal witnesses independently, verifies one trade per step and exact final restoration, and checks smaller grids against a calculation with grid symmetries disabled. Both programs still use the same private-fragment proof and spare symmetry. The computations are reproducible checks, not a formally verified proof.

## How much is the turn worth?

In the reduced library we reran the optimization forbidding a decrease in distance throughout the first sixteen batches. At p = 121/200 the best unconstrained plan costs 19,635.5. The best constrained one costs 19,636.105. The difference is 0.605 expected presses. This is the price of the constraint, not the cost of the last trade in isolation. The result is small even though the best actions differ sharply.

At p = 367/601, the gap is exactly four presses in the reduced library.

**Do private fragments create a cheaper way around the constraint?** At the first such insertion in the common B prefix, the strict upgrade argument saves at least five presses, the minimum weight of any B word. Every later printing and trade can be covered at no additional cost. The upgraded plan may violate the distance constraint, but it is feasible for the unrestricted problem. Therefore any original plan using such a fragment in the prefix costs at least five more than the unrestricted optimum. If the first fragment comes after the prefix, upgrading leaves the constraint intact. The difference between the two lower envelopes is linear between consecutive breakpoints of their union. At all those breakpoints plus the endpoints, the only nonzero differences are 94/61 at 37/61 and four at both 367/601 and 34/55. The maximum penalty is therefore exactly four, attained throughout [367/601, 34/55]. This is less than five. All constrained prices on the slider are consequently exact even when all 120 stamps are legal. Randomization cannot beat the best deterministic constrained plan.

**Sensitivity.** At p = 367/601 the same four-press gap protects the result against a small change of price. There are at most 112 trades on any branch after the warm-up. Perturbing the fee by h changes the difference between any two fixed plans by at most 112 |h|. For |h| < 1/28 the unrestricted winner at the original fee still beats every plan without a decline in distance, even if a third plan overtakes it. Some return is therefore necessary under that fee perturbation. This argument guarantees neither the exact batch of return nor the same threshold after the change.

## Is the terminal rule doing all the work?

The two [terminal controls](terminal.json) use a [documented variant](terminal.py) of the first solver and literal witness checks. They were run after seeing the answer. First let the printer finish in any box but keep the 24 A batches. All twenty pairs and the last-step signatures agree exactly. Then remove those batches too. Now just two choices win on open intervals. Up to 19/403 the best rule stays at distance zero through batch 16. Above it the rule reaches sixteen. At that tie neither of the two rules returns an original at the last step. There is no interval of compulsory late return. In this instance the prospect of serving the earlier work again suffices, even with no terminal obligation. The second solver has not been adapted to these controls.

## What the guest knew

The Mac enumerated the routes. The [guest program](fork.c) takes a history of indicators, counts long orders for the observed warm-up length and scores all twenty choices with add-one smoothing. Only a single read after the first sixteen B batches exposes the continuation. The guest writes a new mapping to a slot for each trade and runs all jobs. For each of six constructed histories we restored the same saved processor twice. Through the branch point every recorded event and every retired custom operation, including timing, agreed within each pair. In the near-boundary examples 602 and 604 long orders out of 998 give estimates of 603/1000 and 605/1000. The prefix includes 28 A batches. These are demonstrations, separate from the study of sixteen training observations and from the 32-stream timing study. [Guest traces](forks.zip) · [Decoded records](forks.json).

## Review questions

Are there less contrived instances where the loss is large relative to the workload? Does the effect survive learned duration distributions beyond two lengths? What is the shortest returning workload that makes a retreat necessary? These are open here. Finite-horizon piecewise linearity and nonmonotone reconfiguration are established ideas. The proposed contribution is the forced, immediately costly return under a specified observation rule and a fully enumerable unrestricted stamp set. See the [prior-art record](../research/prior_art.md).
