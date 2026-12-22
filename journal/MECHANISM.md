# What makes these two examples different?

Both experiments assume the simple and programmable processors are
already available. The first result depends on the price gap. The second
holds even if all three rebuilds cost exactly the same.

Run `python3 -B -m journal.mechanism` to check the [numbers](mechanism.json).
This is a follow-up analysis. We chose the round-number limits after
inspecting the measurements. The jobs are projections.

## Price the same burst in different gaps

Compare 250,000 extra batches during a stop for construction, or 17,000
with full concurrency, in either gap two or three. In the ten price
tables and both programs the unique least expensive paths are as follows.
Each paired comparison keeps all inputs except the indicated price fixed.

| Price assumption | Work in gap two | Work in gap three |
|---|---|---|
| As recorded | PP2P | PPPP |
| Give both files the lower price | PP2P | PPP3 |
| Give both files the higher price | PPPP | PPPP |

The third circuit would be current in gap three. Its file took much longer
to build. The [stage records](prices/results.json) show where time went.
Synthesis alone took a median 4.73 and 12.53 seconds for Optical circuits
2 and 3. For Semeion it took 3.72 and 23.62. The timed builds used seed 7.
Earlier designs with seeds 7, 19 and 41 also stayed below 10 seconds for
circuit 2 and above 15.5 for circuit 3. Those placements reuse earlier
synthesis work. The prices belong to these tools and designs. There is
no law that a later circuit must be more expensive.

## Hold the present queue fixed

The [two equal-volume jobs](lookahead/README.md) each have 50,000 batches
waiting now and 100,000 later. Here every intermediate production price
can vary independently between five and 32 seconds. Even a common price
is allowed. At least 99.5% of production time must be available for reading.
This is a sufficient region selected for illustration. It does not bound
possible prices or guarantee that much overlap on a device.

For a build lasting B in a busy gap, let u and v be the times per batch
before and after the change and a the fraction of B available for reading.
The continuous best split uses aB/u old batches. It is feasible here
because the queue covers the largest allowed build, and u exceeds v.
The elapsed cost is Nv + B(1 − av/u). Write the fractional part of the
old batch count as f. The two nearest integer splits add fv or
(1 − f)(u − v). The smaller of these penalties is between zero and
v(1 − v/u). Charge a full B in an empty gap. Sum the rounding allowance
over **every** busy build on the proposed winning path, and give competitors
free rounding.

The resulting lower bound on each rival's disadvantage is affine in any
one price or a when other variables are fixed. Its minimum over this box
occurs at a corner, by successively minimizing each variable. The checker
uses the common price vector for each pair. It tests every corner, two
readers, both binaries and every competitor. It also checks the exact
integer split against the bounds at full overlap. This proves strict wins
for PP2P on the earlier job and P1P3 on the later job in that box. Picking
the opposite action after the first choice costs more than 0.50 seconds
and 0.10 seconds respectively even if later decisions are optimal.

The result depends on allowing only one change per gap and the old device
serving during that build. A [paid temporary return](lookahead/check.py)
to the programmable processor removes the distinction on the measured
prices at full overlap. No controller for this was tested on hardware.
