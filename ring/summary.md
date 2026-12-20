# Study map

The unit of analysis is one generated lineage. Configure `ring/protocol/confirm.json` only for a new study with a separate lock. The study in this repository is bound to [4811cbc](https://github.com/CheickDiakite-yikes/recursive-hardware/commit/4811cbc). The original three-instruction benchmark remains a separate development report.

| Question | Method | Source |
|---|---|---|
| Does the guest perform the fit? | Interleaved arithmetic and 256 screened candidate curves, timed before setup | [C solver](packed/search.c), [compiler](compiler.py) |
| Can we trust the hardware? | Arbitrary operands and decoder, reference at retirement, bounded legal program | [specification](packed/spec.v), [monitor template](design/sim.cpp), [integration](formal/trace.v) |
| Are both arms equally informed? | Same VerilatedSave checkpoint, same firmware and memory. Only a mode changes | [fork](packed/study.py), [operator generation](packed/backend.py) |
| Can we trust the objective? | Independent full-domain enumeration, checks on every bound | [online](rules/oracle.py), [offline C](results/reference.c), [audit](results/audit.py) |
| Is there a fixed competitor? | Programmable eight-bit immediate, identical replay followed by all-candidate mapping | [generator](rules/logic.py) |
| Do we learn the teacher? | Delayed endpoints may conceal different rules | [finite checks](theory/RESULTS.md) |
| What changes under extra latency? | Vary PCPI wait, compare every logged timestamp | [diagnostic plan](protocol/latency.md) |
| Is the redesign worthwhile? | Separate guest, build and host costs plus explicit break-even assumptions | [metrics](results/metrics.md) |

### Research log and boundaries

The host has a compiler and formal engines. The guest has the bounded operator grammar, prior emissions and a new target. The programmed family is the work of the experimenter. Hardware selection amounts to fitting a truth table, not unrestricted synthesis of an ISA. Future tasks are constructed to reuse earlier fitted rules. The automatic procedure never selects the study's metric, qualifications, task stream or software competitors.

The development runs changed packing, screening, timing boundaries and bootstrap horizon. They also revealed that a specialized multi-rule core may cost **more** logic than a universal implementation. The study keeps the common hardware limit. See [session notes](STATUS.md), [development plan](protocol/continuation.md) and [test protocol](protocol/confirmatory.md). An unknown proof, missing hash or failed tool does not count as a pass.
