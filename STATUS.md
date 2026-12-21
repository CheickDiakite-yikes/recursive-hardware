# Status · 21 December 2026 UTC

[One empty slot](output/pdf/one-slot.pdf) · [Offline replay](bridge/one-slot.html) · [Evidence](bridge/README.md) · [Skeptical review](bridge/REVIEW.md) · [Manifest](MANIFEST.md)

[Hand proof](bridge/STAGING.md). With four-letter words, one spare suffices to install any specified no-worse destination changing up to four whole entries from an all-whole start. Two solvers support the extension to five and six. [Large cases can require linear resources](bridge/HARD.md). The first size at which one spare fails is open.

The initial external test found zero barriers in 8,425 blocks. Larger windows produced 39. Raw storage removed two. The 37 remaining updates all fit their original bit ceilings with the spare. Replaying all updates cost 192,054 simulated ticks against 61,527 for direct installation. Host-planned reader tests. No recursive speedup. [Previous processor study](rewire/README.md) lost 26.52 seconds per complete history under its modeled bill.

Ran the starter checks and `make bridge-full`, `bridge-map`, `bridge-rtl`, `bridge-cec`, `bridge-readers`, `bridge-solvers` in a [fresh export](bridge/receipts/replay/events.jsonl). The [final check](bridge/receipts/book/events.jsonl) repeated the full analysis, passed 97 tests and ran `make bridge-lemma`, `bridge-audit`, `bridge-demo` and `bridge-paper` with identical [deliverable hashes](bridge/receipts/book/outputs.json). The three-entry proof correction has a regression test.

**Resume with `make bridge-full TAG=next1`** using a fresh tag. The next engineering test needs an actual live-update constraint and a writer with a matched memory budget. No physical execution, independent peer review, all-cost advantage or journal submission.
