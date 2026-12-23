# Status · 23 December 2026 UTC

[Full 36-page paper](output/pdf/successor-full.pdf) · [Edition guide and audit](flagship/EDITION.md) · [Focused study](output/pdf/when.pdf) · [Manifest](MANIFEST.md) · [Storage](STORAGE.md)

**What we found.** The processor used an earlier invention to find
its next one sooner. In 96 paired searches it met 84 deadlines versus
82 in software. The fixed programmable rival met 88. Repeated gains
did not establish compounding after setup costs. Handwriting accuracy
failed the acceptance test.

At fixed current and total demand, moving a later delivery can change
whether to build now. This result holds for one change per gap, 5–32 s
build prices and 99.5–100% overlap, even with equal prices. A paid
temporary return to the programmable machine removes the conflict
at recorded prices and full overlap. See pages 19–21 and the
[price controls](journal/MECHANISM.md).

The [separate printing proof](bridge/HARD.md) gives a 1,440-place
example with a loss of at least 391 presses before the only saving
of one. The proof concerns one-at-a-time changes with no extra room.
Run `python3 -B -m flagship.certificate` to check both weighted examples.

**Reproduced.** A clean export of `131c08b` without local runs passed
`make successor` (23.945 s), `make successor-paper REPORT_PY=python3`
(2.595 s with ReportLab 4.4.10) and `make journal-audit` (118.679 s).
The full PDF matched byte for byte. Peak child memory was 367,656,960 bytes.
We checked links and margins with `python3 -B -m flagship.navigation`
in the full checkout. `. tools/env.sh && make test` passed 290 tests in
43.648 s. The two earlier PDFs remain available.

**Run next** `make storage` before a large job. Use `make successor`
for the offline evidence check. Older raw re-exports may need selective
restoration. The next physical test needs a controller that can serve
batches during a build. Measure the cost of returning to the programmable
processor, including state movement. No board test, outside replication,
human reader study, peer review or journal submission has taken place.
