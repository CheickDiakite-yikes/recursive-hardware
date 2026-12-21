# When a greedy instruction miner is exact

Working theorem, 21 December 2026. This statement concerns a syntactic grammar and a fixed-profile objective. A counterexample takes precedence over this draft.

## Model

Split straight-line integer code at branch entries, barriers, destination changes and words that do not read the previous destination. Each resulting chain has one nonzero destination D and one execution count f throughout. The first word reads an arbitrary set H of at most two nonzero registers. Every later word reads D and at most one additional register (its label), possibly none. x0 is a constant. Ignore register multiplicity and any algebraic cancellations. An interval is legal iff its first word's input set together with all **later** labels contains at most two registers. A contraction replaces two or three adjacent words forming a legal interval with one word reading precisely those external registers and writing D. Each action affects one site. Charge one action even if the new word is later absorbed. All sites, including overlapping and nested choices, are permitted. A plan of at most k actions earns the decrease in dynamically executed words with these counts.

**Claim.** Repeatedly taking the highest immediate saving, breaking equal scores by earliest address, maximizes this total for every k. This is a claim about gain under a rewrite budget. There is no bound here on circuit area, implementation latency or search cost.

## First reduction

The live-in set of a contracted interval is exactly its original first input set union the subsequent labels, regardless of parenthesization. This follows by substituting consecutive register definitions. The first word of a subchain beginning after the head reads D, so folding it as a later operand contributes only its labels. A block's every prefix is legal when the block is legal. A suffix starting after the head need not be legal if the original head did not read D. Never assume that hereditary property at the head.

Final words partition the original chain into legal blocks, including singletons. Any such partition is attainable by growing each block from the left, consuming two more words whenever possible, then one if necessary. A block of length L costs exactly ceil((L-1)/2) actions at minimum, since one contraction removes at most two words. It earns (L-1)f. This gives an independent static interval optimization with a budget dimension. In particular depth k requires inspecting at most 2k+1 original words per interval.

## Exchange argument

For a partition let R be the sum of L-1 over blocks, and T the sum of floor((L-1)/2). They count total possible removals and possible two-word savings inside this partition. We show that taking the first legal triple preserves simultaneous attainability of both maxima.

Let its first position be s. In an arbitrary partition any block starting before s has length at most two by prefix legality. If a pair straddles the boundary immediately before s, the word at s must have no label. Otherwise legality of the triple starting at s requires the next label, if any, to be the same as at s. The straddling pair could then have extended to a triple one position earlier. Move this neutral word from the pair into the following block. The shortened pair becomes a singleton. The following block starts after the head, so prepending a neutral word preserves legality. R stays fixed and T cannot decrease.

Now a block begins at s. If it already includes the triple, keep it. Otherwise allocate the three words to one block, shortening or swallowing the next one or two blocks as needed. A shortened block that begins strictly after the head remains legal. There are no more blocks than before. The new block adds one to T. The only old block that can lose a positive contribution is shortened by at most two, losing at most one. Thus neither R nor T decreases.

Contract the triple. The aligned partition projects to the shorter chain with R reduced by two and T by one. Conversely every partition of this shorter chain lifts by expanding the contracted word with those increments. The live-in identity above gives legality in both directions. Induct. When no triple is legal, all possible blocks are singletons or pairs. Earliest-edge matching on a path gives the maximum number of disjoint pairs by exchanging the first conflicting edge. No contraction can unlock a larger block in that case, by prefix legality. The construction therefore jointly maximizes R and T.

For a single chain the complete greedy gains are T copies of 2f followed by R-2T copies of f. At any budget k, any plan is bounded in units of f by min(2k, k+T, R). Indeed the number of triple actions in each final block cannot exceed floor((L-1)/2). Greedy attains the bound at every prefix. Independent chains have nonincreasing lists of marginal gains. Merging their lists in descending order attains the global optimum. Zero-weight chains can be ignored.

## Scope

The earliest-address tie rule is part of the claim. A multi-site definition, data-dependent execution counts, additional inputs, variable instruction costs, or a physical implementation cap is outside the proof. In particular, an exact score can coexist with a poor implementation. No novelty or peer review claimed. The computational attempt to falsify this argument is separate.
