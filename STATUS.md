# Status · 21 December 2026 UTC

**Current finding.** The fourth learned instruction incorporated the first. Joint planning on the original simulated processor cost 116,843 cycles including profiling versus 216,227 for staged installation and 219,999 for the same staged search without activation. Both final implementations took 42,962 fixed-work cycles. The fourth step was an exploratory extension. A [proof draft](frontier/LEMMA.md) and [tight bound](frontier/TIES.md) explain when a greedy rule maximizes removed instructions. Fixed profile, two-input chains and one charge per site are essential scope limits.

[Paper](output/pdf/frontier.pdf) · [Methods](frontier/README.md) · [Raw evidence](frontier/evidence.zip) · [Review](frontier/reviewer.md) · [Previous pilot](bootstrap/README.md) · [Earlier capacity study](research/drift-status.md)

**Executed.** `make frontier-audit`, `make frontier-live`, `make test` and a full public-clone restart via `make frontier-full TAG=clean`. All 50 tests passed. Ten Python census summaries, twelve C++ rows, 201 hardware and proof files and 24 placement summaries matched on the same Mac. [Commands and costs](frontier/reproduction.md) include the aborted attempts and timing boundaries. No external compute charges.

**Resume** with `make frontier-live`. The [next proposed test](frontier/reviewer.md#how-to-break-the-result-constructively) charges once per reusable definition. It has not run. No independent proof review, blind deadline study, physical deployment, general recursive advantage, compounding or venue submission.
