# Count the unions on the other side

A second follow-up, 21 December 2026 UTC. The first stopping rule caught 8 of the 17 structural failures among 251 third answers. It missed cases with many overlapping rectangles. For example, the graph in case 77 had eight nonempty distinct rectangles. Their naive bound is 256. Even counting incomparable subsets of rectangles gave 38. There were just 23 distinct successor functions. We inspected this case before developing the following program.

## Identity

Let a relay mask M select which intermediate vertices can carry a signal. For each pair of vertices u,v let P(u,v) be the relay indices on two-step paths from u to v. The new graph has an edge u to v exactly when M intersects P(u,v).

Consider X, the complement of M among the live relays. The zero outputs are precisely those pairs whose supports P are contained in X. Let J(X) be the union of those supports. Two settings give the same graph exactly when their J values agree. In one direction the zero outputs determine the union. In the other, P is contained in X exactly when P is contained in J(X), since J(X) lies inside X and includes every support contained in X.

Every union of supports occurs as J when X is that union. Thus if all live settings are allowed, the number of distinct **graphs** equals the number of distinct **unions of support sets**. Neither side counts the empty union twice. With at most nine live vertices, any active selection can be padded by irrelevant vertices to the required size 16 through 23. Hence the identity is exact in the declared regime. It is a consequence of the standard correspondence between common attributes and common objects in a binary relation. We make no priority claim for that correspondence.

## Guest implementation

A direct set of outputs needs 1,024 bits per graph. The dual program stores a single small integer per union. Pack at most nine live relays into bits. Starting with zero, add each support by taking its union with every known union, stopping as soon as the count reaches 24. The list never exceeds 24 words and a 512-byte visited array suppresses duplicates. At ten or more live relays the program abstains. This is a space choice, not a mathematical boundary. The algorithm counts the full graph family, not how many graphs a particular set of probes can tell apart.

## Test before the draw

Freeze the code and then draw 256 further histories, disjoint by root from both earlier samples. Run the unchanged first two searches, then fork at the input to the third search. Compare original and instrumented firmware on the fixed RTL. Verify every proposal and output. Report third-stage flags, additional cycles and false stops on fourth tasks. Count earlier generator failures separately. Compute the simpler two thresholds from the same exact graph. Check the declared capacity against independent full output counts whenever the program elects to count. For fourth-stage failures beyond nine live vertices, attempt an exact count offline and mark large unresolved cases. Time all checks including control work, retain misses. Any false stop or model mismatch disqualifies the method. The practical question is how many otherwise useless builds could be recognized without seeing the next probes. No successor circuit is actually fabricated or built in this test.
