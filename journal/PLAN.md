# When does it pay to build the next circuit?

22 December 2026 UTC. Local analysis plan on top of d993fe2. Exploratory
systems study. We know the previous results, including the failed accuracy
gates, the sign of the isolated service comparison and earlier setup times.
We have not seen the integrated timings. No new claim about recognition,
independent training histories, arrival forecasts, silicon or compounding.

**Question.** Can the previously faster reading routine repay early
specialization during the four-round job, and which work can repay it?
We expect the programmable processor to win at one resident batch per
round if the initial processor is available. Cold setup may reverse that.
If a fully current wired circuit still reads faster, enough intermediate
work could reverse the answer at a common clock. We do not know whether
that survives clock estimates specific to each design.

## Experiment and accounting

* Use the prospective device, build and input protocols in this directory.
  The new service test is unlabeled Pen-Based Digits replayed on both
  existing searches. Treat the two runs separately as fixed examples.
  Repeat the old service sets and blank control as diagnostics. Do not train
  on service inputs, retune the two readers or change acceptance thresholds.
* One machine, one serial critical path, offline schedule known in advance.
  At startup choose a programmable machine P or a wired machine 0.
  At each of three gaps continue, load P, or wire all rules chosen to date.
  Collapse identical consecutive choices. Pay for a launch after every
  switch. A cached P avoids a second build but must be transferred again.
  Test all resulting paths, including the eight wired-only paths. No partial
  reconfiguration, anticipation of an unknown rule, or parallel preparation.
* Primary price is a cold start at 25 MHz. Include the common firmware
  compile once, generate, prove, check faulty logic and traffic, synthesize,
  place, route and pack each distinct circuit once per path. Use five
  interleaved price blocks with seed 7. Charge each file transfer at
  10 decimal MB/s and each 32 KiB RAM load at 8,193 guest ticks (a separate
  one-word-per-tick interface). Include all launches, settings, checks,
  predictions, candidate evaluations, choices and shutdown. No simulated
  host runtime in this bill. Zero extra downtime, energy, queue, labor,
  per-request I/O or storage cost. Report unmeasured costs separately.
* First compare at the fourth decision, when the job needs predictions
  and choices only. Staying on P then requires no custom build. Also
  price delivery of the identical final wired circuit by adding its
  archived seed-7 build, transfer and memory load to **every** path.
  Never count that file as a benefit against a rival that need not ship it.
* Check 1, 2, 3 batches per gap by running full intervals, including a
  restart at any change. No extrapolation from markers alone. If successive
  differences disagree report the differences, bound both and avoid any
  claim of an exact constant slope. Charge one batch before the first
  decision throughout. Reject missing launches, inconsistent decisions,
  changed predictions, mismatched resources, or broken traces.
* Report every block. Summarize medians and observed ranges descriptively.
  No sampling intervals from repeated timings of one host. Test both
  starting devices already available, transfer at 1 and 100 MB/s and zero
  time, and routed clock estimates across placement seeds 7, 19 and 41.
  Use archived placements and prices for placement sensitivity if needed.
  Keep cost effects and clock effects separate.

## Endpoints

At one batch per gap, report the cheapest path, the programmable-only path,
the always-current wired path and the best path that makes any early wired
build. Compare their totals and separate startup from later work. For
uniform extra resident batches in gaps 1–3 and for each gap alone, compute
the lower envelope of projected totals. Report the first integer at which
any early build can match or beat **every** path without early builds,
or show why it cannot. Check the preceding integer, ties and the direction
of every asymptotic conclusion. Distinguish an offline lower bound from
a deployable policy. Treat old and blank timings as diagnostic comparisons
if their board prices were not repeated. Preserve disagreements, failed
runs and any departures here or in the corresponding study notes.

These are prices for delivering the specified work. A cheaper path that
makes identical decisions cannot repair the original accuracy failures.
This is distinct from the earlier saved-state deadline experiment. The
latter motivates the question and supplies no observations to these prices.
