# What if a processor missed an update?

Exploratory supplement, 22 December 2026 UTC. We have seen the
[12-batch comparison](../diverse/PLAN.md). It measured the first
processor and the one with every chosen layer, leaving open the cost of
a processor only partway through the updates.

Reuse exactly those 12 batches in the same order on both histories.
Measure the first update alone in gaps 2 and 3, and the first two updates
together in gap 3. These are the only unobserved prefix lengths. Repeat
the original one-round procedure with n = 2, the same firmware, simulated
processors, marker interval, checkpoint controls, oracle and checks.
Keep every launch, including any failure. Require matching training scores
and decisions, and use no labels for the 32 drawings.

Report each measured start-to-start interval in ticks alongside the
corresponding earlier observation. Compute its difference from reading on
the current circuit with the same images. These are simulated service rates
for resident images. Using them to price longer jobs would be a projection.
A sensitivity check on the same drawings cannot establish performance
on independent model histories or a physical device. Run all 72 cases
serially, with existing deadlines, a 250 MiB scratch limit and no new
circuit builds.
