# Is this paper ready to share?

**22 December 2026 · Review of all 28 pages**

[Read the revised report](../output/pdf/successor.pdf) · [Inspect the earlier edition](https://github.com/CheickDiakite-yikes/recursive-hardware/blob/eda75309b749f28330665492b5db9f1c76fb6bcd/output/pdf/successor.pdf) · [Compare the reading programs](matched/README.md)

**I would share the revision as an interim technical report. I would hold a journal submission.** The most useful finding is that a circuit can speed up the search for another circuit even when a machine with fixed wiring finishes the job sooner. The most important correction is that the program doing the work can reverse which machine looks faster. The new result changes the interpretation of the handwriting experiment.

A reader should come away with a practical question. If both plans deliver the same final machine, how much work can an early upgrade do **before the next change**? Work that comes later takes the same time on either machine. Whether the early upgrade pays depends on what the machine does during its brief life and what else the engineer could do with that time.

## What the reviewers actually saw

Gemini Neon Extra High in Antigravity and three Codex agents each read the 28-page text of the earlier PDF. The agents separately checked the science, the exposition and the handwriting evidence. Gemini read the text extracted from all 28 pages again after revision, including the new test. Two returning agents read the revision. A fourth Codex agent, without the conversation or project history, read a later PDF and inspected the figures on pages 8, 15 and 24. The authoring agent inspected the rendered pages and made a final round of edits. Gemini assessed extracted text, so it supplied no visual sign-off.

The reviewers challenged the common assumption that the chip determined which reader was faster. We ran the new diagnostic in response. Gemini recommended withdrawing any general claim that early builds cannot win. We agree. The inequality on page 25 still holds for the recorded costs and the **original** programs. It has no force when a program changes the cost of reading a batch. Nor does a comparison made with the whole workload in view supply a policy for choosing a machine before the work arrives.

These are automated critiques. None constitutes peer review, independent laboratory replication or a study with beginning readers.

## The missing experiment on page 8

Why handwriting? A drawing comes with an intended digit. That lets us ask whether doing less work costs us correct answers. Pulse had to halve the number of squares it compared by dropping four rows, one at a time. We imposed the target. The program chose the rows.

Test drawing 9 was the first correct answer that became a mistake. The full reader saw an eight. After the cuts, the reference pictures for 1, 4 and 8 were all six squares away. The smallest label won. Across the full test, 250 correct answers became errors and 126 errors became correct answers.

The right-hand picture starts over. All ten references agree on 29 squares. A mismatch there adds one point to every score, so it cannot change who wins. The four-row method kept 14 such squares and discarded 17 useful ones. Every one of the 35 remaining positions has a pair of inputs on which that square alone changes the decision. Preserving every original decision also preserves every original error. That is why the next experiment asks whether *changing* the scoring rule could help.

A skeptical reader could blame the order of the cuts. We tried all 70 four-row sets on the same 512 practice drawings pooled together. The unique best set was the one Pulse chose. It still got 366 right against 387 for the full grid. This check compares accuracy. It does not establish any speed advantage from halving the count.

[Recompute from the three UCI tables](handwriting.py) · [Results and hashes](handwriting.json) · [Proof and examples](../pulse/SUPPORT.md)

## What changed when we tried to break the result

| Pages | Question raised | What the revision establishes |
|---|---|---|
| 1–3 | Did the processor invent the whole machine? | We supplied the puzzle and made every guess reuse a previous rule. The simulated processor chose the rule. The Mac built and checked the circuit. Only two runs shared the saved processor state. |
| 4–5 | Did speed change the answer at the deadline? | In two of 96 searches, only the circuit delivered a qualifying answer on time. In run 10086 the clock alone would have awarded an additional win to a rejected answer. The example on the cover is intentionally one of the two successes. |
| 6–7 | Could the work have been planned together? Could a timer prove which shortcut mattered? | The one-pass alternatives were faster in all three comparisons. The 26 timing checks missed a difference that appeared when we timed the first rejection. Changes to filters alone tell us nothing about digit accuracy. |
| 8–10 | Is there a useful improvement in reading? | The row constraint hurt accuracy. Pulse II later gained two correct Optical test answers, lost one on validation and lost fourteen on Semeion. It failed the stated quality requirement. |
| 11–14 | Did waiting get an easier job? | Every reconstructed plan using the original program had to deliver the same 128 predictions, 26 scores, four choices and final build. The thresholds assume repeated resident drawings. They say nothing about actual demand. |
| 15 | Did both programs do the same work inside the timer? | Only the original custom program prepared lists during the reading interval. Under revised reading routines, each side’s fastest tested version reversed the ranking across all nine batches. |
| 16–18 | Does the proof explain the hardware? | It concerns a printing model with explicit move and space rules. The number of replacements counts original stamps absent from the destination. A route may take more moves. |
| 19–20 | Are the difficult examples typical? | Every first saving in the circuit census lay within three replacements. The printer’s forced retreat survives removing the final-box requirement. Taking away the returning orders as well removes the necessity. We planted the clue in the learning test. |
| 21–22 | What would count as compounding? | The newest change would have to add its own benefit on later useful searches and improve cumulative correct work against a strong fixed design after costs. One persistent advantage cannot establish this. |
| 23 | Did any evaluation images appear before? | After conversion to black and white, 88 Optical test rows matched earlier grids. Removing all 88 left the same net gain of two, from 1,319 to 1,321 of 1,709. We cannot infer writer independence. |
| 24 | Do both counts of 88 describe the same runs? | Only 85 overlap. The programmable deadline set alone includes 10018, 10020 and 10073. Only the three-stage set includes 10022, 10054 and 10071. Checks use the [archived decisions](../ring/evidence/study.zip). |
| 25 | How robust are the projected times? | Repeating startup and program preparation reversed nine of 63 pairwise comparisons. The smallest margin in the weighted bound is 0.187 seconds. Two observations of a preparation cost cannot establish its distribution. |
| 26–28 | Is this a priority claim? | The paper credits earlier work on waiting to specialize, reconfiguration and decisions under uncertainty. It links the fourteen underlying reports, marks shared evidence and distinguishes the new test from the originals. |

## A result that changed during review

The [new experiment](matched/PLAN.md) kept the selected rules, hardware and drawings fixed. It gave both processors one program with routines suited to their different outputs, removed search preparation and compared three ways of storing the winner. Each processor had all selected rules available in hardware. The custom processor was quickest when it kept the digit separate. The programmable one was quickest with 24 bits below the score. Each kept its best method across all nine batches. We identified those methods after seeing the times.

| Reading 32 Optical drawings after choice one | Custom circuit, ticks | Programmable rival, ticks |
|---|---:|---:|
| Original programs | 38,028 | 21,794 |
| Four bits below the score | 18,669 | 21,553 |
| Twenty-four bits below the score | 20,269 | 18,673 |
| Digit stored separately | 17,520 | 19,124 |

Even with the new program alone, shifting where a score sits changed the lead by 4,480 ticks in every batch. The winner depends on how the program uses the circuit. The old and new tests also differ in which work is timed. We cannot attribute the whole improvement between them to placement of a score.

The nine batches are three intervals from each of two handwriting histories and an empty control. They supply nine checks on these programs. The batches share designs and data sources, so they cannot establish nine independent examples of useful redesign. No fresh quality test, physical chip or full schedule with the revised routines was run. The all-in comparison remains open.

[All measured rates and scope](matched/README.md) · [Raw replay records](matched/traces.zip) · [Arithmetic and fault checks](matched/check.py)

## Before journal submission

1. Center the paper on the saved search and the conditions under which a new circuit can repay its cost. Give the mathematical proofs their own specialist review. They pose a distinct question.
2. Freeze the revised reading programs before a new evaluation. Rerun complete schedules on fresh workloads, including cases with only some rules installed. Charge the software for missing rules, verification, switching, transfers, setup and the time to build. Include a competitor that never has to deliver a custom file. Use an equally optimized fixed rival.
3. Repeat and interleave complete preparations under recorded host conditions. Report uncertainty in the break-even points, include routed-clock sensitivity and distinguish a workload known in advance from a decision made as requests arrive. Hardware performance claims would need device measurements.
4. Give the report to people unfamiliar with processor design. Ask them to explain the results before they see the questions below. Collect the pages they point to, the words they use and the places they get stuck. Do not infer comprehension from an automated reading level.

## Five questions for a first-time reader

- What did the processor choose, and what did the Mac have to do?
- Why could it help to use the new circuit and still be better to start with a programmable one?
- What did an eight tell us that timing alone could never show? Why did the 35-square version keep the original mistakes?
- When did the faster reader change places with its rival? What costs were missing in that test?
- Why would a million drawings after the last build fail to pay for earlier builds if both plans ended on the same machine?

The new draft made it possible for a fresh model reader to explain these distinctions from the paper alone. Whether someone with no technical background can do the same is still an empirical question.

## Release checks

The first review used PDF SHA-256 `9092b3a734495a51b6e5e54659562aaba1c03ca4276ae3c76d05ca9d50014d39`. Gemini's second read used a text extraction of the working revision with text SHA-256 `951711ed8b4526bf0462bfb87c05f2061182634ebee954017840edb7f88ed6bf`. We subsequently clarified which timed work differed, why the row rule failed and which programs the schedule calculation covers. The final PDF at [251181f](https://github.com/CheickDiakite-yikes/recursive-hardware/commit/251181f00c7ca52d2ac5010f7c17f02a9f5c07e6) has SHA-256 `c82e57dcf5ad843f99e66348e2aff64f094a4734f4aa5327badcf628e0c59ac8`.

A clean export of that commit ran `make successor` in 13.945 seconds and `make successor-paper` in 0.668 seconds. The largest child used 239,501,312 bytes of resident memory. The rebuilt PDF matched every byte. The local Mac has an M4 Pro and 24 GiB of memory. The archive replay used Python 3.14.6 and the renderer used Python 3.12.16 with ReportLab 4.4.10. See the [manifest](../MANIFEST.md) for commands.

- The project suite passed 281 tests. The printed document passed 214 selected text checks. An altered copy of a claim on each page was rejected. The [link audit](navigation.py) checked 28 bookmarks, 133 internal links, page margins and 57 distinct Git targets at their cited revisions. It checks web link structure, without guaranteeing that other sites will remain available.
- The drawing audit recomputed both classifiers and checked a deliberately false one-square example. The new timing audit compared 27 pairs of routines and rejected six injected faults. The [rerun](matched/README.md) matched the executable, all 54 transcripts and all 54 checkpoints on a second set of local processor builds.
- The offline figure passed 216 schedule states and 180 batch comparisons in Chrome across four viewport widths, from 320 to 1,280 pixels, without remote requests or script errors. This tests browser layouts. We did not test a physical phone.
