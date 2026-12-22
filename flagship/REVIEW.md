# What could make this paper wrong?

**[Read the second review of the full 28 pages](READER_REVIEW.md).**
It prompted a [new experiment](matched/README.md) that reversed the reading
result in all nine batches. The schedule bound below applies to the original
programs. This page records the first release.

22 December 2026 UTC. Internal review of the synthesis and its new
comparisons. This is a record of objections, checks and changes.

## Did we give the new circuit an easy win?

Yes. Every candidate in the primary experiment uses the earlier rule.
The switch test isolates the value of running it. It says little about
how often the rule will be needed elsewhere. A fixed processor able to
run any of the 256 rules finished ahead of the changing processor in
all 264 complete comparisons. The three stages within a history share
inputs. We cannot call them 264 independent experiments.

A reviewer caught a second ambiguity. Both copies submitted on time
in 84 pairs, including two rejected pairs. In 82 pairs both submissions
also passed. In run 10008 the circuit submitted in 280,607 ticks but
failed uniqueness and usefulness. The figure on page 4 separates these
events. Page 5 shows how choosing a deadline afterward changes the
success difference from two to as many as 52.

## Did we change the experiment until waiting won?

The new comparisons are retrospective. We had seen the original
results. The [initial design](PLAN.md) and the [later challenges](STRESS.md)
record the order. The eight schedules share a reset rule. The original
processor can do better by running continuously. We included that
option. The observed intervals are real simulator outputs. A sum of
chosen intervals and host costs is a reconstruction. Fresh hardware
measurements or a different deployment could change those costs.

We also corrected the statement about second place. Building after
round two was the closest challenger for the original layout. At
Semeion layout seeds 19 and 41, building after round one came second.
A band of 21 simulated ticks on page 13 is a property of a hypothetical
equal fee, too narrow to justify a real timing recommendation.

## Can an early build win if it reads enough drawings?

Gemini Neon Extra High challenged the original design and then read
the assembled 26-page draft. The key objection was that page 14
compared longer use against a single waiting plan. The analysis on
pages 15 and 25 followed that review. We checked every service interval
against the two-phase programmable machine, including the empty grids.
No early plan wins against both waiting options for any nonnegative
mix of copies under matched prices. The conclusion concerns these
particular programs. Our proof does not assume that an unknown future
can be predicted by the processor.

A separate reviewer changed just the startup receipts. Nine of 63
comparisons against the programmable machine reversed. The weighted
bound on page 25 survives. Its smallest positive margin was about
0.187 seconds on empty grids with seed 41. That is the slack of the
inequality, distinct from the observed time between two runs.

Charging different prices for the identical compiled binary can reverse
the full ranking. For the selected Semeion example the early plan wins
by 0.0743 seconds over continuous waiting. Give all designs the higher
price for that binary and the programmable processor wins. This is an
intentional test of sensitivity. An actual operator may have different
costs at different times. An unmatched example cannot isolate a benefit
of hardware feedback. The effect of concurrent building, an uncertain
future, or tasks that exceed a fixed design's capacity remains open.

## Did the mathematical result explain the hardware data?

No mechanism in this project converts the printing cost to processor
cycles. We separated the mathematics, stated the word length, starting
boxes and move rules, and kept the circuit census separate from the
four-slot example. Among 12,616 overlapping cases only 16 required
a spare to reach a first improvement within the original press count.
The general thresholds need mathematical scrutiny independent of the
code. The replay checks finite examples and stored proof records.
It cannot certify the entire proof or establish priority.

## Release record

- Code and PDF at [b245b5e](https://github.com/CheickDiakite-yikes/recursive-hardware/commit/b245b5e556df6fbadfb7fd12337e2a38bb6606a9).
  A 344 MiB export created by `git archive b245b5e` ran
  `make successor` in 17.477 seconds and `make successor-paper` in
  0.825 seconds with ReportLab 4.4.10. The largest reported child
  resident set was 233,439,232 bytes. The resulting file was byte-identical.
  Its SHA-256 was
  `9092b3a734495a51b6e5e54659562aaba1c03ca4276ae3c76d05ca9d50014d39`.
- Local host was a 12-core Apple M4 Pro with 24 GiB. The replay used
  Python 3.14.6 and the renderer 3.12.16. No new chip layout was run.
  The shell timing utility initially failed to query a system counter
  after the checks passed. We reran both commands with Python wall
  time and child resource counters, recording zero exit codes.
- `make test` passed 277 tests. The PDF passed 159 selected text checks
  including every schedule row. The checker rejected one altered text
  fragment per page in memory. These tests cannot detect all misleading
  explanations. We also inspected the rendered pages and revised wording.
- `python3 -B -m flagship.navigation` checked all 28 bookmarks, 132
  internal links, text margins and the existence of 55 distinct pinned
  Git targets at their cited revisions. Checking the external URI scheme
  does not guarantee availability of an external website.
- The first headless Chrome launch was blocked by the local sandbox.
  An authorized temporary profile tested the figure offline at widths
  of 320, 375, 768 and 1280 pixels. All ten costs matched the data in
  each of 216 scenarios, with no script errors or remote requests.
- No independent laboratory replication, formal peer review, physical
  board test or human reader study has been completed.
