# If we can choose when to build

Exploratory reanalysis, 22 December 2026 UTC. Fixed before combining
the schedules, after seeing the individual results, the four-build total,
the continuously running controls and the terminal comparison. This is
a design note, not a preregistration. The 14 prior reports share methods,
tasks and evidence. They cannot supply 14 independent replications.

## Question

Pulse II compared four builds with a different programmable processor
followed by one build. Could the starting processor itself wait? Could
some combination of early builds do better than either extreme? Keeping
the hardware family, executable and reset policy constant removes three
obvious differences. We expect waiting to win at the archived prices.
We leave the order of the best partial schedules open.

## Calculation

Take the two existing handwriting histories and the all-zero control
from edgepulse/evidence.zip, one window per launch, wired firmware,
mode 0. The starting circuit counts differences. At each of the first
three boundaries choose either to install the whole selected prefix or
to keep the last installed circuit. Software calculates any missing
terms. Always prepare the same final circuit and load its memory.
Enumerate all eight subsets, including none. A later build can include
patterns selected earlier without building those intermediate designs.

For each of ten feasible combinations of window and installed prefix,
verify the actual run, inputs, mask, selected pattern, output sequence,
timestamps and fit. Check that stitching preserves every prediction,
candidate score and choice in order. Reload the recorded input image
at **every** boundary, including when hardware stays in place. State
outside the selected mask does not persist between windows. A simulated
segment is measured. A stitched total is a reconstruction. The full
four-build schedule must recover the earlier totals. Any mismatch
invalidates the comparison. Record counterexamples.

Use the established 25 MHz serial model including boot, the final load
and measured full build costs at placement seed 7. Repeat at 19 and 41.
Warm starts omit the common initial build and firmware. Adding the same
cold start leaves these comparisons unchanged. Exclude transfer, energy,
queueing and model-development work. Compare timing of every shared
output too. Separately check whether the published programmable strategy
still leads on every output after charging both initial builds.

As a sensitivity test, replace the price of each **optional** build by
the same nonnegative hypothetical fee. Compute the exact lower envelope
of the eight affine total costs in processor ticks, including ties.
Do not change the recorded work, final cost, program, admission rules,
or quality gates. These comparisons leave out non-prefix substitutions,
asynchronous builds, continuous state and extra work between choices.
No policy frontier for other workloads or physical hardware follows.

### Additional sensitivity before looking at combined outcomes

Following the reviewer challenge, also test the footprint of all wired
prefixes at 2,300 cells, just below the later two-phase unit (2,303),
using existing layout reports. This cap is deliberately chosen after
seeing the areas and says nothing about the feasibility of other fixed
designs. Price full configuration transfers at 1, 10 and 100 MB/s.
In a separate extrapolation add n exact copies of each of the three
intermediate 32-drawing service intervals between markers 3 and 8.
Find the first integer n for which waiting until the end is no longer
strictly cheapest among the eight. Assume no other costs for copies.
This tests sensitivity to the length of use, not new workloads,
prolonged execution or the time to change a program. Repeating final
service alone is a different comparison.
