# When the same amount of work favors opposite decisions

Unzip this archive and run the following command from the resulting directory.
Python 3.10 or later is sufficient. The check runs offline.

```sh
python3 -B check.py
```

The script reconstructs 340 cost equations, compares two placements of
100,000 extra batches and proves a range of totals with opposite winners.
It uses integers and exact fractions. This is an arithmetic supplement
derived from the supplied measurements. The full experimental archives
are separate. The script cannot establish the provenance of the inputs,
replay processor traces or measure a physical device.

## Read a schedule

Each of two readers, A and B, makes four successive design decisions.
Each round includes one resident batch of 32 images. Gap 1 follows the
first decision, gap 2 the second and gap 3 the third. Each gap can receive
extra copies of its batch before the next decision. Write the counts as
`(x,y,z)`. The total number of **extra** batches is `N = x+y+z`.

Four characters specify which device runs each round. Treat these as
text, preserving leading zeros. `P` denotes a programmable device.
`0` is the starting circuit. Digits 1, 2 and 3 denote circuits incorporating
the first one, two or three decisions respectively. A circuit that lacks
the latest functions supplies them in software. At each gap, keep the
installed device, use P or build the circuit current at that gap. There
are 34 possible schedules. For example, `0022` makes a new circuit after
the second decision and keeps it for the remaining two rounds. The five
waiting schedules use only 0 and P. The other 29 build early.

## Reconstruct one bill

* `prices.csv` gives the build cost in nanoseconds and the file size for
  each device, reader and timing block. Five blocks repeat the builds.
  The two readers share the same 0 and P observations within each block.
* `ticks.csv` gives simulated tick counts for launches starting in
  zero-based round `start` and lasting `span` rounds. Columns `one`, `two`
  and `three` count the whole launch with that many batches in each
  included gap. Round 0 always has one batch. A single-round measurement
  also covers every older circuit that can stay installed. The checker
  verifies both successive differences and their sums over longer runs.
* `bills.csv` contains all 34 schedules for each reader and block. Charge
  the common firmware once (392,916,750 ns), each distinct build once,
  and 100 ns per transferred byte at every launch. A return to P requires
  another transfer. Consecutive identical characters share one launch.
  Each simulated tick costs 40 ns. The loader is already in the tick count.
  Stop at the fourth decision. A shared final build would add the same
  amount to every schedule for a given reader and block.

For a row with base cost `a` and gap rates `b,c,d`, the projected price in
nanoseconds is `a + bx + cy + dz`. The longer jobs assume constant rates,
reuse of resident images and serial execution. The simulations established
the short-run increments. The 100,000-batch jobs are projections.

## A decision at 100,000

For each of the ten tables, compare all 34 schedules. At `(0,100000,0)`
the unique winner is `0022`. At `(0,0,100000)` it is `PPPP`. The smallest
leads over the next cheapest schedule are 716,552,670 and 4,459,968,724 ns.

`paired.csv` supplies extra-batch ticks for twelve other batches of 32.
Within each pair the very same drawings move from gap 2 to gap 3.
Replace only the active gap rate, including rates for older devices.
This preserves the original four-round bill. All 120 comparisons of
paired placements retain the two strict winners. The smallest leads
are 644,552,670 and 4,327,968,724 ns. The twelve batches reuse the same
readers and timing blocks. They do not supply 120 independent histories.

The script also prices a decision made before the gap is revealed.
Assume that after choosing the first device, the decision maker learns
the entire remaining job for free. For each placement find the loss from
the best schedule beginning on the wrong device. Call the losses X and Y,
respectively. For probability p of starting on 0, worst expected loss is
`max((1-p)X, pY)` when placement precedes the private draw. Equalizing the
two terms gives `XY/(X+Y)`. The script prints the minimum of these values
across the original pairs and separately across the substituted pairs.

We also tried an exploratory accounting change. Subtract all `40*ticks`
nanoseconds from every base price, including all four searches and their
original reading work. Preserve firmware, builds, transfers and extra
batch rates. The original two winners persist with smallest leads of
848,456,550 and 4,325,265,124 ns. This is a counterfactual calculation.
The measured search savings are unnecessary for this particular reversal.

## When an early build and waiting can each win

For each integer total **from 84,832 through 603,744**, one allocation makes an early
schedule strictly cheapest in all ten tables and another allocation of
the same total makes a waiting schedule strictly cheapest in all ten.
The two allocations may depend on the total. This claim concerns the
original rates. It does not say that every allocation produces a reversal.

1. **Exclude smaller totals.** For each early schedule, find one waiting
   schedule cheaper at the origin and at each of the three single-gap
   allocations of n batches. A price difference is affine, so that
   comparison holds throughout the tetrahedron of totals at most n.
   The checker searches for the last such exclusion in each table,
   then tests a strict early winner at the next integer. A5 excludes
   every early winner through 84,831.
2. **Exclude larger totals.** Beyond the claimed upper endpoint, every
   waiting schedule except `PPPP` loses to it. The checker verifies this
   with each rival's smallest rate disadvantage and its base cost.
   For `PPPP` to win everywhere it must beat or tie `P1PP` in B5 and
   `PP2P` in B4. This gives `48440x <= 6614778110` and
   `48400y <= 7193201534`, hence x at most 136,556 and y at most 148,619.
   Against `0123` in A4 it needs
   `47120x + 47240y + 48040z <= 28759335506`. Thus
   `48040N <= 28759335506 + 920x + 800y`. Substituting the two integer
   caps and rounding down gives 603,744. The checker searches all rival
   inequalities for these bounds.
3. **Fill the interval.** Put all N extra batches in gap 2 for `0022`.
   For `PPPP`, start at `(0,0,84832)`, increase x to 136,556,
   then y to 148,619, then z to 318,569. Each unit step increases N by
   one. Each difference against a rival varies linearly along a segment,
   so strict wins at the two endpoints certify all intervening integers.
   The script checks every rival in every table. The first early win has
   a smallest lead of 16,350 ns. The last waiting win has just 466 ns.
   These are consequences of the tabulated prices. Small changes to
   measured costs could move the boundaries.

The printed individual intervals allow the allocations to differ between
tables. For their upper bounds, sort the three maximum per-batch savings
against `PPPP` as `s1 <= s2 <= s3`. In that order the checker finds
three rivals whose savings are those of the first one, two and three
gaps in the sorted list, with zero savings elsewhere. Let their base
premiums be D1, D2 and D3. Multiply their necessary inequalities by
`1/s1 - 1/s2`, `1/s2 - 1/s3` and `1/s3`. Each weight is nonnegative.
Adding yields `N <= D1/s1 + (D2-D1)/s2 + (D3-D2)/s3`. The checker
rounds down and verifies an integer allocation attaining each bound.

## When opposite first devices are forced

The previous question concerned building early. The first device is
a different decision. Two schedules can both build early yet start on
opposite devices. For the original ten tables, two allocations of the
same total can force opposite starts throughout the tables exactly at
**4,273 through 5,612 and every total from 84,832 onward**.

* Through 4,272, B2 always favors `0000`. From 5,613 through 84,831,
  A5 always favors `PPPP`. Each exclusion follows by checking all single-gap
  allocations at the two endpoint totals. Their convex hull contains
  every allocation with an intermediate total. An affine price difference
  strictly positive at the vertices stays positive throughout.
* For 4,273 through 5,612, put everything in gap 1 to favor `0000` or
  everything in gap 3 to favor `PPPP`. The checker certifies strict
  winners at both ends of both segments.
* For every N from 84,832 onward, `(0,N,0)` uniquely favors `0022`.
  It wins at the first total and no schedule has a lower gap 2 rate.
  Move exactly 10,000 batches to gap 3, giving `(0,N-10000,10000)`.
  For each schedule starting on 0, compare it with `PP2P` if it uses
  device 2 in gap 2 and with `PPPP` otherwise. At N = 84,832 each of
  these rivals wins its comparison by at least 310,009,309 ns and has
  a gap 2 rate no higher. Consequently every optimal schedule starts
  on P throughout the shifted ray.

The best continuation after choosing P can vary. For the shifted
allocation above, `PP2P` itself wins uniquely across all tables from
218,024 onward. The checker solves each pairwise inequality for the
first strict win and also tests the preceding integer. These statements
about unbounded totals assume the same constant rates indefinitely.

For every total from 218,024 onward, 0022 is cheapest among simple starts
and PP2P among programmable starts for both allocations. Each of the
two plans has the same minimal gap-two rate. Adding batches to gap two
therefore preserves the loss from a mistaken first choice in seconds,
even as the moved fraction of all requests tends to zero. The supplement
checks both starting groups and the two-option expected loss formula.
The relative loss tends to zero as work grows.

## Changing the program and allowing the old processor to keep working

The original program repeats at most three batches per gap. `flex.csv`
contains 52 continuous segments of the replacement program. The segment
names are `s-start-length` for P and `w-start-prefix-length` for wired
devices, with rounds counted from zero. The five columns give simulated
ticks with zero extra batches, then one or two extra per gap, then
(103,59,17) or (13,47,101) extra. The script assembles every plan again.
The new compile cost of 470,459,708 ns replaces 392,916,750 ns. Both
charges are common to every plan in their own comparison.

The following sufficient conditions give an interval without relying
on a single endpoint or a fixed reading time. Both initial devices are
ready. One can be selected for free. Later loads still interrupt service.
The comparisons include one base batch per round, both searches and
reading, as well as every transition cost in the specified schedule.

Suppose a fraction a of a build of duration B can overlap with extra
reading by the old processor, where 0 <= a <= 1. The total time for the
build and m old batches of combined duration S is B + max(0,S-aB).
The new device handles the rest. Coordination is free. No earlier start,
overlap with a search, or circuit transfer during reading is allowed. A controller able to pause freely at batch boundaries is a model assumption. Neither binary implements it. Each extra
batch may have its own service times. Use microseconds throughout.

* P takes between 740 and 850 per batch. This allows an added 0 to 100
  for moving each batch, equal across devices. Older wiring takes at
  least as long as P. Current wiring saves between 46 and 50. The script
  verifies these premises for the original rates and all twelve paired
  sets per reader in gaps two and three. Applying them to arbitrary
  future requests is a model assumption. The twelve additional sets were measured on the original binary only.
* For both programs, P wins the base job by over 30,000 against every
  other plan. In the active gap a plan without the current device can
  only keep its circuit or switch to an already available P. It has no
  new build to hide. Such a plan cannot improve its position against P.
* In gap two use PP2P. Its build takes at most 10,000,000. Other base
  costs above P are at most 80,000. Let P finish enough batches to use
  the allowed overlap. This takes at most aB/740 + 1 batches. For N
  batches, the lead over P is at least
  46(N - aB/740 - 1) - (1-a)B - 80,000.
* In gap three consider any plan installing circuit 3. Its base premium
  over P is at least its build B, at least 15,500,000. The old processor
  is never faster than P. Its first m batches can recover at most
  min(aB,850m) from that premium. The rest can save at most 50(N-m).
  Their summed benefit is bounded above by the value at m=aB/850,
  even if that relaxed choice is infeasible. P therefore wins by at
  least (1-a)B - 50(N - aB/850).

The first bound decreases with B and the second increases. Take the
worst permitted B in each. Let N be any integer from 230,000-213,500a
through 300,000-282,500a. Use the lower endpoint for the first inequality
and the upper one for the second. The resulting bounds are affine in a.
Both exceed 30,000 at 0 and 1, hence throughout. In the second gap any
optimal plan must install the current device. In the third, P alone
wins. The interval depends on a. The result makes no claim about one
job forcing the same decision for every possible degree of overlap.
