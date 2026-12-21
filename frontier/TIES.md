# The sharp price of a tie

Follow-up after observing the six-word example. Assumptions and notation are those of the [first argument](LEMMA.md). Fix any positive per-chain frequencies, any budget, and allow **any** way to break ties among moves of maximum immediate gain.

**Proposition.** The total gain is at least three quarters of optimum for every budget. This constant is attained. Choosing the earliest address improves the guarantee to one. Both statements concern the number of dynamically executed instructions removed in the fixed profile.

## 1. Maximum total removals do not depend on merge order

The labels after the initial word of a chain are either blank (only D is read) or a single other register. A block starting strictly after the head is legal exactly when its nonblank labels agree. Drop blanks. Let P be the longest prefix the head can absorb with at most two inputs. If it does not cover the chain, write the rest beginning at the first forbidden label and count the runs of equal labels in that rest, ignoring blanks. Denote this run count by q, or zero if the rest is empty.

The minimum number of blocks is 1+q. The prefix and then one block per run attain this. Any shorter first block leaves a suffix containing all q runs in order and cannot use fewer blocks. A legal contraction at the head preserves the same maximal prefix boundary in original coordinates. Elsewhere it replaces a pure run fragment by its single label, or an all-blank interval by a blank. It cannot erase a color transition. If it covers the first forbidden label it may also consume adjoining blanks or copies of that label, but never a different nonblank label. Thus 1+q is invariant. A terminal chain consists of exactly that many blocks. Otherwise a legal pair would remain by prefix legality. Every complete contraction sequence therefore removes exactly R words.

## 2. A triple can consume at most two units of remaining triple capacity

T is the largest sum of floor((L-1)/2) over legal partitions. Choose a maximizing partition and any legal triple. If contained within one block, contracting the triple loses exactly one from that partition's sum. Otherwise the triple intersects two or three blocks. Cut the triple out and make it its own block. The left and right remainders, if present, are still legal. The left is a prefix. The right is a suffix of a block beginning strictly after the head. At most two words are removed from either end block, decreasing each contribution by at most one, counting a disappeared block as contributing zero. A swallowed middle block is a singleton and contributes zero. After contraction the new triple is one word. Thus the maximum T of the residual instance is at least the old T minus two.

Within a positive-weight chain, every greedy rule takes triples until none remains. Thereafter no triple can appear, since undoing pair contractions would exhibit a legal block of at least three earlier words. So the total number t of triples taken by any such rule is at least T/2.

## 3. Every budget, including unequal chain weights

Suppress the factor f for a moment. A greedy order earns min(2k, k+t, R) after k available actions. The optimum earns min(2k, k+T, R). For k at most T, k+t is at least 1.5k. For k at least T, k+t is at least 0.75(k+T). The common caps preserve the inequality. For several chains, fix the local tie orders induced by the run, extending them arbitrarily after stopping. Each list of marginal gains is nonincreasing. Greedy merges the weighted lists optimally for those tie orders. It does at least as well as allocating to these lists the budgets that a global optimum allocated to its own lists. Apply the bound chain by chain and sum. The inequality includes the zero-optimum case without forming a ratio.

## 4. Equality

Use six words, all reading and writing D. Only words 3 and 5 read an additional register, A and B respectively, with A distinct from B and both distinct from D. Use one-based numbering. The triples starting at 1, 2 and 4 each save two words. Taking 1 then the original 4 saves four. Taking 2 first leaves the four labels blank, A, B, blank. No legal triple remains. One more action saves one, for three total. The first argument's earliest-tie rule avoids this loss.

The statement is about contractions at one site per action. It does not apply to replacing all occurrences of a token across a corpus. Neither this paper proof nor the finite tests have undergone external review or proof-assistant verification.
