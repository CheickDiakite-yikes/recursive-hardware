# Do two shortcuts make each other faster?

**No growing lead over the fixed processor appeared in the tested family.**
Two useful shortcuts can look better than multiplying their speedups even
when neither increases the other's saving by a single tick. In the cases
where we measured extra ticks saved, one change to compilation erased all
of them. A processor built once could also run the candidate rules. It
finished every search ahead of the version using both shortcuts.

[Illustrated research note](../output/pdf/compound.pdf) ·
[Full earlier paper](../output/pdf/successor-full.pdf) ·
[All paired measurements](factorial.csv) · [Prices](PRICES.md) ·
[Handwriting and circuit changes](OTHERS.md) · [Replay](REPLAY.md)

## What would count?

In this project a processor chooses a useful instruction and then uses it
to look for another. There are three questions.

1. Can a shortcut help? Yes. In the [earlier study](../ring/README.md) it
   raised the number of on-time, verified second designs from 82 to 84
   of 96. The fixed processor found 88 on time.
2. Does having the first shortcut increase what we save by adding the
   second? We needed one more experiment to tell. The original study
   never tried the second shortcut by itself.
3. Does a sequence of useful discoveries build a growing lead over an
   affordable fixed machine after the costs of changing it? No under the
   tested contracts. A lead due entirely to avoiding one initial build
   actually shrinks as the work continues.

A speedup from the first shortcut can persist indefinitely. That alone
says nothing about what the second one contributed. Interaction in one
search is also neither necessary nor sufficient for a growing advantage
over a fixed processor. We test both claims separately.

## What the processor did

Eight lights form a circle. A rule reads each light and its two neighbors.
Eight possible three-light patterns give 256 ways to choose an on/off
answer for each pattern. The new state combines that answer with the
previous state of the light by exclusive OR. Given outputs for all 256
starting arrangements, the program searches for the third rule that,
together with its earlier two choices, best matches those outputs.
It tries all 256 candidates, stopping work on a candidate when that
candidate can no longer win. The program knows the targets. It never
sees which rule generated them.

We used one saved simulation state per program and task. The same program
ran six times in shuffled order. N used software for both inherited rules.
A accelerated only the first, B only the second, D both. P also used
hardware to test every candidate. A repeat of D served as a check.
All paths used the same simulated PicoRV32 processor with the full
programmable circuit installed. These switches change which instructions
execute. They do not remove gates. All candidates, decisions and final
answers matched an independent scalar evaluation. The repeat also matched
every timing and transaction checksum. No custom instruction ran on N.

We kept every one of the 96 earlier assignments, including rejected
designs. Each got its old four-round problem and a new six-round problem
with a previously unused teacher for that assignment. The 96 new tasks
used 74 distinct teacher IDs and the same hardware vocabulary. All 96
had the teacher as the unique best answer. These are related tasks,
not independent replications. The new tests grant no new admissions.
Every one of the 384 comparable original logs for N, A, D and P matched
its earlier counterpart byte for byte, including timestamps.

## Why a product of speedups gives the wrong answer here

For assignment 10001 the processor chose rule 56 after 177 and 29.

| Path | Guest ticks | Saving relative to N |
|---|---:|---:|
| N · software | 424,518 | 0 |
| A · first | 361,486 | 63,032 |
| B · second | 361,438 | 63,080 |
| D · both | 298,406 | 126,112 |
| P · fixed programmable | 241,952 | 182,566 |

The second saves exactly 63,080 ticks with or without the first.
Yet 1.423× for both is larger than 1.379×, the product of the separate
speedups. For positive running times, N/D > (N/A)(N/B) precisely when
AB − ND > 0. Define the additional saving I = (A − D) − (N − B).
Expanding gives the identity

    AB − ND = (N − A)(N − B) + N I.

When both save time separately and I is zero the ratio test **must** be
positive. This is ordinary arithmetic. It does not establish that any
given process accelerates itself.

| Ordinary builds | Searches | Product test positive | Exact addition | I positive | Fixed wins over D |
|---|---:|---:|---:|---:|---:|
| Original | 96 | 96 | 83 | 13 | 96 |
| Original with all three admissions | 88 | 88 | 78 | 10 | 88 |
| New six-round | 96 | 96 | 83 | 13 | 96 |

The middle row is a subset. The same 13 assignments produced all 26
positive interactions. The largest one, 10008, failed its second admission.
Rule zero alone made that original search **98,067 ticks slower**. Its
interaction of 132,120 accounts for 57.8% of the original sum of 228,716.
The 88 admitted chains account for only 62,308 ticks. Keeping the failure
makes it clear why a positive interaction need not mean two useful parts.

## What changed when we hid a value from the compiler?

After examining those measurements we [specified a control](BARRIER.md).
An empty assembly statement between the rules forced the compiler to
treat two values as unknown in all modes. We reran all six launches on
all 192 problems. The instructions used to calculate the answer can
change even though the values passed through this statement stay intact.

* I fell to exactly zero on all 26 exceptions and stayed zero on the
  other 166. The product test was still positive on all 192.
* N took 352,464 more ticks in total, with changes on 26 jobs. A took
  64,524 fewer ticks in total, with changes on six. The times of B, D,
  the repeat and P were unchanged on every job. The two changes account
  for the entire drop of 416,988 ticks in total I.
* The interaction in ticks equals four times the interaction in retired
  instruction count on every job in both builds. Decisions agree across
  builds. Binary layout and transaction hashes can differ.

A comparison that depends on how the software is compiled cannot isolate
a benefit from interactions between gates. The intervention could affect
scheduling, register allocation and layout. It may make software worse.
We retain ordinary compilation as the main comparison and make no
attribution to a particular compiler pass.

## Can the fixed circuit follow every step?

For each archived circuit we built a direct comparison against the
archived programmable unit. Both receive the same instruction word,
two 32-bit operands, reset and request signals. A Boolean solver looked
for any difference in the answer or the signals that acknowledge,
stall or authorize writing it. We excluded just one situation from
the comparison, a live custom instruction for a rule missing from the
specialist. [All 288 checks](proof.json) passed. These include the empty
initial unit, which accepts no custom calls, and three designs that
missed a physical limit. A changed output bit gave a counterexample
on rule 29. Removing the condition gave another on rule 254 for a
specialist holding 29 and 177.

**Conditional replay argument.** Take the same deterministic core,
program and initial state, at the same clock, with identical memory
responses and external inputs. Assume every active custom request
throughout the run names an installed rule. If states agree at one
tick then requests agree. The circuit comparison gives identical
answers, stalls and writes, so the next states agree. By induction
the programmable unit can replay that specialist's execution through
any number of ticks, including a search on a target never seen before.
Apply the argument afresh at each common stage boundary. Changing
programs, transferring state or paying to install a design is outside
the induction. The automated proof covers the interface. The induction
is an argument about a deterministic surrounding system.

This defines a limit on what we can learn from this particular setup.
A guest using an installed subset cannot outrun a rival allowed to run
the identical program and emulate it tick for tick at no extra dispatch
cost. The fixed processor fits all three original placements, using
2,398 of 2,400 allowed logic cells. It can also choose to accelerate
the candidate rules. Whether that second strategy actually saves time
has to be measured. The closest original search was 10058, at 162,448
ticks against the fixed processor's 134,522. The smallest lead on the
six-round tasks was 44,470 ticks.

A faster clock, more work per call, a cheaper memory path or an operation
outside this interface changes the problem. The proof does not cover
arbitrary code that probes the presence of missing instructions. It
neither establishes economic optimality nor proves that all recursive
hardware improvement is impossible.

## What if the team has to deliver the circuits too?

[Two different cost comparisons](PRICES.md) give different first winners.
With design checks available to both teams and a cold start, the
programmable unit leads by at least 8.107 seconds on each of 88 complete
chains priced separately. If both teams must also build and validate
every specialist, that work cancels. Using the specialists then avoids
one extra build, worth about 10.067 seconds. The programmable unit saves
1.03716508 seconds per 264 searches across all 88 chains. Staging wins
by 9.03 seconds on the first pass. The bank passes it on the tenth.
Replaying the same work is a sensitivity calculation, with no caching.
Neither contract makes the staged lead grow.

[Two other audits](OTHERS.md) address different explanations. On the
handwriting programs the fastest available searches with at least two
wired rounds took at least 1,103,865 ticks more than a complete resident
programmable run on each of the four nonblank datasets. This even
forgives the failed accuracy test and gives away all other work. On the
circuit rewiring tasks the smallest replacement image needs 16.4567 ms
at the assumed transfer rate. The entire remaining fixed job takes at
most 3.16636 ms. No pooling across studies. These are particular
workloads and serial schedules. We did not measure a device, an electricity
bill, actual transfers or unknown integration costs.

## A prediction that could fail by one tick

We noticed after seeing the earlier results that every intermediate
interaction fell on a straight line. We fit a separate line to the first
and last candidate reports of each original four-round search. Let K be
the cumulative number of times the first inherited rule is evaluated.
The initial preparation uses it eleven times. Every assignment obeyed
one of the following formulas on the original and six-round panels.

| Interaction in ticks | Pairs | Interpretation |
|---|---:|---|
| 0 | 83 | Exactly additive |
| 4K | 9 | Four extra ticks saved per use |
| 8K | 2 | Eight per use |
| 4(K − 11) | 1 | Four per use after preparation |
| 24(K − 11) | 1 | Twenty-four per use after preparation |

This fit is retrospective. We then [froze a prediction](FORECAST.md)
at ac56141 before simulating two different random tables per pair.
We filled the outputs with random bits, preserving the requirement that
rotating the input rotates the output. There was no planted solution.
The program ran the three-rule sequence once on one table and seven
times on the other. The challenge kept the original binaries. The
independent scalar evaluator computed K from pruning decisions without
reading measured times. The archived digest fixes all predictions.
The first one-round launch doubled as the setup pilot. The formula and
generator preceded that pilot. We materialized the numeric predictions
after the pilot, before scoring any forecasts or starting the other jobs.

| New searches | Decisions and final emissions | Wrong predictions | I positive | Fixed wins | Smallest fixed lead |
|---|---:|---:|---:|---:|---:|
| 96 one-round | 24,672 | 0 | 11 | 96 | 46,126 ticks |
| 96 seven-round | 24,672 | 0 | 13 | 96 | 341,850 ticks |

**All 49,344 contrasts matched to the tick.** This predicts a difference
of differences, not elapsed time or the winning design. The individual
reports are nested observations. These are 96 known pairs, 192 new targets
and zero new independent processor families. The test makes a specific
prediction even for the worst old case. On 10008 the eleven initial uses
gave zero extra savings. At 11,621 uses the formula gives 24 × 11,610 =
278,640 ticks. That was the measured value. The fixed processor was
still ahead by 379,118 ticks.

This diagnostic is intentionally poor as a test of design usefulness.
Seventy one-round searches and 15 seven-round searches tied for first
place among at least two rules. Even the smallest winning mismatch count
was 776, beyond the earlier limit of 512. None qualify. The experiment
shows that the apparent extra saving can be predicted from the amount
of repeated work, even where the designs are useless. Together with the
compiler control it undercuts an interpretation based on increasingly
powerful hardware. It supplies no universal law for different programs,
processors, compilers or costs. See [every prediction outcome](forecast.json).
