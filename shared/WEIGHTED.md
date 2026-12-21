# A price for the third occurrence

Theory and prospective test, 21 December 2026 UTC. Derived after the unweighted study. The probability of useful sharing and the *size* of its benefit have different maximizers. We specify the domain carefully because a positive advantage of one weighted operation can be economically irrelevant.

## Exact deterministic criterion

Take n distinct words of length three with positive masses. Give a shared pair its set of incident words, counting a repeated pair once. A private triple is specific to one word. The private baseline B(k) is twice the sum of the k largest masses.

**Sharing helps for some budget if and only if some pair's sorted masses fail the weak superincreasing test in [ONSET](ONSET.md).** The elimination argument proves one direction. For the converse let x be the mass at a failure. All incident words of mass at most x then total strictly more than 2x. Buy triples for *all* words heavier than x, including other types. Use the next slot on the pair. Its new mass beats the best remaining private gain 2x. This constructs a witness budget even with ties, arbitrary degrees and intersections.

## A price certificate at each budget

Charge p >= 0 per definition and allow any number. Without shared types the best net score is sum_i (2w_i-p)_+ with u_+=max(u,0). For a chosen pair set P define C(P) as the union of covered words. A covered word earns w_i with a further private option worth (w_i-p)_+. Therefore the net surplus over private equals

    max_P { sum_{i in C(P)} r_i(p) - p |P| }
    r_i(p) = min(w_i, (p-w_i)_+).

The residual is a triangle, highest when the word mass is half the slot price. For budget k let p be twice the k-th largest weight. The private solution attains the priced relaxation after adding kp. The exact hard-budget surplus is bounded above by the sum over pair types h of

    Z_h(p) = (sum_{i in h} r_i(p) - p)_+.

This sum needs no search. It gives a *certificate* if zero, without a claim of exactness at every positive value. Each summand for degree <=2 vanishes. If the higher supports are disjoint the sum is the exact priced surplus.

## Sparse limit with unequal frequencies

Sample ordered words as in ONSET with n / q^(4/3) tending to c>0. Independently assign each word a uniform mass on (0,1). Write lambda=4c^3/3. With probability tending to one all degree-three supports are disjoint and larger ones absent. Their number converges in law to Poisson(lambda). Conditional on those supports, attach three independent uniform marks to each. For any fixed interior fraction alpha of the slots k/n, evaluate p=2(1-alpha).

**Prediction.** On closed subintervals of 0<alpha<1 the unnormalized surplus curves converge in distribution to the sum, over these Poisson many independent triples of marks, of Z_h(2(1-alpha)). The *same* marks govern every budget. The relative gain vanishes at fixed interior fractions as the corpus grows. Strict gain at *some* budget has limiting probability 1-exp(-lambda/2), since the three weights form a strict triangle with probability 1/2. Indeed each specified weight dominates the sum of the other two with probability 1/6.

Proof of the hard-budget step. Let d be the number of disjoint three-word supports. For the empirical threshold p keep the private top k purchases outside positive supports. On positive supports take the priced maximizing pair plus profitable triples. At most 3d old slots are freed and at most 4d slots added. Restore exactly k slots by changing at most 4d untouched private choices nearest the cutoff, skipping the at most 3d touched rows. With k and n-k at least 7d, each change loses at most twice the empirical weight span within 7d ranks on either side of k (truncate at the endpoints). Thus the gap to the upper certificate is at most 8d times that span. The disjoint count is tight. Uniform convergence of the empirical quantiles makes this error uniformly negligible on interior compact intervals. Each Z_h is Lipschitz with constant at most four. Replacing the empirical threshold by 2(1-k/n) gives the same limit. Condition on d, then truncate the tight tail to obtain process convergence under the uniform norm. For any fixed interior fraction, the event of gain also converges. A strictly positive limiting mark persists, and a negative pre-truncation mark stays negative. Equality before truncation has probability zero. A bounded first moment for all degree >=3 incidences follows by bounding their count by three times the number of collision witnesses. For convergence of means one can use the bounded second moment of those witnesses from the neighbor bounds in ONSET, also after conditioning on distinct rows.

## Closed forms

Set a=1-alpha, b=alpha. For a single triple, put D=a-r_i(2a). Below a its density is 2 minus the indicator of D>=b. Any atom at a cannot contribute to strict gain. The event needs the sum of three D's below a. Expand the product of the densities and translate the coordinates with a subtraction. The simplex volume and integrated excess give

    L_j(alpha) = [8 a^j - 12(a-b)_+^j + 6(a-2b)_+^j - (a-3b)_+^j] / j!
    probability of a strict gain -> 1 - exp(-lambda L_3(alpha))
    expected absolute gain -> lambda L_4(alpha).

The predicted probability peaks at alpha=(7+sqrt(12))/37, about 0.2828. The mean peaks earlier, near 0.20. A peak is a statement about this sampling model. It is not a recommended area budget. Validate extrema separately. Finite cells may differ. Ties in integer sampling are admissible for the deterministic claims.

## Test

Freeze weighted.json. Repeat an exact small weighted census including the converse and price upper bound. Include a nonzero certificate gap. Then draw fresh corpora without replacement and independent integer marks, scaled into (0,1]. Use exact portfolio scores with dominance elimination, flag any capacity failure and keep irregular support graphs. Compare observed incidence, mean absolute surplus, relaxation gaps, both limiting curves and the exact any-budget criterion. The grid is for checking magnitudes and calibration. It is not powered to locate a continuous extremum. Avoid treating multiple budgets on one corpus as independent. Archive raw counts, seeds and every trial. One short sizing pilot excluded.
