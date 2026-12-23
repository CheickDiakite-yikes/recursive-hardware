# When starting over also fails

[A later proof](CUT_BOUND.md) raises the two finite loss bounds below from 391 to 1,115 presses and from 145 to 900. The original argument and its general family remain here.

We challenged our earlier four-letter examples by filling an empty dictionary, always buying the stamp with the greatest immediate saving. That simple strategy can evade an exchange barrier. Here is a family that forces **every** such greedy run, regardless of ties, to build the very dictionary that is hardest to leave. It gives a tradeoff between the number of entries that can change together and how much extra room is needed during a change.

Use the four-letter rules and notation in [the companion proof](PROOF.md). No computational complexity claim follows. A different offline algorithm can read the construction and write its solution directly.

## Statement

For infinitely many k, there are instances with at most three distinct words per pair and fixed integer weights between 400 and 716 with the following properties.

* All one-at-a-time maximum-marginal additions from empty give the same best private start.
* In one version the only improvement replaces **every slot** and saves one press. Every one-swap path to it incurs a loss linear in k.
* In another version a change can save a fixed fraction of the starting cost, and **any** improvement requires a linear temporary loss on every one-swap path. These two payoff statements have to be distinguished by [Theorem 3](PROOF.md).
* In the second version, suppose each update can insert at most m new entries and the intermediate dictionary may hold k + q entries. The final improved dictionary must fit k. For a path that never costs more than the start, it is necessary that

      1200q ≥ (7/10) max(0, k/9 - m + 1).

The excess capacity here is the total number of additional resident entries of the same kind. We make no restriction on the algorithm's knowledge. If an arbitrarily large offline plan can be installed in one atomic operation, the model permits a direct jump.

## Construction

Use a connected cubic loopless graph on n vertices with k = 9n/2. Parallel edges get distinct markers. Make the two incidence words and one marker square per edge, as in Theorem 4. Add 2n spare words with four fresh letters each, weight 400. Each vertex and marker has its own letter. Only their double letters are shared. Each has support three.

Orient each edge arbitrarily. Number the three incident edges locally at each vertex by distinct numbers 0, 1, 2. On an edge from vertex a to vertex b with marker j, let

    H = 708 + 4 times the local number at a
    M = 428 + 4 times the local number at b
    D = 1600 - H - M - t.

Use weights H, M, D on aajj, bbjj, jjjj respectively. Set t = 1 on just one edge for the complete-replacement version, and on every edge for the proportional version. Otherwise t = 0. In particular 447 ≤ D ≤ 464 and M ≤ 436. Call the sum of all discounts T.

## Why every greedy run takes the bait

As long as only whole words have been bought, a private fragment cannot win against its own still uncovered whole word. If that word is already covered, its marginal is zero. At an original vertex, the gain from the double letter is the sum of the weights of the still uncovered incidences. All three weights are distinct. This sum is strictly below three times the largest remaining weight whenever any remain.

At a marker, while its heavy incidence remains uncovered, even the full marginal H + M + 2D is less than 3H, since 4H + M > 3200. Once the heavy incidence is covered, M + 2D < 3D. If the loop is already covered only the remaining incidence counts. Thus a whole word always wins strictly against every shared stamp. All main words are heavier than the spares. Induction gives the exact start for every tie-break.

## The inequality that pays for every possible detour

Let x and y count the original and marker double letters currently held. Let c count incidences with exactly one end selected. Upgrade private fragments as before. Each slot released is worth at most P = 1200, even when there are too few spares. For an incidence of weight w, releasing that word has credit at most 0, max(0, P - 2w) or P - w according to how many ends are selected. This allows retaining the word instead of releasing it.

Split its full credit into 400 at the vertex and 800 - w at the marker. If just one end is selected, that end's allocation exceeds the actual credit by **at least 28**. For a low incidence the differences are 2w - 800 and w - 400. For a high incidence they are 400 and 800 - w. A selected marker square contributes at most P - D. Each selected original is therefore allocated exactly P and each selected marker at most

    (800 - H) + (800 - M) + P - D = P + t.

Subtract P per selected double letter. The spare-word accounting permits up to q extra slots by adding Pq. Thus the gain over the greedy start satisfies

    G ≤ sum of t on selected markers - 28c + 1200q.

At q = 0 the plan using all double letters and all spares attains T. It costs 5600n - 2T against 5600n - T initially. With all shared stamps, restoring any main word saves at most 716, strictly below a spare's 1200. Replacing a spare by one of its fragments loses at least 400. With no shared stamps the private start is optimal. With any nonempty proper selection c ≥ 1 by connectivity. For T = 1 this forces the unique full replacement. For T = 3n/2 the improvement fraction is exactly 3/11197 of starting **cost**.

## Turning intermediate costs into a space requirement

Take a graph with second largest adjacency eigenvalue at most 71/25. There are infinitely many such cubic graphs by [Marcus, Spielman and Srivastava, Interlacing Families I, Theorem 5.5](https://arxiv.org/abs/1304.4132), since 2√2 < 71/25. Only the upper nonconstant eigenvalue is needed, including for bipartite graphs.

For x ≤ n/2 selected originals, write their indicator as the constant x/n plus a perpendicular vector of squared length x(1 - x/n). The quadratic form of 3I - A, where A is the adjacency matrix, counts crossing graph edges. It is at least (3 - 71/25)x(1 - x/n) ≥ 2x/25. Each such edge forces a crossing incidence for either choice of its marker. Also 2y ≤ 3x + c. Consequently in the proportional version

    G ≤ y - 28c + 1200q ≤ 3x/2 - 55c/2 + 1200q ≤ -7x/10 + 1200q.

With q = 0 any winner must have x > n/2. This applies to the final dictionary even when there is scratch space en route. Immediately before first passing n/2 the path has x ≥ n/2 - m + 1. This proves the stated inequality. For one swap without extra room the temporary loss is at least 7n/20. In the complete-replacement version use the stronger G ≤ 1 - 28c at x = n/2.

## A specific 1,440-slot test

[The full edge list and integer certificate](hardened.json) give a 320-vertex graph. The certificate counts closed walks of length 256 by summing squared columns of A^128. All nonprincipal eigenvalues raised to that even power are nonnegative. The exact integer check

    (trace(A^256) - 3^256) · 25^256 < 71^256

suffices. The graph has **no need** for a numerical eigenvalue tolerance or an assumption that a typical random graph expands. There are 800 shared stamps. The code also checks greedy domination on all seven nonempty local histories of each. These 5,600 comparisons per version are a logical cover of decisions, not independent runs.

At x = 160, c ≥ 12.8 and 3x + 4y - c is even. Thus c ≥ 14. The complete replacement must lose at least **391** presses before saving one. The proportional version must lose at least **145** before any strict improvement. Its optimum saves **480**. These are lower bounds on peak loss. They are not claims that a path attaining those peaks has been found. The abstract alphabet and the symbolic costs distinguish this result from the experimental EPFL tables.
