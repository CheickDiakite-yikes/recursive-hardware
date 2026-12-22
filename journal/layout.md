# How much can the score layout matter?

For the two jobs in Figure 1, both winners survive across both readers and
all five cold price blocks when the programmable processor takes **1,002 to
2,315 more ticks** per extra batch than the current wired circuit. This
range is exact for the one-parameter calculation below. It is a post-hoc
sensitivity analysis of the implemented systems. We did no new simulation.

## What the earlier experiment measured

Both processors tried the same three ways of recording the winning digit.
The [earlier study](../flagship/matched/README.md) used one RV32I image,
ten unrolled comparison sites, 32 resident drawings per batch and the
same chosen rules on both ports. The nine batches cover three gaps each
on Optical, Semeion and an empty control. The two time columns show
[Optical gap two](../flagship/matched/results.json) in simulated ticks.
The last column gives the range across all nine batches.

| Layout | Wired | Programmable (P) | P minus wired |
|---|---:|---:|---:|
| Separate digit (direct) | 17,509 | 19,113 | +1,604 |
| Score above 4 bits (pack4) | 18,674 | 21,558 | +2,884 |
| Score above 24 bits (pack24) | 20,274 | 18,678 | −1,596 |
| Fastest tested on each port | 17,509 | 18,678 | +1,153 to +1,220 |

The wired port returns the score in its low bits. P returns it in the
high byte, with four counts below it. For pack24, wired must shift the
score left by 24 bits. P can mask off the counts. The [compiled instruction
check](../flagship/matched/check.py) explains why a shared layout can
favor either processor. Direct won on wired and pack24 on P in every
batch. The [integrated program](device/kernel.c) fixed those choices
[before timing](device/PLAN.md). Both experiments used Zig with RV32I
and `-O3`. The earlier marker intervals exclude search, installation and
builds. The integrated program also charges for repeating a batch.

## What changes in the model

Put 100,000 extra batches in gap two or gap three. In the active gap,
replace P's time per extra batch with the fully current wired time plus
`d` ticks. Use one integer `d` for both gaps and readers. Keep every
wired rate and every original four-round bill fixed. This includes the
basic reading, searches, checks, transfers and builds. Only the processor
used in the active gap determines whether a schedule pays the adjustment.

At 25 MHz, increasing `d` by one adds 4,000,000 ns to the bill of every
schedule using P in the active gap. All other bills stay fixed.
The cheapest in each group therefore stays the same. Across all ten
tables the cheapest P schedule is `PPPP`. The cheapest rival is `0022`
in gap two and `0003` in gap three. The digits give the number of rules
in the wiring in each round.

For each table and gap, subtract the P group's minimum at `d = 0` from
the other group's minimum and divide by 4,000,000 ns. In gap two,
`0022` needs `d` strictly above the crossing. The largest crossing is
1,001.8618325 in Optical block five. In gap three, `PPPP` needs `d`
strictly below the crossing. The smallest is 2,315.992181 in Optical
block two. The [checker](layout.py) also ranks all 34 schedules at
every integer in the range and at the adjacent integers.

| Earlier difference used as d | Gap two winners | Gap three winners |
|---|---|---|
| Direct (+1,604) | 10 × `0022` | 10 × `PPPP` |
| Pack4 (+2,884) | 10 × `0022` | 7 × `PPPP`, 3 × `0003` |
| Pack24 (−1,596) | 10 × `PPPP` | 10 × `PPPP` |

In Optical block five, the integrated gap-two rates are 18,539 ticks
for P and 17,358 for wired. The difference is 1,181. The lead of
`0022` over `PPPP` is 716,552,670 ns. **Saving P 179 ticks** per
extra batch leaves a difference of 1,002 and a lead of 552,670 ns for
`0022`. **Saving 180** leaves 1,001 and puts `PPPP` ahead by
3,447,330 ns. This would take a reduction of about 0.97% in P's batch time.

These projections borrow only the earlier differences. A recompiled
program could change both absolute rates, the cost of missing rules,
search and startup. The results cannot establish which processor would
win with different software or isolate an effect of hardware alone.

## Reproduce offline

The [layout checker](layout.py) reads both copies of the service markers
from the [earlier archive](../flagship/matched/traces.zip). It reconstructs
the 340 cold bills from [launches](device/results.json) and [build
prices](prices/results.json) and checks the [saved comparison](comparison.json).
Run from the repository root with Python 3.10 or later.

```sh
python3 -B -m flagship.matched.study
python3 -B -m flagship.matched.check
python3 -B -m journal.crosscheck
python3 -B -m journal.layout
```
