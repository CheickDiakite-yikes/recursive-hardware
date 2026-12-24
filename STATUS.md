# Status · 24 December 2026 UTC

[Full paper, 44 pages](output/pdf/successor-full.pdf) · [Audit](flagship/REVIEW44.md) · [All 14 studies](flagship/STUDIES.md) · [Deliveries](flagship/delivery.html) · [Two delays](flagship/pause.html) · [Commands](MANIFEST.md) · [Storage](STORAGE.md)

**What we found.** With its earlier invention the simulated processor
met 84 deadlines in 96 searches. Without it the same processor met 82.
The programmable rival met 88. The handwriting rules failed our accuracy
test. We found no compounding advantage after redesign costs.

**[New result](output/pdf/compound.pdf).** The fixed processor beat both
inherited shortcuts in all 384 original and new searches in the follow-up.
A compiler control erased all 26 positive interactions on the first 192.
On 192 more searches a rule-use count predicted the interaction at all
49,344 decision points within those jobs. None of these last 192 solutions
met the accuracy requirement. See the [full audit](compound/README.md)
and [commands](compound/REPLAY.md). Run `make compound`, then
`. tools/env.sh && make compound-proof`. All 342 repository tests passed.

**Earlier work.** We ran 216 new simulations on 1,152 drawings.
For one fixed job the best first action changed twice as we allowed
zero, one and two temporary returns. All 120 related comparisons agreed
at the recorded prices. A cap on all circuit changes removed the second
reversal. Alternative prices broke the pattern. See the [plan and failures](journal/windows/README.md).

**One practical consequence.** With 50,000 batches now and both returns,
a 5% pause or a 200 ms charge per change individually leave building
ahead. Together they can make waiting win by 31.04 ms. This is an
[exact calculation in a model](journal/windows/JOINT.md). We have yet
to measure either delay on a device.

**Separate result.** Two 1,440-slot printing examples force losses of
at least 1,115 and 900 presses before any saving. Both require single
trades and no spare space. [Proof](bridge/CUT_BOUND.md).

**Reproduction.** On an M4 Pro, 24 GiB, macOS 26.7.4, we ran
`. tools/env.sh && make test` (322 passed at the earlier release) and
`python3 -B tools/replay_reports.py tmp/review41/rebuilt --only successor-full --rebuild-full`
with REPORT_PY set to Python 3.12.16 and ReportLab 4.4.10.
[The clean export](flagship/replay-44.json) reproduced the final paper
byte for byte. The [first export](flagship/replay-44-first.json)
also checked the integrated study. The 14 earlier PDFs are unchanged.

**Run next** `make storage` before a large job and `make successor windows-traces`
to check the paper offline. The next hardware test needs a controller
that measures reading pauses and every switch through the first correct
output with live state. No board run, outside replication, human reader
study, peer review or journal submission has taken place.
