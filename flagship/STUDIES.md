# What did the next experiment have to explain?

In one race, the processor used a shortcut it had chosen and finished before
the deadline. Its twin missed it. A third processor, built once, beat them
both. Which result should guide the next design?

The [full paper](../output/pdf/successor-full.pdf) follows that question.
The [scheduling study](../output/pdf/when.pdf) asks when it pays to build.
This guide connects the fourteen original reports by question. Some use
the same drawings, programs or runs. They do not give fourteen independent
estimates of one effect.

The processor ran in simulation. A Mac built and checked the circuits.
A tick counts one step of the processor clock. Where we give seconds for a
whole job, we combine simulated work with measured preparation times under
stated assumptions. We have no measurements from a physical board.
Run the checks from the repository root. They use saved evidence.
The [command register](../MANIFEST.md) distinguishes these checks from
fresh builds. See the [storage guide](../STORAGE.md) before a large run.

## Did the first invention help find the second?

### 1. [First processor experiments](../output/pdf/main.pdf)

We saved the processor just before a search and tried it with and without
its shortcut. In [pilot 693](../analysis/pairs.csv), the same answer took
117,664 ticks with the shortcut and 183,297 in software. The deadline was
180,000. A fixed pair of instructions took 112,613. The pilot had only two
distinct parent designs. Would the result hold across a larger set of
starting points chosen before testing?

Replay the race with `make demo`.

### 2. [Ring](../output/pdf/ring.pdf)

Eight lights change according to a rule. We asked the processor to find a
missing rule in a sequence that repeatedly used one it already knew.
Across [96 paired searches](../ring/tables/pairs.csv), the shortcut saved
9.64% of the allotted time on average. Late or rejected answers used up
the full allowance. This moved just **two** answers across the deadline,
from 82 to 84. A programmable circuit that could apply every rule reached
88. What if the work changed and the machine had less room?

Inspect the [rules fixed before testing](../ring/protocol/confirmatory.md)
and run `make ring-replay` for a saved example.

### 3. [Changing workloads](../output/pdf/drift.pdf)

The processor now chose among eight ways to clean up an image. With room
for all eight, the main comparison tied across 32 streams. Under a tighter
limit, updating the machine helped until we let the fixed processor skip
the final comparison. The shorter search kept all 384 choices on artificial
images and changed [nine of 36 on handwriting](../drift/tables/early.csv).
That difference raised two questions. Could we skip entire searches?
And when would a different choice hurt the answer?

Check the [two budgets](../drift/README.md) with `make drift-audit`.

## Could the processor have made the same plan at the start?

### 4. [Three upgrades](../output/pdf/self.pdf)

This time the program looked for pairs of instructions in its own code.
Each upgrade sped up a later search. But the first count of frequently
used instructions already revealed all three winners. A [single pass](../bootstrap/README.md)
found them in 86,075 ticks, against 257,322 in stages. We designed that
comparison after seeing the result. Would it still work if a later
invention actually used an earlier one?

Run `make self-audit`.

### 5. [Planning ahead](../output/pdf/frontier.pdf)

In an [exploratory fourth step](../frontier/EXTENSION.md), the final
shortcut used the first. Earlier circuits saved 3,772 ticks during the
staged search. Yet a program on the original processor could plan the
combined replacements in 116,843 ticks, against 216,227 in stages.
Here we paid for each place in the program that changed. What if one
instruction could serve many places for the same price?

Check the [measurements](../frontier/results.json) with `make frontier-audit`.

### 6. [The fourth plan](../output/pdf/shared.pdf)

The program found a best set of shared instructions on attempt four and
checked another 52. Could it recognize the best score sooner? We gave it
a way to prove that no remaining plan could win. When it then chose
shortcuts for its own work, the first winning set already named all three.
Choosing once took 7,957 ticks, against 20,655 in stages. Only the first
installation cleared the 1% usefulness test. A new doubt followed. Could
a shortcut save time even if the winning answer had no use for it?

Read the [three comparisons](../turning/README.md) and run
`make turning-audit`. These selection times start with the counts in hand.

### 7. [What the clocks missed](../output/pdf/clocks.pdf)

In one puzzle the shortcut helped confirm the winner. In its twin it
helped reject the loser. The [recorded totals](../unseen/IDENTIFICATION.md)
matched in all 32 pairs, even when we switched the shortcuts on and off
in every combination. Timing individual guesses could distinguish the
twins. Could we trace the effect of an actual change in the wiring?

Run `make unseen-twins`.

### 8. [Six choices left](../output/pdf/six.pdf)

The processor chose which paths stayed open in a circuit we supplied.
Of 18 new designs, 17 ran another search. They saved one tick per
two-step call against a programmable rival. Including preparation,
rebuilding lost an average of 26.52 seconds across the [five completed
histories](../rewire/histories.csv). The sixth stalled. Billions of
settings allowed just [six different maps](../rewire/CONTRACTION.md).
Even a genuine change in wiring left open the question of quality.

Run `make rewire-all`.

## Did anyone get a better answer?

### 9. [Pulse](../output/pdf/pulse.pdf)

We chose handwriting because we could check each answer. Skipping four
rows turned one eight into a one. On 1,797 test drawings, correct answers
fell from 1,395 to 1,271. A [different calculation](../pulse/SUPPORT.md)
showed that 35 carefully chosen squares preserved every original decision
on this reader, even its mistakes. Could we correct some of those mistakes
by looking at pairs of squares?

Run `make pulse`.

### 10. [Pulse II](../output/pdf/pulse-ii.pdf)

The new rules corrected 44 Optical test errors and introduced 42. Accuracy
fell on the separate validation set and on a second collection. Wiring in
the latest rule saved 76,800 ticks on the next search compared with keeping
the previous circuit. Blank grids gave the same saving even though every
rule tied. A faster calculation could tell us very little about learning.

We could still compare the cost of reaching the same result. Starting
with the machines ready, changing settings and building only at the end
saved [36.34 and 41.48 seconds](../edgepulse/README.md) on the two jobs.
This estimate assumed free transfers. Run `make edgepulse`.

**Why do the later numbers differ?** The [software comparison](matched/README.md)
found that only one reader prepared a list of missing rules inside the
timer. Rewriting the programs changed which reader was faster. The
[scheduling study](../journal/README.md) then priced 34 ways to finish
four decisions without requiring a final circuit. It charged for transfers
and found a saving of 66,662 ticks per search against the previous wiring.
The long queues are projections. Run `make journal-audit` to check the
recorded work and calculations.

## What if a new idea has to displace an old one?

The programmable reader could hold every rule we asked it to use.
To study a binding space limit, we posed a separate mathematical problem.
A printer has a box of stamps. One press prints a letter or a stored
piece of a word. We price the same order after each change to the box.
Presses measure printing work. They tell us nothing directly about chip speed.

### 11. [One empty slot](../output/pdf/one-slot.pdf)

We turned tables from public circuit designs into four-letter words.
In one [barrel shifter example](../bridge/README.md), cutting the price
from 62 presses to 60 required a temporary rise to at least 65. A borrowed
place let the printer stay within 62. The first survey of 8,425 smaller
blocks found no such forced loss.

The [general proof](../bridge/PROOF.md) asks how *many* stamps must
change. Start with the most frequent whole four-letter words. When each
neighboring letter pair appears in at most two distinct words, a cheaper
box, if one exists, is within two replacements. Allow a third word per
pair and a saving can require replacing every entry, however large the
box. This says little about the price along the way. Could a single
spare always keep that price down?

Run `make bridge-audit`.

### 12. [The seventh stamp](../output/pdf/seven.pdf)

Start with a full box of whole four-letter words. Pick a destination
of the same size that costs no more. With one replacement at a time,
[one spare always suffices](../seven/PROOF.md) if at most six entries
change. At seven, a box costing 2,082 can reach 2,081, yet even with one
spare the bill must reach 2,083. Two spares suffice. Does that failure
depend on how the new stamps work together?

Run `make seven`.

### 13. [The eighth stamp](../output/pdf/eighth.pdf)

Suppose we can print optimally with the final box without using the same
two distinct new stamps together for two departing words, in either order.
Under that restriction the first possible failure moves from seven to
eight. In [12,616 overlapping cases](../eighth/RESULTS.md) from 20 real
circuit designs, one spare always sufficed. All 16 cases needing it came
from the larger blocks. What changes if the order itself can change?

Run `make eighth-audit` with a C++17 compiler available.

### 14. [One stamp comes home](../output/pdf/sixteen.pdf)

The printer learns at batch 17 whether a new order will continue. The
old work will return. At a 60.5% chance of a long order, every cheapest
plan puts an old stamp back at batch 16, making that batch more expensive.
Forbidding a retreat costs just 0.605 presses on average. Remove both the
returning work and the requirement to restore the box, and the
[forced retreat disappears](../crossing/REVERSAL.md).

Run `make crossing-audit`. This check writes results under `runs/`.

That last choice brings us back to the processor. A cheaper way to switch
back can change whether it pays to build today. The [two delivery
schedules](../journal/lookahead/README.md) show exactly when that happened
in our model. The [new proof](../journal/RETURN.md) explains which later deliveries matter even if we allow any number of batches. [Move those deliveries yourself](delivery.html) and compare the two decisions.

The unresolved hardware question is whether one new circuit
can help find another, repay both changes and deliver more correct work
than the best fixed machine we can build for the same budget.
