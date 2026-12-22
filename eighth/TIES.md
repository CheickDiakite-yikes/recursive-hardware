# How much of the distance comes from breaking ties?

22 December 2026 UTC. Exploratory diagnostic selected after reading both
eight-change examples. All 32 words in each occur once. The first 8 in byte
order form one of many equally good starting boxes.

Consider all best whole-word starts and all global optima, with the
original budgets. For each optimal target minimize its distance to a
best whole-word start. Report the smallest and the **largest** such distance
over optimal targets. This order of quantifiers matters. We may rearrange
tied whole words first without ever changing price. Every such swap still
uses one move. A small residual distance certifies reachability, without
reducing the actual number of changes from a fixed start.

Compute both extremes for every case by enumerating all shared subsets.
If the maximum over targets is at most six, the earlier theorem supplies
one-spare paths from every best whole-word start to every optimum of this
case. If it exceeds six, keep it visible even if easier targets are safe.
Independently check the most distant observed cases. Keep the original
byte-order distances and all denominators.
