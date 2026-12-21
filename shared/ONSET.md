# When does sharing help at all?

Derived 21 December 2026 UTC after the 14 selector controls, before random scaling trials. This is a prediction for syntactic instruction windows and a fixed charge per definition. Letters at successive positions may coincide. This distribution is deliberately simple. Real instruction streams need not follow it.

## A deterministic law for all budgets

Take n distinct length-three words with unit weights. A private definition of one word saves two. A pair type covers one coupon on each of the distinct words containing it. Its support is the set of those words. Compare the best k types with the best k private triples. For 0 <= k <= n the latter earns 2k.

**Claim 1.** Strict gain occurs at *every* k from 1 to n-2 if any pair has support at least three, and at none otherwise. At k=n-1 and k=n the private solution is always optimal.

A pair covering at most two currently uncovered words can be exchanged for one of their exact triples at no loss. Drop it for free when none remain. This never introduces another pair. For a pair of degree d >= 3 take it with k-1 triples outside its support first. The saving above 2k is min(d-2,n-k-1). For any dictionary of k definitions containing t pairs, at most k-t words receive second coupons, giving total at most n+k-t. This proves the last two endpoints.

**Claim 2.** If every pair has degree at most three and the X degree-three supports are mutually disjoint, then simultaneously for all k

    OPT(k) = 2k + min(k, X, floor((n-k)/2)).

Eliminate the small pairs. Each remaining pair gains at most one over the private rate. For t such pairs the previous upper bound also gives surplus at most n-k-t. To attain the result buy t equal to the minimum in the formula. There are at least k-t untouched words for full triples. The optimal number of reusable types can fall when the budget increases.

**Weighted algorithm.** Let each word have positive weight. If a pair's incident weights in increasing order obey a_i >= sum_{j<i} a_j for every i, delete the type. In any plan remove it, inspect the first coupons that actually disappear, and buy the heaviest such full word. Neither coupon of this word was earned by another selected definition. Twice its weight covers all loss. If nothing disappears, simply discard the type. This condition is exact for the local comparison on every possible subset of lost coupons. It need not be necessary for global elimination. In particular at most floor(2n/3) pair types can survive since every retained type touches at least three words. For each subset of surviving pairs fill remaining slots by the largest residual full-word gains, w when the first coupon is covered and 2w otherwise. This is an exact algorithm for triples with a unit definition price. It need not preserve which optimum is selected on ties.

## A sparse random law

Sample n distinct ordered words uniformly without replacement from the q^3 words. When n / q^(4/3) tends to c > 0, the entire optimal surplus curve has the law in Claim 2 with X asymptotically Poisson of mean 4c^3/3. In particular the probability that sharing helps tends to

    1 - exp(-4c^3/3).

The two adjacent pairs in one word share a letter. Treating all 2n windows as independent balls would not prove this.

Proof draft. First take independent rows. For each unordered triple of rows and each of eight choices of left or right occurrence, indicate that the three chosen ordered pairs coincide. Let X count the indicators. Each has probability q^(-4) and lambda = 8 binom(n,3)/q^4 is their total mean. Indicators are independent outside the neighborhood of events sharing rows. Let b1 be the sum over ordered neighbors including self of products of probabilities. Let b2 sum joint probabilities over ordered distinct neighbors. We have

    b1 <= 8 C(n,3) 24 C(n-1,2) q^(-8)
    b2 <= 8 C(n,3) [24 C(n-3,2) q^(-8) + 24(n-3) q^(-6) + 7 q^(-5)].

For one common row, condition on it. Both events cost q^(-4) independently. With two common rows, after the first event at least the fresh row must match. With the same three rows a different orientation exposes at least one fresh independent letter that must agree with the corresponding letter of another row. Both bounds vanish in the stated regime.

For completeness put H(z)=E[z^X] for 0 <= z <= 1. In each derivative term E[I_i z^(X-1)] replace the exponent on I_i=1 by the sum over non-neighbors. Total error is at most b2 by the union bound. Independence factors the resulting term. Restoring all indicators in its exponent costs at most b1 in total. Hence |H'(z)-lambda H(z)| <= b1+b2. Integrate from z to 1 to bound the difference from exp(lambda(z-1)) by (b1+b2)(1-exp(-lambda(1-z)))/lambda. Bounded means imply tightness, and the limiting generating function determines every subsequential law. On the nonnegative integers convergence here also gives total variation convergence by truncation.

With probability at least 1-b2/2 no two occurring distinct events share a row. This excludes degree four, double-counting the same type via both positions in one contributing row and any overlap of degree-three supports. The count then has exactly the meaning in Claim 2. Repeated rows have probability at most C(n,2)/q^3, also vanishing. Conditioning on no repeats gives the target distribution and changes event probabilities by at most this last bound. Thus the joint curve, even with growing dimension n+1, differs in total variation from the deterministic formula applied to a single Poisson variable by o(1). The zero-event formula needs no disjointness. Monotonicity under adding distinct rows gives probability tending to zero below the scale and one above it.

## Falsification plan

Freeze the seed and design in onset.json. First size a short pilot outside the study. For q=2 enumerate every subset and every budget against an independent dictionary solver. For q=3 enumerate through four words. Include all repeated-letter possibilities. Test weighted elimination against unrestricted exact search. Record cases violating the disjointness conditions and a concrete failure of extrapolation. Then run the entire scaling grid with no replacement, a fixed sample per cell, and one process. Include both the literal dependent windows and an independent-pair control with the same alphabet and two windows per row. Report the unconditional frequency of strict advantage, Poisson predictions, sampling intervals, deviations, degree-four and overlap rates. Check the formula only under its conditions. Do not exclude adverse rows from incidence estimates. This is a mechanism test, not a model of the prevalence of real hardware reuse.
