# Does changing the drawings change the lead?

Exploratory follow-up, 22 December 2026 UTC. We know the results of
[the original experiment](../device/PLAN.md). We fix this procedure
before measuring these extra batches. There is no statistical decision
or new model selection.

Follow [the existing selection rule](../inputs/README.md) after the
first 128 accepted grids. Take the next 384 in UCI test order and split
them into 12 disjoint consecutive batches of 32. Exclude all earlier
accepted grids and duplicates within this extension. Ignore answers.
Each batch serves both models in each of gaps 1, 2 and 3.

Keep the frozen [binary](../device/traces.zip) and processor identities.
For each batch, model and gap launch the one-round job, including its
usual design search, once on each of three processors. P writes the
current setting on the programmable chip. W has every selected layer
wired in. W0 has the initial circuit and supplies missing terms in
software. Each reads the same resident batch twice. Check every
checkpoint, duplicate run, operation, wait, prediction, training score
and decision as in the original study. Keep all 216 launches. No
substitutions for slow, failed or unexpected cases. Use one subprocess
at a time with the original time limits and at most 750 MiB of scratch.

For each model and gap, report all twelve start-to-start intervals in
ticks for each processor and the paired differences P minus W. Report
the observed minima and maxima alongside the original Pen Digits batch.
Check agreement with those original search scores and choices. This is
a sensitivity check on data already in memory. The differences exclude
the search, installation, loader, transfer, build and final deployment.
They say nothing about the cost of moving a stream, independent writers,
accuracy, long-run speed, or which system wins over its full lifetime.
