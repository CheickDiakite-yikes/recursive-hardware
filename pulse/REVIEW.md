# Skeptical review · Pulse

**What did the machine invent?** It chose which input rows to keep from
a grammar we supplied. It ran the search on a simulated PicoRV32, using
its current mask to compute distances in the search for the next mask.
The host fit the templates, compiled the emitted designs, proved the
operator contract and did the placement and routing. The exact input
selection came from a separate mathematical argument. We found no need
to let the machine redesign its processor to get that benefit.

## How the evidence changed

**Before scoring.** [c577bbc](https://github.com/CheickDiakite-yikes/recursive-hardware/commit/c577bbc)
records the Optical Digits design, quality rules, split and resource caps.
The warm search, static rebuilding and fixed rival were primary engineering
questions. The pixel theorem, sparse variants, compressor test and
multiple-window path problem are exploratory. We kept the primary
measurements unchanged. The public test results were visible before
the later changes.

**Could an advantage come entirely from serving predictions?** Yes.
Gemini Neon Extra High challenged a weak recount, the lack of a
generic-count control and work on already removed rows. A subagent
implemented five [active-row variants](SPARSE.md). With the split scaled
version, selected minus software saves 304,068 cycles in inference, loses
1,815 during design and loses 965 elsewhere. The net is a 301,288-cycle
saving while the design itself gets slower. All trials ran. This is an
observed reversal in one implementation.

**What is the fair comparison?** Give the software search all the same
hardware for service and installation. [3292d6b](https://github.com/CheickDiakite-yikes/recursive-hardware/commit/3292d6b)
specifies the follow-up. In each binary all five arms fork a single saved
state. After service, arm 0 calls the current count instruction, 1 sums
active byte counts, 2 masks in software and calls the generic instruction,
3 uses arm 0 for two searches then arm 1 for two, and 4 repeats 1.
Every arm does the same 60,905 non-search cycles on Optical and 60,918
on Semeion. Any remaining difference within a binary is in the design
region including its selector.

| Input and firmware | Always masked | Always software | Always generic | Switch after two |
|---|---:|---:|---:|---:|
| Optical, scaled | 2,093,606 | 2,091,783 | 2,233,126 | 2,046,507 |
| Optical, small | 2,060,131 | 2,168,931 | 2,314,851 | 2,099,823 |
| Semeion, scaled | 2,092,974 | 2,091,149 | 2,232,494 | 2,045,875 |
| Semeion, small | 2,059,497 | 2,168,297 | 2,314,217 | 2,099,189 |

Post-fork cycles in [matched.json](matched.json) and [transfer.json](transfer.json).
Add 8,227 to each for image load and boot. The sham matches the software
log exactly. The first program has separate hot loops and occupies
10,816 bytes. The second shares the loop and uses 7,160 bytes. Both
fit the same 32 KiB memory. The switch was chosen after earlier timing
measurements. It runs a predetermined rule. No learned optimizer is
established.

**Did the schedule transfer?** We selected scaled 3 and small 0 on Optical
and committed [a062d23](https://github.com/CheickDiakite-yikes/recursive-hardware/commit/a062d23)
before downloading [Semeion](data/SEMEION.md). The two programs were
unchanged. They chose entirely different row deletions on the new data.
The first won by 13,622 cycles even against the best observed constant
method with hindsight. That comparison crosses binaries. In the small
binary, switching instead **lost** 39,692 cycles. Gemini asked us to
put this reversal directly in the paper. Neither binary needs a change
of hardware. There is no claim of beating the best possible one-shot
design or repaying the research cost.

**Could almost the same gain arise with no useful information?** At
Gemini's suggestion we used three cases of pseudorandom words and labels.
We also tried all zeroes. The same calibrated programs saved 13,624
cycles on each. With zeroes the switch retired 2,037 *more* instructions.
A simple explanation is the price of executing particular operations
at fixed loop widths on this processor. These controls show that the
timing gap can occur without signal. They do not prove a constant delta
on every possible input. [Generator](noise.py) · [Results](noise.json)

**Was the previous dip a necessary price of learning?** No. On the pooled
design set, twelve of 24 paths to the best four-row destination never
fall below the lower endpoint. One other destination forces two extra
errors in a particular joint test. The real mask writer can bypass that
conflict with one write. [All paths and the synthetic failure](TRAPS.md).
The earlier stamp theorem applies to a different update constraint.

**Does the proof cover neural networks or all classifiers?** It concerns
unit-distance binary templates with fixed tie priority, distinct output
indices and a fixed subset of original positions. Gemini gave the
duplicate-label objection in [the proof](SUPPORT.md). An independent
checker validates the four elaborated designs, including register and
tie wiring. This does not prove post-route equivalence, a silicon clock,
energy use, best accuracy or minimum physical area.

## Faults, repairs and remaining limits

* The initial checker accepted 13 invalid synthetic cases. These included
  an impossible clock gap, invalid word width, early result and incorrect
  physical parent. [2172ede](https://github.com/CheickDiakite-yikes/recursive-hardware/commit/2172ede)
  tightened the checks. The original raw traces still pass. The repaired
  code also rejects seven mutations of a real trace during each replay.
  A fresh build reproduces the original logs exactly.
* The original firmware scores discarded lanes even when a subtraction
  there wraps as an unsigned integer. It excludes them from emission and
  selection. The oracle checks each eligible score. Timing includes that
  wasted work. Sparse firmware skips those lanes. A probe that expects
  an active byte to have eight bits is valid only for whole-row search.
  The 35-bit mask is used for inference, which exits before pruning.
  Mixing those two modes would require a different search grammar and
  a different readback check. A sparse-input guard rejects partial rows.
* The solver found a torn-write witness. Icarus reproduced a count of
  32 instead of 31. Each static mutant lost the carry at 64. We proved
  the extension count and, for the writable version, a one-step
  transition from arbitrary state. The full CPU is exercised by monitored
  runs. It has no new unbounded system proof here.
* One collection attempt stopped on an absolute tool path in a clean
  checkout. We normalized the resolved dependency prefix and repeated
  the export. The first null-control analysis missed a verifier import.
  It stopped after simulation. We corrected the import and reran the
  stage in a new attempt. A draft PDF interchanged Semeion exact and
  one-shot counts because the two files order columns differently. We
  corrected the mapping by name and added an independent rendered-row
  check with a deliberate fault.
* Codex wrote and ran this work. Subagents independently built the data,
  hardware, oracle and checks. Gemini reviewed the protocol, software,
  proof, transfer and paper through Antigravity. The local runs supply
  the measurements. No human peer review, board test, paid compute
  experiment or venue submission is claimed.

**The remaining test.** A strong case for physical redesign would need
a new useful operation outside the programmable processor's capabilities,
fresh independent histories and a measured implementation schedule that
beats that processor and native execution. These two datasets instead
provide a concrete use for the compiler and a falsification of one proposed
signature of recursive improvement.
