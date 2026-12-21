# What changes at the fourth operation?

Local prediction and proof draft, 2026-12-21 UTC, before implementing the tests below. See [protocol](PROTOCOL.md). This is an extremal problem for one specific compiler objective. No inference about the frequency of these inputs in software.

Let F(S) be the maximum weighted number of removed operations with dictionary S. Original instructions remain free. A word is an independent block. Every selection admits a fresh optimal disjoint parse. A greedy round inserts a feasible definition of maximum actual marginal gain. Ties are adversarial for a worst-case bound. Compare with the best dictionary obtained in at most k rounds. We study either hierarchical definitions with two or three children, or a direct vocabulary allowing any substring at cost one. Compare like with like. Count the root and all invented children in the hierarchical model.

## Up to three

At length two distinct pairs have disjoint support and greedy is exact. At most three operations per block give the coverage bound

    G / OPT >= 1 - (1 - 1/k)^k.

Give each length-L word L-1 coupons of its weight. Either pair covers the first, the exact triple covers both. Now the k optimal definitions together cover at least the remaining gap, so the next greedy gain is at least that gap divided by k. Iterate from zero. All useful definitions are available immediately. For k=1 exactness holds.

Tight example for k >= 2. Use k rows, a common middle and k shared columns in words A_i C B_j. Every symbol class has its own alphabet. Each row has column masses w_j = q^j/k for j from 0 to k-1, q = 1-1/k, and 2k private columns sharing residual q^k equally. Each row has total mass one. The k left pairs score k and no singleton scores over one, including triples of mass benefit at most 2/k. In round j a right pair scores k w_j = q^j. Any left pair has the same residual. Uncovered triples score at most 2 w_j. **Previously covered triples can still earn w_0 = 1/k.** This is no more than q^(k-1) since (1+1/(k-1))^(k-1) <= k. Thus all shared columns can be selected, achieving equality. For k >= 3 replace 1/k by 1/k + epsilon throughout the geometric distribution for sufficiently small positive epsilon. Each winning right pair becomes strict by continuity of the other strict inequalities. The infimum over budgets is 1-1/e. The strict integer case in the protocol tests the earlier 3/4 bound at k=3.

## Up to four

For k >= 2 we predict the following bound and a sharp infimum over budgets.

    G / OPT >= (1 - (1 - 2/k)^k)/2 >= (1 - exp(-2))/2.

Write u and v for current and optimal savings on a word before weighting. Write g for the largest feasible marginal. Group identical words. For v <= 2, 2u pays v unless u=0. In that case the word marginals of the short optimal definitions (pairs or triples) cover v. A repeated identical pair earns both occurrences in its single marginal.

For v=3 an exact length-four definition belongs to the optimal dictionary and is specific to this word. Charge it a separate allowance g. If u >= 2, nothing is needed. With u=1, a primitive triple earns at least one additional unit here, so g covers the residual after 2u. With u=0 the direct model can pay three via the exact definition. In the hierarchical model the optimal definition requires at least one short optimal child on this word. Its marginal pays at least one, and the primitive triple earns two so g pays the other two. These are bounds on values, with no requirement to choose the paying moves simultaneously. All marginal contributions on other words are nonnegative. Summing the short optimal definitions' actual marginals and the separate allowances for distinct length-four definitions costs at most k g. Therefore OPT <= 2 F(S) + k g. Iterating proves the inequality. The argument requires equal vocabulary rules, including prerequisites.

### A weighted obstruction

Use p = 3r, r >= 10, k = 2pr. Form all A_a X_i Y_j B_b, with i,j in [0,p), a,b in [0,r). Let h = (j-i) mod p. A whole matching at offset h has weight per word w_h = q^h for h < 2r, q = 1-1/r. Give the r remaining matchings weight q^(2r) each. Each index row and column sums to r. Total mass W = p r^3. All weights can be scaled to positive integers.

Buy the pr left and pr right pairs. They earn 2W. To see optimality, give every word one unit for free. A second unit needs both outer pairs or a triple or a full word. If l,m outer types and t other types were bought, the extra is at most min(l,m) r^2 + r t. A triple touches at most r units of mass and a full word contributes at most two. This proves the upper bound W + k r^2/2 = 2W.

Greedy may buy all p centers X_i Y_j at offset h, for h=0 through 2r-1 in order. Each earns r^2 w_h. One outer pair alone can improve only uncovered words and earns at most r times the remaining row or column mass, at most r^2 q^h. A triple at an untouched center earns at most 2r w_h, at a touched one at most r. A full word earns at most three. These are dominated since r q^(2r-1) > 1 for r >= 10, using (1-1/r)^(2r) >= (3/4)^8. The achieved fraction is (1-q^(2r))/2. Taking r to infinity proves sharpness. For fixed r a sufficiently small decrease in q with each tail weight q^(2r)/(r(1-q)) makes every outer option strictly worse, leaving only equivalent center choices. For all sufficiently large r, q=1-1/r-1/r^3 works by convergence. The same upper certificate uses r/(1-q) per outer. A further sufficiently small rational perturbation within matchings breaks center ties while preserving strict comparisons. The resulting optimum is still bounded below by the all-outer plan.

## How far ahead must a planner look?

Separate uniform family. Use the same words at unit weight with p >= 3, r=p+1, n=pr, N=n^2, k=2n. The optimum 2N buys all outer pairs. An upper bound is N + l m + r t by counting their Cartesian product and giving one unit free. Maximizing over l+m gives a convex envelope with endpoints 2N and N+2nr < 2N. Equality requires all outer pairs.

Greedy first buys the p^2 centers. Each earns r^2 compared with at most pr for an outer, 2r for a triple and three for a full word. Starting here, b more definitions, 0 <= b <= 2n, can improve by **exactly**

    max(b r, floor(b^2/4)).

The same upper bound applies with l+m+t <= b for the new purchases. The endpoints are attainable via disjoint prefix triples or balanced outer pairs. The first horizon at which the complementary outer strategy strictly beats triples is 4r+1. At 4r there is a tie. The benefit of reconsidering placements cannot recover the budget spent on centers.

Even exact planning in fixed batches of b < 4r actions can approach half the optimum. Take p divisible by b. Up to exhaustion of centers, a batch of centers gets b r^2 and any non-center has smaller singleton value. Even with free reparsing, adding a group gains at most its sum of original singleton values, by dropping those occurrences from its new parse. After exhaustion a batch of disjoint triples earns br. Mixing outer pairs cannot tie this for b < 4r. Inductively earlier triples do not help a lone outer pair. A full word adds at most two. Chosen triples in any one center must be disjoint to attain br, hence all have the same orientation there. Enough disjoint triples remain by continuing that orientation. The same holds for a shorter last batch. Final value N+(2pr-p^2)r divided by 2N approaches 1/2. Even optimally planning all remaining slots after the centers approaches only 5/8.

## Checks committed before evaluation

- Enumerate exact short instances at k=1..4 and the strict example. Compare an independent implementation with the coupon model. Include prior covered triples, repeated pairs, intentional wrong moves and equivalent ties.
- Try literal greedy marginals on the weighted four-word construction at r=10, including all primitive triples and a stronger direct comparator. Check exact weighted inequalities at increasing r and a strict perturbation. Test the same bounds on small arbitrary corpora with repeated letters.
- Check the entire uniform residual curve for p=3, r=4. Include b=15,16,17. Test a small adversarial case for the causal role of placement.
- Run the strict k=3 pilot on the simulated guest as specified. Count planner and deployment separately. The numerical constant for length four also appears in recent work on irrevocable pair compression. Compare constructions and algorithms before interpreting novelty.
