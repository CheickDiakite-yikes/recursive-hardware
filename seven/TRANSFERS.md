# Move one copy and keep the job the same size

22 December 2026 UTC · Follow-up to the [single-copy census](SENSITIVITY.md)

Trade one copy of BBDD for one of AADD. The job still takes 2,082 presses at the start and 2,081 at the finish. The printer still gets stuck with one spare. Make the opposite trade from the original job. Both bills stay the same again. This time the printer gets through.

## All 506 directions

The first test changed the size of the job. In this test one **transfer** decreases one word count and increases another by one. Each trial starts afresh with the same [1,005 copies](instance.json). We keep the seven starting stamps, all 115 legal stamps and the same atomic moves. The price ceiling is always the starting box's price on the edited job.

| Outcome | Add or remove one copy | Transfer one copy |
|---|---:|---:|
| No strictly cheaper finish | 23 | 151 |
| One spare reaches a strict win | 23 | 303 |
| A strict win exists but one spare fails | 0 | 52 |

Of the 52 blocked transfers, 30 move a copy between two outside words with the same doubled prefix. They leave all 58 prices used in the decision below unchanged. The other 22 change at least one of them. These include nine transfers from AA-prefixed outside words to CC-prefixed ones, twelve from BB to DD and the BBDD to AADD transfer above. Each of the 52 changes the price relative to the start somewhere in the full 1,315-state graph below.

This is a complete local census. We chose the question **after** the original result. A transfer costs two unit edits under the original definition. The two columns answer different questions. Neither gives the frequency of this effect on other jobs.

## Which prices decide the answer?

For a dictionary X, let v(X,w) be the number of presses for word w using X, minus the number using the starting box. Write p(X) for the sum of those differences times the original counts. The starting box has p = 0. The goal has p = -1. All the differences are between -3 and 3.

**Local decision rule.** Change the 23 weights by any real amounts whose absolute values sum to at most two. The goal remains the only possible strict winner. To reach a strict win with one spare, the goal must beat the new start and **at least one of the [58 listed dictionaries](transfer.json) must cost no more than the new start**. These two conditions suffice, even if some other cheap dictionaries become expensive.

Here is the finite proof. Each relative price can move by at most six. Retain every box of size at most eight with p at most six. Draw an undirected edge whenever each box contains at most one stamp absent from the other. Every feasible path in this neighborhood lies in this graph.

1. There are 1,315 vertices and 24,713 edges. The only vertices of size at most seven are the start and the goal. The next price for a seven-stamp box is 2,110. Three boxes attain it. None can erase that 28-press gap with six presses.
2. From each endpoint walk only through other boxes with p at most -6. Including the endpoints, these two regions have 208 and 526 vertices. They are disjoint, with no edge between them. All their internal vertices stay within budget after any allowed edit.
3. Take every vertex adjacent to both regions. There are 22 with p = 1 and 36 with p = 2. Delete all 58 from the full graph. The component of the start has 330 vertices and excludes the goal. Thus every feasible path must use at least one of them, even if it takes detours.
4. Conversely, any one affordable crossing joins the two regions. If the goal wins, both endpoint conditions hold and we can walk through. The starting box and the borrowed slot obey the original rules throughout.

This is a decision rule for feasibility. The minimum price among the 58 does not by itself give the optimum peak outside the stated budget test.

## Two exact distances at fixed total

Multiply every count by a positive integer c. Each transfer moves one copy. The two shortest distances now differ in general.

| Event | Minimum transfers | An attaining direction |
|---|---:|---|
| One spare reaches a strictly cheaper finish | ceil(c / 5) | BBCC to abcd |
| No strictly cheaper finish remains | ceil(c / 4) | abcd to BBCC |

**Lower bounds.** With at most c transfers, divide the resulting weights by c. Their total absolute change is at most two, so the rule above applies. This covers both proposed minima and every smaller distance. For a transfer from i to j, the relative bill changes by v(X,j) minus v(X,i). Its magnitude is at most the largest v minus the smallest v in that box.

The goal has range four. Eliminating its c-press lead takes at least ceil(c / 4) transfers. Each of the 58 crossings has range at most five and initially costs at least c extra. Making one affordable takes at least ceil(c / 5) transfers. A tempting bound of six would be loose. Three boxes at p = 1 do have range six. Deleting the 58 disconnects the endpoints even with all three present.

**Attainment.** In the [one-spare route](cert.json) the only box above budget prints BBCC in three presses and abcd in one. The starting box spends one and four respectively. Each BBCC to abcd transfer cuts the excess by five. Every other step can only improve relative to the start. The goal's advantage increases by four. Reverse the transfer to reduce the goal's advantage by four instead. A tie suffices to erase the strict win. The decision rule excludes another winner and all counts stay positive.

## How to check it

Run `make seven-transfer`. The [stand-alone checker](transfer.py) reads the job, computes the result, then compares it with [the archived rows](transfer.json). Use `python3 -B seven/transfer.py --print` for a fresh record. There is no solver or import from the search program.

* The checker generates every segmentation of each word. Fix a subset of the four stamps shared between words. The remaining 111 stamps each belong to one word. For each word, tabulate all subsets of its private stamps by size, price and multiplicity. Combining those tables word by word counts all 638,274,270,314 dictionaries of size zero through eight without listing them individually. Each size total must equal the corresponding binomial coefficient.
* A second pass uses the exact minimum attainable on the remaining words to enumerate all concrete boxes within six presses. Counts must agree at every retained size and price. This pass keeps redundant, overlapping and unused private pieces. It never upgrades a stamp to a whole word.
* Each trial independently searches the graph after repricing every vertex and compares the result with the 58-price test. In the data, a blank source means addition and a blank destination means removal. The number of reachable boxes counts the start. A negative difference favors the new box.
* Run `make seven-test` for an alternate search. It projects private pieces to whole words, builds the reachable component outwards from the start with a six-press allowance, then reprices its 474 boxes for every transfer. It finds the same 58 crossings, verifies that removing them disconnects the endpoints, and agrees on all 506 outcomes. The tests also introduce a path around a supposed cut, check both directions of the opening example and test the constructive edits through c = 31 and at a large integer.

All computations concern a single deliberately constructed printing job. The proof gives no evidence of a net hardware gain or compounding.
