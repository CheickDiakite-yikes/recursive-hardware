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

Recheck the additions with `make eighth-review eighth-test`. Use
`make eighth-audit` to include the original tables and proof checks.
