# How much can we give away and still lose?

24 December 2026 UTC. These are retrospective stress tests on two
earlier studies. In both we let the rebuilt machine skip costs it would
have to pay in practice. If a feasible fixed machine still finishes
sooner, the best fixed machine can do at least as well. The argument
requires the same completed work. It says nothing about the best
possible new algorithm, other tasks or other hardware.

## Handwriting · Give away everything except the search

Start with both machines ready and the [integrated program](../journal/device/README.md)
in hand. The machine reads a batch and then chooses a new rule, four
times. Compare the same responses, even the mistakes. The original
recognition test failed. The following timing comparison would still
reject the claim if we waived that requirement.

For each round record the fastest observed rule search on any wired
machine and on the programmable machine. A search starts with the
last service marker and ends with emission of the next choice. We
let the challenger pick either device anew each round. We also let it
use the fastest individual measurements even when the launches cannot
be stitched together. It pays nothing for reading, booting, moving data,
installing settings, building or checking circuits. Give the fixed
programmable machine its **slowest** complete uninterrupted launch
including all four searches, the readings, memory load and exit.

| Drawing set and lessons | Fixed ticks charged | Minimum loss with at least one wired round | With at least two |
|---|---:|---:|---:|
| Optical | 1,210,957 | 394,437 | 1,103,867 |
| Pen, Optical lessons | 1,210,959 | 394,435 | 1,103,865 |
| Semeion | 1,195,551 | 407,726 | 1,132,051 |
| Pen, Semeion lessons | 1,195,672 | 407,605 | 1,131,930 |
| Blank control | 1,306,577 | 365,962 | 1,060,316 |

Here is how to reproduce the second row. The four fastest programmable
searches cost 256,915, 258,905, 255,648 and 243,848 ticks. Replacing
the last by 833,926 gives the smallest penalty for using any wiring.
The sum becomes 1,605,394. Subtract 1,210,959 to obtain 394,435.

In general let p and w denote the four programmable and wired minima.
All four differences w−p are positive in every case. To lower-bound
any plan using wiring in at least k rounds, add the k smallest
differences to the sum of p. The checker compares this rule with
all 16 device patterns. Every actual mixed schedule in the 34-plan
study costs at least as much search time as its relaxed pattern.
The comparison covers the measured one to three repetitions in memory,
one repetition in round zero. A resident programmable path exists for
each tested count. It excludes extra service batches, other programs
and other startup agreements. The fixed tick count is a deliberately
unfavorable upper bound for the fixed machine at these counts.

A common clock of 25 MHz gives the table. As a separate sensitivity test,
give the fixed machine the lowest programmable internal clock estimate
(53.539 MHz), but give its challenger the highest programmable estimate
(56.010 MHz) and the fastest estimate of **any** wired layout (76.301 MHz).
Even this combination leaves a projected lead of at least 1.469697 ms.
With those two programmable clocks held fixed, beating that comparator
in even one case would require at least 88,058,936 Hz on the wired
portion. We solved for the smallest whole frequency giving a strict
win in any of 15 patterns across five cases. The blank control sets
this permissive threshold. Actual clocks and board timing are unknown.

## Changing connections · Give away the search itself

The [graph experiment](../rewire/README.md) starts each side on the same
programmable machine. Five histories finished. History 2 ran three jobs
and stopped after the third build, without a fourth job. We keep that
failure. In all 17 later searches, one tick saved per two-step operation
explains all 1,144 search ticks saved. Setup saved 2,588 ticks per
transition and service saved 128. These distinct savings cannot all be
credited to searching for the next circuit.

Across every recorded history, including its prefixes, the fixed
machine uses at most 79,159 ticks after common startup. At 25 MHz this
is **3.16636 ms**. Now grant the challenger instantaneous execution of
every job, free preparation and no restart delay. If it changes its
circuit even once using a full image, the smallest of the 54 new
routed images contains 164,567 bytes. At the study's assumed 10 million
bytes per second, transferring just that image takes **16.4567 ms**.
The loss is at least **13.29034 ms**. Even with these gifts a win needs
at least 51,973,560 bytes per second. The threshold is necessary only.

Now give away the transfer instead, still granting free execution.
The cheapest construction among all 18 designs and three possible
single placements per design costs at least 3.627034162 seconds by
the recorded host times. We charge generation, proof and the fault
check, synthesis, one route and its packing. We round each command
down to whole nanoseconds. Even that price must fall below 0.08730%
of its recorded value for a win under this comparison. This is a
calculation from past measurements, with no bound on future build
times. The original one-route sensitivity selected seed 7. Here each
candidate uses its cheapest seed and we allow the smallest image to
come from a different design.

These bounds assume the original serial job, one device and full
replacement on the timed path. They exclude preloaded alternatives,
partial updates, extra jobs, overlapping production and repeated use
on a longer workload. The [original schedule](../rewire/PROTOCOL.md)
charges both preparation and transfer. Either charge alone suffices
here. Common startup cancels and the fixed machine performs no later
build. Additional costs exclusive to the fixed side could change the
comparison.

## Reproduce and challenge

Run from the repository root with Python 3.10 or later.

```sh
python3 -B -m compound.others
python3 -B -m unittest discover -s tests -p test_compound_others.py -v
```

The [checker](others.py) pins the archives and two published clock
tables by digest. It recomputes the handwriting intervals from literal
markers in all 390 compressed launches and compares them with launch
receipts and the [timing table](../journal/device/results.json).
It reruns the original graph verifier on archived traces for both
devices, checks the actual image files, reads build events, and
compares [all output rows](others.json). The negative tests alter one
marker duration, force a tie in the mixed comparison, and separately
break the construction and transfer inequalities. For complete prior
audits use `make journal-audit` and `make rewire-all`. These comparisons
add no new simulated or physical trials.
