# When can a lost choice return?

In the third history, the search program had just produced a circuit. We wanted 24 different successors. We could open any 16 to 23 of the circuit's 32 relay points. There were 2,432,990,670 legal settings. Exactly six graphs could come out of them. The next twelve examples could show only four distinct patterns.

The setting is a small machine that lights up points. One step sends a signal down each outgoing link. Two steps with switches in the middle give a new map. We install that map as the next machine's single step. Consider two ways of setting the switches that always make exactly the same map. Can a later redesign make those same settings mean different things again?

## A statement about functions

Write A for a directed adjacency matrix, sources in rows. Use Boolean matrix multiplication. A product entry is true when at least one path joins its endpoints. The relay setting M is a diagonal zero-one matrix. Define

    Q_A(M) = A M A.

This single matrix gives the answer on every starting point and therefore on every set of starting points, by union. Install any choice S, so the new graph is B = A S A. By associativity,

    Q_B(M) = (A S A) M (A S A)
           = (A S) (A M A) (S A)
           = (A S) Q_A(M) (S A).

**Proposition.** For every fixed collection of allowed settings, each class of settings producing equal full graphs at A stays together at B. The number of different full graphs the settings can produce never increases along a single history.

**Proof.** If M and N give the same middle factor, multiplying that factor on the left and right by the same two matrices gives equal results. Apply the argument at every subsequent step. Thus each new partition is a coarsening of the last. Equivalently, the map from old output classes onto new output classes is well defined and surjective. This holds even if the history chooses S adaptively. It compares two possible settings at the same stage of one history. It does not compare branches that chose different updates. The factorization itself uses only associativity. Its use here is to give an irreversible stopping condition for this particular circuit grammar.

**Consequence.** If fewer than 24 full responses remain, no later step of this form can make a 24-way choice available again with the same mask family. Expanding the family, injecting connections, changing the operation or using a different target can change that conclusion. This is a statement about expressible choices. It places no direct limit on speed. A device with only six successors may be useful for service, or for a task requiring six choices.

## What fails

[The enumerator](capacity.py) checks all 530 directed graphs on one through three labeled vertices with loops allowed. There are 33,032 combinations of graph, installed mask and tested mask. No old equality separated. Two stronger claims failed.

* **A new graph can appear.** Use row bitsets A = (0, 3, 6), choosing mask 6. Then B = (0, 3, 7). The graph (0, 0, 7) is reachable from B and absent from the full set for A. It is the number of classes that cannot rise. The output sets need not be nested.
* **Partial observations can split.** Let A = (2, 1), a two-point swap. Install mask 2 to get B = (1, 0). Masks 0 and 1 give the same first row at A and different first rows at B. Equality on a probe set is insufficient.

Both examples embed in 32 vertices. Add isolated vertices and also open vertices 16 through 31 in each mask. The weights are legal. For the partial example observe vertex 0 and eleven isolates. The tests check these embeddings. Neither example is claimed to arise with positive probability under the starting-graph generator.

## Counting without guessing

Relay j adds every edge from a predecessor of j to a successor of j. This is a rectangle in a source by destination table. In the stalled graph only relays 1, 2, 11, 18 and 19 have nonempty rectangles. Two give the same rectangle. Even the other distinct rectangles can overlap enough to hide changes. We obtained the same histogram two ways.

1. Begin with one way to select zero switches and produce the empty graph. For each relay retain the old entries and add a copy with that rectangle included and weight increased by one. Sum the entries of weights 16 to 23.
2. Enumerate the 32 subsets of five live relays. Test each possible path explicitly. For a subset of size k multiply by the sum of binomial coefficients choosing 16 minus k through 23 minus k additional vertices from the remaining 27. Group by the full answer.

The [sorted class sizes](capacity.json) are 29,663,400, 47,029,710, 47,029,710, 67,007,280, 114,036,990 and 2,128,223,580. These counts weight settings equally. The generator selects a weight first, so their fractions are **not** its sampling probabilities.

The [guest counter](DUAL.md) transposes the incidence matrix between relays and endpoint pairs. It counts unions on the short side and caps the count at 24. Equality of the two counts for unrestricted subsets is established Boolean matrix theory. See Bui-Xuan, Telle and Vatshelle, [Definition 2 and the following paragraph](https://www-npa.lip6.fr/~buixuan/files/BTV_boolw.pdf#page=5). Here inactive relays supply padding, which is why the unrestricted count applies when the guest elects to count. At ten live relays the implementation abstains. Treating an abstention as proof that a task is possible would be wrong.

Run `python3 -B -m unittest discover -s tests -p test_rewire.py -v` for the census, boundary cases and faults. The [offline replay](six.html) lets you reproduce the four observable patterns by hand.
