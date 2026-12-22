# When must the classifier get worse on the way?

**On the 512 development examples, the best four-row classifier already
loses 21 correct answers. No extra loss is needed to reach it.** On one
different destination we found a conflict between four groups of examples.
It costs two more errors in one group if we remove one row at a time.
Removing two rows together resolves it. The writable circuit can install
the entire mask at once.

This is an exploratory follow-up to the [protocol](PROTOCOL.md). We used
the four design windows only, after the split was frozen. Each row of the
8 × 8 image occupies one byte. Below, bit *i* of a number says whether
image row *i* is retained. Thus 255 keeps all rows and 166 keeps rows
1, 2, 5 and 7. Row zero contains the least significant bits.

## What the four-row budget costs

Hold the sample fixed for an entire search. For each possible four-row
destination, there are 24 orders for deleting the other four rows. We
scored every state on all 1,680 paths. Each sample has a unique best
four-row destination, so exactly 24 paths end at its best score.

| Sample | Start | Greedy final | Best final | Best mask | Best orders staying above or at the lower endpoint |
|---|---:|---:|---:|---:|---:|
| Pool of 512 | 387 | 366 | 366 | 172 | 12 / 24 |
| Window 1 of 128 | 88 | 86 | 86 | 106 | 6 / 24 |
| Window 2 of 128 | 86 | 92 | 92 | 108 | 13 / 24 |
| Window 3 of 128 | 105 | 98 | 98 | 172 | 12 / 24 |
| Window 4 of 128 | 108 | 97 | 99 | 166 | 6 / 24 |

On the pool, greedy deletion takes 255 → 254 → 252 → 236 → 172.
Each state is the unique best for its size. The scores are
387 → 393 → 387 → 378 → 366. The decline from 393 to 366 includes a
six-answer improvement that we could have skipped. Only window 2 improves
at the end. Three of its 24 best orders never decline even once.

The pool reuses the four windows. These are descriptive counts. The
guest in the main experiment changes windows between steps, so these
fixed-sample paths answer a different question.

## When four windows must share one order

We asked this **after seeing** that each of the 70 destinations has a
safe path on each window separately. For every window, set its floor
to the lower of its starting and final scores. An order is safe if no
window ever falls below its own floor. Its peak loss is the largest such
shortfall in correct answers, with zero for a safe order.

One of 70 destinations fails this test under one-row deletion. It is
mask 166, the best on window 4. It gets 345 correct on the pool. The
pooled winner 172 has eight safe orders even under the joint requirement.

For 166 the four floors are 77, 84, 85 and 99. Immediately before the
last deletion we must be in one of the following states.

| State | Window 1 | Window 2 | Window 3 | Window 4 | Largest deficit |
|---|---:|---:|---:|---:|---:|
| 167 | 79 | 80 | 82 | 90 | 9 |
| 174 | 86 | 87 | 99 | 97 | 2 |
| 182 | 85 | 76 | 93 | 100 | 8 |
| 230 | 82 | 76 | 90 | 98 | 8 |

Every order must therefore lose at least two. The path
255 → 191 → 175 → 174 → 166 attains two. Even allowing a removed row
to return by exchanging it with another active row cannot help. All
16 additional possible predecessors miss some floor by at least five.
The [record](trap.json) includes all 20 predecessors. Breadth-first search
over exchanges and deletions confirms a minimum peak of two. Its six
shortest routes at that peak have four steps each.

## The actual writer can bypass the conflict

Now group deletions into atomic writes. Count one order per sequence of
groups, ignoring permutations inside a simultaneous write. For example,
255 → 190 → 166 deletes rows 0 and 6 together, then 3 and 4 together.
The middle scores are 87, 85, 102 and 102, all above their floors.

| Maximum deletions per write | Minimum peak to 166 | Safe orders to 166 | Safe orders to 172 | Safe orders over all destinations |
|---:|---:|---:|---:|---:|
| 1 | 2 | 0 / 24 | 8 / 24 | 1,202 / 1,680 |
| 2 | 0 | 6 / 66 | 27 / 66 | 3,563 / 4,620 |
| 3 | 0 | 9 / 74 | 33 / 74 | 4,044 / 5,180 |
| 4 | 0 | 10 / 75 | 34 / 75 | 4,114 / 5,250 |

The larger caps include the smaller orders. Every destination has a safe
order at cap two. Once the destination is known, a direct write in the
programmable system also works. This check prices only classification
errors under hypothetical update constraints. It says nothing about
latency, circuitry improvements, validation quality or performance on
new writers.

## A deliberately constructed contrast

The [ten-example fixture](trap.py) was chosen to challenge greedy search.
Each example consists of eight all-black or all-white rows. The labels
were planted by a majority on mask 99. Greedy deletion has a unique
choice at every step and scores 8 → 8 → 9 → 9 → 9. The only perfect
four-row mask is 99. All four possible first steps towards it drop
from eight to seven. Deleting 2, 3, 7, 4 in that order yields
8 → 7 → 8 → 8 → 10. This construction proves existence for one-way
deletions. It cannot establish prevalence. A single exchange after greedy
deletion, 113 → 99, also reaches ten without a dip. An initial test
incorrectly classified this as requiring two exchanges. The failed test
exposed the mistake, and the regression now checks the legal exchange.

## Check the counts

Run from the project root with Python 3.10 or later.

```sh
python3 -B -m unittest discover -s tests -p 'test_pulse_oracle.py' -v
python3 -B -m unittest discover -s tests -p 'test_pulse_fixed.py' -v
python3 -B -m pulse.trap | cmp - pulse/trap.json
```

[Fixed search](fixed.py) packs one example per byte and computes the
distance margins against every competing digit. The [direct scorer](oracle.py)
recomputes every nearest centroid independently. They agree at all
163 states per sweep. [Replay](trap.py) checks the four design hashes
against the [lock](lock.json). The state scores in [trap.json](trap.json)
permit a check without the images. For each destination, permute its
four omitted rows and try all eight ways to put boundaries between
successive deletions. Keep only ascending order inside each group to
count simultaneous deletions once. This second count agreed on all 70
destinations, the four totals and the two featured minimum peaks.
