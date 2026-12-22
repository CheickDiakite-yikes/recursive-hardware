# Questions from the manuscript review

22 December 2026 UTC · Automated review in Antigravity

Gemini Neon Extra High reported reading the text and rendered pages of the
[seven-page PDF](receipts/manuscript/0d7fab5.pdf) in a fresh conversation.
It returned the matching [digest](receipts/manuscript/original.json) and
details from each page. We asked it to use only that document at first,
to distinguish false statements from missing proofs, and to try to disprove
the main claim. It recommended **rejecting the standalone manuscript**.
Its strongest objection was that the two upper bounds depended on external
proofs, the scope was easy to misread and the circuit mapping was absent.
It thought a school reader could follow the bill calculation but would
have to take the upper bound on trust.

In the second round we asked it to attack its own counterexample and
read the two proof notes, their Python checkers and the circuit analysis.
It reported no remaining mathematical objection for exactly four letters
and recommended **major revision** as a discrete reconfiguration note.
It did not run the certificates or independently reproduce the circuit
counts. Gemini also helped develop the example in an [earlier
conversation](REVIEW.md). These are our summaries of automated criticism.
Neither model agreement nor this exchange constitutes peer review.

### Reread and corrections

Gemini reported reading all 14 pages of the [revision at
933d863](receipts/manuscript/933d863/eighth.pdf). It gave the matching
[file digest](receipts/manuscript/933d863/digests.out) and listed the three
attachments. Its recommendation changed to **accept with minor revision
as a discrete mathematics technical note**, conditional on checking the
verifier and correcting page 12. It did not execute the attachments.
We [ran them in isolation](receipts/manuscript/933d863/alone.out). There
has been no submission or acceptance by a journal or conference.

* **Does every strictly decreasing route start with 0000?** No. That
  statement needs the word *direct*. Gemini supplied ff0000 as a detour.
  We checked all eight possible first removals. The bill falls from 104
  to 103. Replace ff0000 by 0000 to reach 100, then exchange the seven
  remaining old words for seven goal words to reach 93. Every move helps.
  The detour takes nine swaps. A direct eight-swap descent must start
  with 0000, since any other incoming stamp ties at 104. The final page 12
  and a [regression test](../tests/test_eighth.py) make this distinction.
* **Can a reader check 9/70?** We added every word of block 75 to page 7,
  distinguished the departing and arriving whole words, and gave the
  frequencies. The last page now includes the titles, authors, years
  and venues of the three cited papers.
* **What can readers check without a computer?** Gemini verified the
  31,824 count by hand. Its strongest remaining technical objection
  concerned the reliance on enumeration for the byte lower bound. We
  derived the argument below and sent it back for a fourth challenge.
  Gemini found it sound and asked us to explain overlapping fragments
  and the seven-press gap explicitly. The [15-page edition](../output/pdf/eighth.pdf)
  includes those details.
* **What remains open?** How early can one spare fail at length six?
  What is the exact worst-case growth beyond eight replacements or
  under byte budgets? Does any processor pay back the whole cost of
  redesign? The arithmetic on two example orders settles none of these
  questions. The upper proof still assumes more mathematics than the
  print-shop story. The full circuit census requires the repository.

### Fifth round on the final PDF

Gemini reported reading all fifteen pages of the [file at
30a4832](https://github.com/CheickDiakite-yikes/recursive-hardware/blob/30a4832e10f9e014803e33415580702dad1f99fa/output/pdf/eighth.pdf)
and returned the matching SHA-256
`9f338dd8d82935b39c3111a57a5b6484e46bc422d530b433cb6508e0a9af0599`.
It confirmed the block 75 premises, the detour on page 12, the byte proof
on page 14 and the print citations. It reported finding no further
mathematical error in the text. It did not execute the attached verifier
or the EPFL analysis. Those are [local checks](receipts/manuscript/README.md).
Page 15 pins a7b329f for the experimental inputs, scripts and proof tables.
Use 30a4832 for the revised PDF generator and the added regression tests.

The last challenge asks for a sharp first failure at length six and bounds
as distance and word length grow. To establish six as first in this class,
one would need a one-spare proof through five at that length for all allowed
weights. A verified example at a smaller distance would refute that answer.

## Does the threshold survive six letters? (original pages 1, 4, 7)

No. Page 2 said every word had four letters, but the headline and the
upper-bound page needed the assumption too. The counterexample below
refutes the unrestricted reading. The restriction is substantive.

Gemini proposed four triples ABC, DEF, GHI, JKL. Concatenate each pair
of different triples once, in the displayed order. Start with these six
whole words, each printed twenty times. Also print mnopqr and stuvwx
twelve times apiece, and each triple doubled once. Buy the four triples
and the two lowercase words. The bill goes from 288 to 272.

**An objection to the objection.** AB and BC also serve multiple words.
We asked Gemini why these shorter pieces could not rescue a path. Replace
each private piece by its entire word and each shared two-letter piece
by the triple containing it. If a private piece was available on a word,
that word now costs one. Otherwise every usable piece stays inside a
triple, whose full stamp is at least as good. The elementwise map cannot
add or remove two images in one step. Merge duplicate images.

Count p installed triples and q spare places. Each triple earns four
presses on its doubled word and consumes a slot worth at most 60. Losing
an old stamp costs 100, 60 or 20 as zero, one or two ends arrive. After
crediting the slot, only two ends can help, by 40. Therefore

    excess >= 56p - 40 C(p,2) - 60q.

Returning the spare, only p = 4 can win. At p = 2 the excess is at least
72 − 60q. With q = 1 the bound is twelve, and the route below attains it.
The disappearing triple would cost two presses per copy to spell out.
The four-letter proof allows just one extra per missing distinct end.

| Step | Remove | Add | Bill |
|---:|---|---|---:|
| 0 | | | 288 |
| 1 | | ABC | 284 |
| 2 | ABCDEF | DEF | 300 |
| 3 | ABCGHI | mnopqr | 300 |
| 4 | ABCJKL | stuvwx | 300 |
| 5 | DEFGHI | GHI | 276 |
| 6 | DEFJKL | JKL | 252 |
| 7 | GHIJKL | | 272 |

We also checked [all 132 stamps](six_letters.py) directly, evaluating
all 32 cut patterns per word. At a one-spare ceiling of 299, exactly
2,409 boxes are reachable. No cheaper finished box is among them.
The 1,127,737 distinct neighboring boxes outside have minimum price 300.
[Exact peaks](six_letters.json) for zero, one and two spares are 360, 300
and 288. This example does not locate the first failure for six letters.

## Where is the upper proof? (original pages 2 to 4 and 6)

The question is about the number of old entries absent from the target.
It allows any positive real word weights, a whole-word start, a same-size
no-worse target, and one chosen shortest spelling for each word. A loop
has **two** ends on the same stamp. The two-stamp condition concerns an
unordered pair of distinct arrivals used by different departing words.
The [seven-row proof](README.md) handles one use and the [six-row
proof](../seven/PROOF.md) allows two. A pattern counts an edge multiset
on labeled vertices. Symmetries allow different orbit sizes, so the total
need not be divisible by seven.

For this review we wrote [a second verifier](referee.py) for both archives.
It enumerates every vertex permutation, compares rational coefficients
with Python fractions, and simplifies sets of signed clauses. It shares the
proof format and mathematical reduction. The first branch choice timed
out after 75 seconds. Branching on a frequent variable of both signs
finished in about 35 seconds. Both original checkers remain in the audit.

## Which conclusions depend on the starting order? (original pages 5 and 6)

The [updated results](RESULTS.md) give the connectedness argument for all
sixteen no-spare cases. The 43 reachable states are summed over sixteen
separate components. The nearest tied start can depend on the target.
The shortest-path and order checks were our own follow-ups to the wording
of page 5. A statement about three entries would be false if read as a
guarantee of three moves. Counting every direct order uncovered the
9/70 exception at block 75. These are exploratory results.

## What if a short stamp costs less space? (original pages 1 and 7)

In response to the second review we changed the capacity rule. Each
letter occupies one byte. Let any number of stamps coexist. Return to at
most 32 bytes at the end and keep the bill at most 852. We used every
substring, including private fragments, because projecting to a whole
word can increase its byte cost.

At 35 bytes [an exhaustive search](bytespace.py) reaches 1,096 boxes.
None improves with the borrowed bytes returned. The least bill across
277,842 boundary boxes is 858. At 36 bytes the original two-spare
schedule works and ends at 22 bytes. [The complete byte trace](bytespace.json)
establishes a minimum of four extra payload bytes on this instance.
The exploratory search at 36 stopped at a size limit. The explicit path
settles sufficiency. This says nothing about a general byte threshold,
tag bits, alignment, a physical atomic writer, search cost or throughput.

### A hand proof of the byte threshold

Gemini pointed out that cheap boxes already fit in 35 bytes. Replace
AACC and AADD by AA, CC, efgh and abc. The resulting ten entries
cost 802 presses in 35 bytes. Can the shop reach them safely?

Suppose the bill stays below 858 with capacity 35. Before the first ten-entry
box there can be at most **one** shared double letter. The first two
would already cost at least 858 with at most nine stamps by the original
slot bound. A jump from nine to ten requires a pure insertion of at least
two bytes. Its predecessor must have nine stamps in at most 33 bytes.

Let H be the sum over the eight old words of four minus the length of
their longest private stamp, using zero length if absent. For AACC the
private choices AC, AAC, ACC and AACC all cover the middle AC and touch
both end pairs. Only the longest can help. The same holds for every
old word. Extra private stamps still occupy space.

| Bytes freed on one old word | 0 | 1 | 2 | 4 |
|---|---:|---:|---:|---:|
| Least loss with one shared double | 0 | 42 | 84 | 84 |
| Loss without a shared double | 0 | 42 | 84 | 126 |

The old words lose at least 21H. Every private stamp outside saves at
most 21 per byte. Only a whole lowercase word attains that rate. A
lowercase triple falls short by 63 − 56 = 7, a pair by 42 − 28 = 14.
These bounds add over disjoint uses. A repeated word can save at most
27 in total from a private triple or whole word. A shared double earns
18 on its repeated word and consumes two bytes.

* **One double.** At most H − 1 bytes remain for outside private stamps.
  The excess is at least 21H − 21(H − 1) − 18 = 3. Any unused byte or
  redundant old piece loses at least 21, any partial old purchase wastes
  at least 21 compared with the table bound, and outside purchases lose
  at least seven unless tight. Thus a bill below 858 requires exactly
  33 bytes, all in whole words except that double. The size would be
  two modulo four, an impossibility.
* **No double.** With H at least two, the table gives a loss of at least
  21H + 42 against savings of at most 21(H + 1). At H = 1 the loss is
  42 and two outside bytes save at most 28. At H = 0 the ninth stamp
  cannot fit. This exhausts all predecessors, even after detours.

If the route never reaches ten entries, it cannot end cheaper in 32
bytes. The same accounting gives an excess of at least zero without a
double and 24 with one. The one-spare path fits in 34 bytes. Thus both
34 and 35 bytes have exact minimum peak 858. At 36 bytes the peak is 852.
An independent [test](../tests/test_eighth.py) fixes each possible shared
set of size zero or one and combines **all** private subsets by entry count
and payload, checking both critical inequalities without a path search.

Recheck the additions with `make eighth-review eighth-test`. Use
`make eighth-audit` to include the original tables and proof checks.
