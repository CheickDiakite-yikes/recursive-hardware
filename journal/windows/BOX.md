# Why the first choice can change twice

Suppose a scanner can temporarily switch back to a programmable processor
while a new circuit is being built. Give it zero, one, then two chances
to do this. In the examples below, its best **first** decision is to
build now, then wait, then build now again. The total time can only
improve or stay the same with each extra option. What changes is which
first decision benefits more.

Could this happen simply because one particular build happened to be
slow? We tested two ways of changing the prices. The first gives the
three builds exactly the same price. The second allows them to vary
independently and changes the timing of the deliveries. In each row,
the same work, prices and overlap apply to all three allowances.

| Extra batches now, after lesson two, after lesson three | Build time in seconds | Fraction available for reading |
|---|---|---|
| 50,000, 100,000, 100,000 | One common time from 5 to 32 | One common fraction from 99.5% to 100% |
| 50,000, 70,000, 130,000 | Independently 6–18, 7–10, 15–32 respectively | Independently 95% to 100% at each build |

The proof gives the following minimum advantages in nanoseconds over
the best plan that starts the other way. Each entry is a conservative
lower bound, rounded down. For example, even in the first row with no
temporary returns, waiting costs at least 91 milliseconds extra.

| Case | No return, build | One return, wait | Two returns, build |
|---|---:|---:|---:|
| Common time and fraction | 91,382,398 | 498,460,623 | 103,205,750 |
| Independent times and fractions | 140,452,894 | 230,099,503 | 299,406,753 |

These are **post hoc sensitivity tests** on the 20 earlier cost tables
from two histories, five timing blocks and two program versions. They
reuse observations. We chose the ranges and the second split after
examining the behavior. The independent ranges contain all the
corresponding measured build times. No measured overlap is implied.
The separate [new input test](PLAN.md) has a different purpose.

## Where the claim fails

Keep the first row's queues. Use full overlap and set build times to
32, 5 and 5 seconds. Now the best first choices are **wait, wait,
build** in all 20 tables. With no temporary returns, building first
costs between 1.556274200 and 1.654250800 extra seconds. All three
times are individually inside 5–32 seconds. They violate the requirement
that the first row use one common time. In particular the first row
does not establish a result for independently varying prices.

## What the allowance covers

We use the [four-round model](../RETURN.md). A programmable processor P
is already installed. Each of the 13 schedules beginning with P can keep
the current device, load P or install a new circuit containing all rules
chosen so far. Ordinary changes are paid as usual. Only the extra
temporary reloads of P count against the allowance. Before a build, a
temporary reload pays 17,544,120 ns for the file transfer and memory
load with zero additional surcharge. The reload lets P serve batches
during construction, then gives way to the new circuit. For each first
choice the remaining plan is optimized with the later queues known.

Only the cost and available fraction of file production vary within a
table. All plans that build after the same lesson face the same time
and fraction, even if different processors read during construction.
The jobs repeat batches already in memory. This test neither measures
live state movement nor establishes recognition quality.

## How to check a continuous range with finite arithmetic

Fix one schedule and which of its builds temporarily reload P. At a
break with a build, let

* B be the time to make the circuit file and t the available fraction,
* n be the number of extra batches,
* u be the time per batch on the processor available during the build,
* v be the time per batch on the new circuit.

Use nanoseconds throughout. Reading m batches before switching to the
new circuit costs, including production,

    B + max(0, m u − t B) + (n − m)v.

The checker requires u ≥ v > 0 and n u at least the largest allowed B.
If batches could be split, m = t B / u would minimize this expression.
Before that point another batch saves v, and after it another costs
u − v extra. Rounding m down to a whole batch loses less than v, at
most u. Thus the true integer minimum has the form

    n v + B(1 − t v/u) + e,     0 ≤ e ≤ u.

For a break without a build, all the extra batches can use the faster
of the two available devices. Include that cost in a constant. For
each active build, remove its original production charge from the
recorded bill and add n v. Keep ordinary loads, transfers and launches.
Add the fee for each temporary return. The result is the fixed part
of this plan. One can now vary B and t without paying twice.

Compare a plan r taking the opposite first decision with a plan a taking
the stated first decision. We need a lower bound on time(r) − time(a).
Subtract the two fixed parts. Drop r's nonnegative errors and subtract
the sum of a's upper error bounds. For each group of builds sharing a
time and a fraction, let M be the difference in the number of builds
and F the difference in the sums of v/u, in the same order r minus a.
Their remaining contribution is B(M − t F). The common case uses one
group for all three builds. The independent case uses three groups.

Within a group, B is positive, so the smallest coefficient occurs
at an endpoint of the t interval. If t₀ is its lower end, write

    s = M − max(t₀ F, F).

Add min(B_low s, B_high s) for that group. This bounds the difference
throughout the continuous interval, including prices at which the best
integer split changes.

For each r we take the best bound over a. A different a may serve as
the witness for each r. The best plan with the stated first decision
can always do at least as well as its witness. Taking the minimum over
all r and then over the 20 tables gives the reported guarantee. A
nonpositive bound by itself would leave the question unresolved. The
failure above uses actual integer minima.

## Reproduce

From the repository root, run the [certificate](box.py) and
[tests](../../tests/test_price_box.py) with Python 3.10 or later.

```sh
python3 -B -m journal.windows.box
python3 -B -m unittest discover -s tests -p 'test_price_box.py' -v
```

The tests optimize integer splits separately by binary search at all
four common corners and all 64 independent corners in each table.
They also check an interior point with changed service rates and require
rejection of a missing schedule and invalid assumptions. The argument
above supplies the guarantee between corners.
