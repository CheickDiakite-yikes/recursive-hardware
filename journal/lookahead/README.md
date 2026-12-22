# Knowing the next batch count and the total can still leave a choice open

This is an exploratory calculation on the existing prices, after seeing
the histories and the results of the serial comparison. All large jobs
are projections. To verify from the project root, run

```sh
python3 -B -m journal.lookahead.check
```

The script reads three cost tables and the paired rates from
`output/journal/evidence.zip`, plus `journal/longer/results.json`.
Use `--write` to regenerate [results.json](results.json).

## Two jobs, the same state

P is already installed. It has made the first choice. There are 50,000
extra resident batches to read now and another 100,000 later. The decision
is whether to start making circuit 1 now or leave P in place. Both jobs
use the same program, reader, choices, present demand and total demand.
Each later batch has 32 drawings. Changing its gap changes the rules used.

| Extra batches by gap | Unique cheapest path | Action now | Least loss for the opposite action |
|---|---|---|---:|
| 50,000 / 100,000 / 0 | PP2P | Keep P | 1.688740180 s |
| 50,000 / 0 / 100,000 | P1P3 | Build 1 | 1.198700060 s |

These are minima over both readers and all five timing blocks. Each losing
action gets its cheapest possible continuation. The runner-up need not
take the opposite action. PP22, for instance, is just 9.605 ms behind
PP2P in the first Optical block. The results hold within the 13 paths
starting on P and when all 34 paths may start on either prepared device.
The common startup charges cancel when comparing continuations from P.

Why keep P when it is slower on the immediate batch? While circuit 2 is
being made, circuit 1 must compute the missing rule in software. P can
change its setting. In Optical block 1, PP2P can serve 11,550 extra
batches during that transition while P12P can serve only 5,250 on the
old device under the optimal split. If the demand comes a gap later,
P1P3 has a chance to reload P before building 3.

## The overlap model

The program still runs its ordinary batch and the next search on the
scheduled device. At each gap it commits to at most one change. A new
file is made only after its rules have been selected. The host can spend
the whole production interval B working while the previous device serves
extra demand under the new rules. There is no coordination charge for this
service. The transfer and initial load block execution. A return to P
reuses its file and incurs the transfer and launch. We retain the primary
25 MHz clock, 10 MB/s transfer rate, firmware and launch ticks.

Let u and v be the nanoseconds per extra resident batch on the old and
new devices. Given n extra batches and m handled on the previous device,
add `max(0, m*u - B) + (n-m)*v` to the bill that already includes B.
Minimize over integer m from 0 to n. Below B/u the cost decreases. Above
it the slope is u-v. This leaves the two neighboring integers clipped to
the permitted range, or all n if the old device is faster. The checker
compares this rule with direct enumeration on 15,680 small inputs.

## What can be proved

Let Y be the total remaining after the immediate 50,000. A single pair
of allocations forcing opposite immediate actions in all ten tables
exists exactly when **Y is at least 51,199** in the primary overlap model.

* Put all Y in gap 2. Once the optimal count on the old reader stops
  increasing, every price is affine in Y. This holds by 13,167.
  PP2P has minimal slope, and
  solving its 33 inequalities in each table gives strict wins from
  51,199 onward. In B5 it loses to P1PP by 32,760 ns at 51,198 and
  wins by 15,640 ns at 51,199.
* Put all Y in gap 3 instead. The corresponding bound is 41,848 for
  saturation. P1P3 wins strictly from 42,707 onward.
* For any smaller total than 51,199, B5 forces circuit 1 even if the two
  later counts independently range from 0 through 51,198. For each of
  the 18 paths without that action, the checker finds one of P1PP and
  P1P3 cheaper throughout this square. It checks all rectangle corners
  after splitting at the integers on either side of each production
  boundary for both paths. The differences are affine between them.

There is also a fixed shift that works as jobs grow. Keep gap 1 at 50,000.
Let y count gap 2 extras and z count gap 3 extras. Whenever z is at least
368,430, each table has a single switch from P1P3 to PP23 as y rises.
The checker verifies all competitors through the last overlap boundary,
both sides of the switch and all subsequent slopes. The ten switches
range from 215,350 through 377,151. Comparing `(y,z)=(215349,Z+161802)`
with `(377151,Z)` therefore forces opposite actions for every Z at least
368,430. The 161,802 shift is the smallest common one in this region.
These exact integers depend on the recorded prices.

## What survives, and what breaks

For the two 100,000 examples, replacing the base costs by the longer
binary's measured ticks preserves both winners. Changing just the
later rates using each of twelve matched batches preserves both
in all 120 paired substitutions. These share the histories and prices.

The same winners hold with either binary for every independent choice
of each build price between 95% of its measured minimum and 105% of its
measured maximum. The minimum opposite-action losses remain above 1.482
and 1.144 seconds respectively. To see why the continuous range can be
checked, write B = ku+r, with 0 <= r < u. When n covers the build and
u >= v, production plus service costs

```
n*v + B*(1-v/u) + min(r*v/u, (u-r)*(1-v/u)).
```

The last term is between zero and v*(1-v/u). For each rival the checker
minimizes the affine difference over the price ranges and subtracts the
winner's rounding allowance. It charges all of B when n is zero.
The checker also tests 2,000 perturbed combinations on the longer binary.

The decision **depends on the switching rule**. In serial execution PPPP
wins both examples. If the old circuit may temporarily reload cached P
for service during another build, P12P and P1P3 win. Both begin building
1. This remains true charging a full extra file transfer and 8,193 RAM
load ticks for that option. The temporary service model leaves out
additional programming, state movement and coordination. These controls
alter the model. No physical board, overlapping run or long stream was
measured. The calculation does not establish cumulative self-improvement.
