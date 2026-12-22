# Status · 22 December 2026 UTC

[The seventh stamp](output/pdf/seven.pdf) · [Interactive replay](seven/seven.html) · [Proof](seven/PROOF.md) · [Critical review](seven/REVIEW.md) · [Manifest](MANIFEST.md)

**Seven is the first failure of one spare.** Start with whole four-letter words. One extra live slot suffices for any no-worse destination changing at most six entries. With seven changes, two can be necessary and always suffice. Moves allow an atomic swap. The seven-entry job goes from 2,082 to 2,081. Its minimum peaks with zero, one and two spares are 2,227, 2,083 and 2,082. [Coverage thresholds](seven/COVERAGE.md) depend on repeated overlaps.

[The sensitivity prediction failed](seven/SENSITIVITY.md). Of 46 single-copy changes, 23 eliminated any improvement. One spare worked in all 23 remaining jobs. The proof establishes a worst case. Its frequency on deployed workloads is unknown.

The [earlier circuit study](bridge/README.md) had 37 updates after raw storage was allowed. All fit with a spare. Sending the steps took 192,054 simulated ticks against 61,527 for direct installation. The [processor study](rewire/README.md) lost 26.52 seconds per full history under the modeled bill. No net compounding or physical-board result.

Ran both starter checks, `python3 -B -m unittest discover -s tests -v`, `make seven seven-coverage seven-sensitivity bridge-audit`, `make seven-test`, `make seven-rebuild seven-extra TAG=final`, `make seven-demo` and `make seven-paper REPORT_PY=python3`. [Dictionary rebuild](seven/receipts/events.jsonl) and [expanded clean export](seven/receipts/final/events.jsonl). The latter passed 108 tests, matched the PDF and HTML byte for byte, and regenerated the dictionary proof in 147.6 s. The final `make seven-audit` took 8.1 s. This is same-host verification. No human peer review or venue submission.

**Resume with `make seven-audit`** for the complete offline checks. The single-occurrence coverage subclass has no settled first failure here. Three exploratory solver queries timed out. The next engineering comparison still needs a live writer under a matching bit budget.
