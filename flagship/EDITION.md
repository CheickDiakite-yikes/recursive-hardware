# Archive of the 36-page edition

The [40-page edition](https://github.com/CheickDiakite-yikes/recursive-hardware/blob/42799aeaee262de4bbf2f5658ff62eede5764549/output/pdf/successor-full.pdf) adds a switching proof and a stronger bound on the printing problem. See its [review and page map](REVIEW40.md). The page numbers and checksum below describe the earlier edition.

[Read the 36-page synthesis](https://github.com/CheickDiakite-yikes/recursive-hardware/blob/ae4242f2d23267cb949b35dce17b36647318d6a9/output/pdf/successor-full.pdf) · [Reproduce it](README.md) · [Claim ledger](../paper/claims.csv)

**23 December 2026 UTC.** A simulated processor found a shortcut and used it
to look for the next one. That helped it finish two more searches in time.
The programmable rival finished four more than that. A speedup was real.
Whether anyone should pay to build it was a second question.

The [original 28 pages](../output/pdf/successor.pdf) and the
[13-page scheduling paper](../output/pdf/when.pdf) remain available.
The shorter paper isolates one systems question for specialist review.
This edition follows the whole investigation, including the failed
accuracy tests and the separate mathematics. It is a research report.
No journal has received or reviewed it.

## Where the earlier pages went

| Earlier pages | Full edition | What the reader can check |
|---|---|---|
| 1–2 | 1–2 | The example race, main result and limits |
| New | 3 | Which work ran on the simulated processor, which ran on the Mac and how to try one step by hand |
| 3–7 | 4–8 | Timing, failures, rival hardware, alternative explanations and stalled searches |
| 8–10 | 9–11 | Why handwriting, how an eight became a one and how many other drawings changed |
| 11–15 | 12–16 | Eight schedules for a required final circuit, alternatives and the unequal software comparison |
| New | 17–21 | A different finish line, 34 schedules, build prices, forecasts and a counterexample to the need for a forecast |
| 16–17 | 22–23 | When a shortage of places can force a temporary loss |
| New | 24 | An explicit order with 2,080 distinct words and 1,440 places |
| 18–21 | 25–28 | Spare places, external circuit data, decisions over time and what would change the conclusion |
| New | 29 | Which conclusions survive a new deadline, an extra charge or different copy counts |
| 22–28 | 30–36 | Methods, the adverse comparisons, sources, all 14 original reports and the reproduction guide |

## What a skeptical reader should challenge

**Did the shortcut make the next invention better?** The main comparison
measures time to a qualifying answer. Both paths eventually chose the same
answer for the example on the cover. The [different leaders](../journal/deadline/README.md)
at 300,000 ticks in the second handwriting search had different practice
scores. We have no test-set comparison of those provisional leaders.
The programmable rival finished earlier. The 88 successes by the deadline
and the 88 sequences passing all three checks share only 85 starting rules.

**What counts as a win?** The handwriting trials failed the accuracy
requirement. The 128 new Pen Digits paths have no answers in our experiment.
Each timing comparison holds predictions fixed. The long queues reuse
batches already in memory. They do not represent millions of new writers.
The [earlier comparison](../edgepulse/README.md) requires delivery of a
final circuit. The [later one](../journal/PLAN.md) can end at the fourth
decision. The numbers on pages 10 and 18 come from different programs.

**Could a compiler change the recommendation?** In one set of build
times, removing 180 ticks per batch from the programmable reader flips
the lesson-two choice. See the [sensitivity calculation](../journal/layout.md).
The expensive third build reflects the selected designs and tools. The
[equal-price example](../journal/MECHANISM.md) needs a different explanation.
The old processor has to cover new work while the Mac prepares a replacement.
Giving it a paid return to programmable operation during a build removes
the conflict at the measured prices. Nobody demonstrated that controller
on a board. Both the assumed 99.5–100% overlap and the price range were
chosen after seeing the timings.

**Does page 24 describe a possible order?** Gemini caught an omission in
the first draft. With only the 1,440 network words the starting box would
already print each copy in one press. The actual proof and calculation
include another 640 words, each ordered 400 times. The new page includes
them. A [regression test](../tests/test_flagship_certificate.py) removes
those words and requires rejection. The arithmetic gives 768,000 presses
saved against 767,999 lost. The peak loss is at least 391 on a path of
single replacements with no extra slot. The path need not attain that bound.

In the [earlier existence argument](../bridge/PROOF.md), buying the stamp
with the largest immediate saving need not produce the prescribed starting
box. A marker pair away from the discounted incidence saves 48 presses
initially, against at most 36 for a whole word. In the
[stronger construction](../bridge/HARD.md), a whole word always beats every
shared candidate at each greedy step. The [second checker](certificate.py)
rebuilds the two weighted orders, tests 5,600 local comparisons per version,
counts walks using integers and checks the bounds. It is an independent
calculation within this project. The proof still requires the analytic
argument about all paths.

Discounting one copy on every line instead gives a different order. The
optimum saves 480 presses. Any improvement still requires a loss of at
least 145. For the growing family, let a box hold k entries, allow q extra
entries during changes, and install at most m new entries per step. To
avoid a loss the proof requires
`1200q ≥ (7/10) max(0, k/9 − m + 1)`. This necessary condition says
nothing about how often a real processor will get stuck. In the 8,416
primary cases drawn from public circuit data we saw zero such obstacles.
The 16 came from regrouping the tables in larger blocks in three designs.

## Release checks and remaining uncertainty

Codex reviewers challenged the exposition and mathematics. Gemini Neon
Extra High in Antigravity reviewed the draft synthesis, the proof note
and the scheduling argument. The [earlier reading review](READER_REVIEW.md)
and [focused review](../journal/REVIEW.md) refer to those versions.
Automated criticism cannot establish that a new reader followed the argument.

From a clean export, run `make successor`, `make successor-paper REPORT_PY=python3`
and `make journal-audit`. In a full Git checkout also run
`python3 -B -m flagship.navigation` and `. tools/env.sh && make test`.
See [dependencies](README.md). The PDF test challenges each selected phrase
by removing it from extracted text. The link check resolves pinned paths
against local Git objects. These tests cannot check whether outside sites
will stay available or whether a conclusion is warranted.

For a human comprehension check, give readers the paper without a briefing.
Ask what the Mac built, how the race ended, why the eight changed, when
waiting helped and which result came from the printer alone. Record
their answers before explaining anything. No human reading trial, independent
replication or physical deployment has taken place.

## Reproduction record

We exported commit [131c08b](https://github.com/CheickDiakite-yikes/recursive-hardware/commit/131c08b08bb79d31ee3b713f2b737050a6ff8187)
with `git archive`. The temporary directory initially contained neither
`runs/` nor `.git/`. All three commands passed, in sequence, on an M4 Pro
with 24 GiB running macOS 26.7.4. Python 3.14.6 ran the checks. Python
3.12.16 and ReportLab 4.4.10 drew the paper.

| Command | Elapsed on this machine | What passed |
|---|---:|---|
| `make successor` | 23.945 s | Evidence, schedules, figures and PDF contents |
| `make successor-paper REPORT_PY=python3` | 2.595 s | Byte-identical PDF with the ReportLab interpreter selected |
| `make journal-audit` | 118.679 s | Saved timing records, changed programs, failures and deadline tests |

Peak child memory reported by the operating system was 367,656,960 bytes.
These are costs of checking saved results. They do not measure the time
to run the experiments from scratch. We inspected all 36 rendered pages
and checked 287 text assertions, 36 bookmarks, 166 internal links, 116
web links and the margins. The 76 distinct pinned Git targets were
present in the full checkout. The project suite passed all 290 tests in
43.648 seconds in that checkout after moving the archived work off disk.

SHA-256 of `output/pdf/successor-full.pdf` is
`f286c06459a508b6fb02fc3aea3999b7c7c2d7e10fc83c3cf8e518abaa11637e`.
