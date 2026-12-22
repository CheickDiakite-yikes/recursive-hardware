# Can the obstruction be seen in circuit data?

22 December 2026 UTC · v1 · [Settings](protocol.json)

This is a prospective calculation on a previously studied corpus. We have already
seen the four-slot work in [Bridge](../bridge/README.md). The seven- and eight-slot
questions below were fixed before opening those new results. The mathematical
examples and certificate search are discovery work.

Use all 20 pinned EPFL designs and the existing mapped lookup tables in file
order. Each cell contributes its four truth-table bytes. Use the original
pin order. Take consecutive disjoint blocks of 32 within a design, discarding
only its short tail. Repeat at 64 as a secondary analysis. Pair seven and
eight slots on the same blocks. Start with the most frequent distinct whole
words, ascending byte order breaking ties. If all fit, record optimal.

**Primary question.** Does any block admit a strictly cheaper dictionary
yet require more than one spare for every such improvement? Count those
blocks at each capacity. Report the denominator including optimal starts,
the denominator admitting improvement and any unresolved cases. A positive
example needs an endpoint and proof of nonreachability with one spare.
A negative finding requires checking all cases or bounding missing ones.

Also record the least number of entries that must change to reach any
cheaper endpoint, and whether zero spares suffice. No restrictions on
repeated pairs, no demand to reach the absolute optimum, no increase above
the initial cost, and any usable substring is legal. One move permits at
most one addition and one deletion. Return all extra slots.

Time out a block and capacity after ten seconds and retain unresolved
outcomes. Resume by design. No sampling, repeated seeds, population inference
or claim of independent trials. Report counts per design. Count presses
alone. Header bits, a literal bypass and the cost of sending an update
belong to separate engineering questions. No speed claim follows from this
test. The circuit suite supplies data. We chose the encoding, partition and
update rules.
