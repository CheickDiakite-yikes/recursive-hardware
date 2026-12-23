# What the evidence can carry

**Technical report · 23 December 2026 UTC**

[Archived 40-page paper](https://github.com/CheickDiakite-yikes/recursive-hardware/blob/42799aeaee262de4bbf2f5658ff62eede5764549/output/pdf/successor-full.pdf) · [Current review](REVIEW44.md) · [All 14 studies](STUDIES.md) · [Delivery experiment](delivery.html) · [Commands](README.md)

A processor found a shortcut, then used it in the search for another.
A second machine, built just once to handle every allowed rule, finished
first. These two observations are compatible. One tells us whether
the shortcut helped. The other tells us whether we should pay to build it.

The strongest new result concerns that second question. In our cost
model, one temporary return to a programmable processor can make a
particular job cheaper yet leave the worst case unchanged. A second
return changes the worst case. This gives a hardware engineer a reason
to measure the cost of switching back, including the work needed to
resume correctly.

## What changed for readers

| Current pages | Where the material came from | What to check |
|---|---|---|
| 1–8 | Earlier pages 1–8 | In a fork of one saved state, what did the processor do and what did the Mac do? What did each deadline count? |
| 9–11 | Earlier pages 9–11 | Why withhold parts of a drawing? An eight becomes a one. Preserving a decision can preserve a mistake. |
| 12–16 | Earlier pages 12–16 | What if the buyer insists on receiving the last circuit? Why can the way a program stores the answer change which machine wins? |
| 17–21 | Earlier pages 17–21 | What if the buyer only wants finished work? Compare all 34 schedules. Follow the same delivery one lesson later. |
| **22–24** | New | With one return, two orders of equal size call for opposite decisions. How much work today makes any forecast irrelevant to that first choice? |
| 25–27 | Earlier pages 22–24 | Under a strict space limit, one extra shared word changes how many stamps we may have to replace. Derive the first lower bound. |
| **28** | New | Which replacements cost more? Count unavoidable mismatches in a fixed network and strengthen two guarantees. |
| 29–33 | Earlier pages 25–29 | Spare space, circuit examples, learning from past work, the strongest rival and where the analogy stops. |
| 34–40 | Earlier pages 30–36 | Methods, uncertainty, accuracy failures, original programs, sources, 14 reports and replay instructions. |

[The earlier edition](EDITION.md) records the change from 28 to 36 pages.
The [13-page article](../output/pdf/when.pdf) and 14 original reports
retain their original evidence, wording and conclusions. Later findings
belong in the full paper and linked proofs. Those older reports have
not each had a new editorial or peer review.

## What a skeptical reviewer should try

**Is waiting better only because we penalized the first builder?**
Both sides start on the programmable processor. After either first
decision each may use full knowledge of future demand. Either can
use its return during the final build. For each starting decision we
charge the fastest legal continuation, including the return if used.
With 50,000 batches now, 200,000 after lesson two and none after three,
waiting costs at least 1.198690260 seconds extra across the 20 tables.
Deliver 100,000 at each break and building now costs at least 0.976777023
seconds extra. These are modeled minimum differences over reused
observations. They are not confidence limits.

**Does a different delivery overturn the rule?** The
[proof](../journal/RETURN.md) bounds every nonnegative integer pair of
later queues by pairing plans that end on the same machines. At most
three deliveries attain the extremes. In each, one million batches
remain after the first decision. A split delivery matters because it can reserve the only return
for the final build. With a smaller fixed total the possible range may
shrink. The argument covers a *first* decision. Later choices can still
need a forecast.

| Return allowance | First queue that wins in every table | Worst advantage one batch earlier | Worst advantage at cutoff |
|---|---:|---:|---:|
| None | 129,807 | −31,700 ns | +15,420 ns |
| One for the whole job | 129,807 | −31,700 ns | +15,420 ns |
| One during each later build, transfer and load only | 24,562 | −22,460 ns | +24,660 ns |

The first two rows agree at every nonnegative extra charge for a
temporary return. Every table assumes both processors can read from
memory while the Mac makes the file. Only one processor runs at a time.
[One calculation](../journal/returns.py) uses the arithmetic supplement.
[Another](../journal/return_check.py) starts from launch and price records. They share the underlying measurements. An initial test
required equal-price dominance to persist after handicapping only one
side. It failed. The proof separates the equal-price reduction from
the later stress test on the 13 remaining plans. Both calculations
then checked the same bounds. See the [development record](../journal/RETURN_PLAN.md).

**Can a small extra cost change the decision?** At 24,561 batches the
answer is yes. One table favors building by 4,580 nanoseconds for an
early delivery and waiting by 22,460 for a late one. Charging an extra
33,400 nanoseconds for a temporary return makes waiting better for
both in that table. Other tables can still favor building. We used
the recorded start of an ordinary run as a proxy. A working controller
may have quite different costs. At 50,000 batches the first tie between
actions with repeatable returns instead requires 1.198690260 seconds
of extra delay per return. The two margins answer different questions.

**Did a cleverer search just fail to find an easy route?** For the
printer examples, the [proof](../bridge/CUT_BOUND.md) counts a state
every route must visit. It includes detours and reversals. The first
order saves at most one press, and requires a temporary loss of at
least 1,115. For the revised order, every improvement requires at least
900 extra presses at an intermediate state. The best final saving is
480. Neither loss is certified as the smallest achievable. The proof
allows a single replacement per step in a full box. It says nothing
about how quickly a program can plan the changes, or whether real
hardware exhibits the same obstruction.

**Would a user benefit?** That remains unproved. Recognition missed the
quality requirement. The clock is simulated. Larger queues repeat
drawings already in memory. No board ran the overlap controller.
The next hardware test should time the handoff through the first
correct output, check for lost or duplicate drawings, and measure
whether concurrent reading changes construction time. A fair deployment
claim would also need an accurate reader, the same workload on the
strongest fixed rival, and the full cost of failed attempts.

## Reproduction

Start from [8438883](https://github.com/CheickDiakite-yikes/recursive-hardware/commit/8438883fe04f599f19b354fea76c3382b474951a).
Use the [environment notes](README.md). Select a Python with ReportLab
4.4.10 for REPORT_PY. The command below reads HEAD and uses a fresh
destination. It exports tracked files without the local run archive or
the Git directory and processes one report at a time.

```sh
. tools/env.sh
REPORT_PY=python3 python3 -B tools/replay_reports.py tmp/review-40 --rebuild-full
make test
python3 -B -m flagship.navigation
node flagship/delivery.test.cjs
```

The [recorded replay](replay-40.json) passed all 16 checks in one
export on an Apple M4 Pro with 24 GiB, arm64, macOS 26.7.4.
Elapsed times summed to 389.218 seconds across the 16 targets,
excluding export and cleanup. The largest reported child RSS was
498,663,424 bytes. The temporary copy occupied about 384 MiB when
sampled. It was removed after the run. The other 15 report PDFs
retained their recorded hashes. Only the 40-page paper was rebuilt.
These checks replay saved evidence. They did not repeat all underlying
hardware experiments.

The full PDF's SHA-256 is
`595ff06bbdba00357bbd508ed19ba0400b3533f0b6a834fbb71efb3c4313e717`.
The paper also rebuilt identically in a separate two-report export
of `557ee73`. The unit suite on that checkout passed 302 tests in
46.884 seconds. Python 3.14.6 ran the checks. Python 3.12.16 with
ReportLab 4.4.10 drew the paper.

The optional last two commands need pypdf and pdfplumber for PDF
navigation, and Chrome and Playwright for the browser. The offline
calculator agreed with Python for 3,960 displayed time differences.
We checked its controls and layout at widths of 320, 375, 768 and
1,280 pixels. We inspected every paper page, checked 40 bookmarks,
182 internal links, 128 web annotations and 85 distinct pinned Git
targets, and required each of 316 text checks to detect deletion.
The link check uses local Git objects. It does not certify the live
availability of external websites.

For a small independent working copy, from the current repository run

```sh
python3 -B -m tools.reading_kit tmp/reading.zip --revision 8438883
```

The packer verifies an extracted copy with Python alone, tests both
proof calculations, and requires rejection of a changed record. The
kit includes 16 papers, two browser figures, the new proofs, calculation
inputs and 12 tests. It omits the large raw simulations. Regeneration
uses the selected source revision. For this release the ZIP had
1,396,039 bytes and SHA-256
`843ff0b12f5411d6de2582604d0cb640abe4171ac072e91876d6ef1fb78095c3`.
All 16 PDFs inside matched the hashes in the full replay. Different
versions of the compression library can change the ZIP digest. The
separate kit checker runs as
`python3 -B check.py` from the extracted directory.

## Review status

Three Codex reviewers examined the earlier narrative, the scheduling
assumptions and the mathematics. One identified the split delivery
that made the shared allowance bound sharp. We checked that argument
in both calculators. Gemini reviewed earlier work. A new Gemini review
could not run because sign-in was required. No human comprehension
study, outside replication, journal submission or peer review has taken
place. The new results came from inspecting existing data. They do not
supply fresh confirmation of the original hardware hypothesis.
