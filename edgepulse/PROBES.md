# How many questions does a switch need?

One read sends two 32-bit operands to the serial circuit. The only part
of the reply that depends on the installed switches is the score byte.
In normal service we want to know if we got what we ordered. After a
lost update we might need to know what is actually there. These are
different problems.

## The exact answers for this interface

The setting must stay fixed. Queries may adapt to earlier replies. One
fault means that at most one entire **reply byte** may be changed to any
value. These are worst-case numbers of completed reads for guaranteed
success. Each read occupies two phases on our processor. These bounds
exclude register dumps, writes, privileged state access and side channels.

| Goal | Reliable replies | One arbitrary wrong reply |
|---|---:|---:|
| Verify equality to a given setting, unknown actual weight | 1 | 3 |
| Count differences from a given setting | 1 | 3 |
| Identify the setting with no weight promise | 2 | 4 |
| Identify it knowing 2 through 6 switches are on, even if told exactly how many | 2 | 4 |
| Identify it knowing exactly 1 or exactly 7 are on | 1 | 3 |
| Identify it knowing exactly 0 or exactly 8 are on | 0 | 0 |

The last two rows presume that the precise weight is supplied. Ordinary
operation adds at most four layers. The diagnostic accepts all eight
switches, including a mistakenly installed fifth or later layer.
The eight lower lane scores over two bank selections are independent of
the setting. The split instruction is a different interface that exposes
two subtotals. Its lower bounds need separate treatment.

## One tailored read verifies the order

Let M be the requested set, N the actual set, r the size of M. In the
two input words, set `a = 0xff00 | M` and `b = 1`. Their total number of
ones is h = r + 9. The single one in b moves to position j in matching j.
It meets a one in a exactly when j belongs to M. Thus its contribution
is h − 2 for requested layers and h for all others.

The expected answer is h + r(h − 2). If s requested bits are absent and
t extras are present, the change is (t − s)h + 2s. When t differs from
s, the first term has magnitude at least h, larger than 2s. When they are
equal, the change vanishes only for s = t = 0. The maximum possible reply
is h + 8h − 2r = 81 + 7r ≤ 137. No wrap can hide a different setting.

[Known-setting firmware](known.h) compares to nine precomputed totals.
One read suffices. With one faulty reply, take the majority of three
equality decisions. Two cannot guarantee correctness. Pick two settings,
one right and one wrong. Give the first answer for the right setting and
the second for the wrong one, along the common adaptive path. Both worlds
can produce this transcript at the price of one lie each. The argument
also covers the count and any nonconstant identification task.

## Four bits count the damage

Put the requested bits in the low byte of a. Add exactly 8 − r filler
ones above that byte. Keep b = 1. Now h = 9. A missing layer changes
the score by −7 and an extra one by +9. Both have residue 9 modulo 16.
Since 9 times 9 has remainder one, the number of wrong settings is

```
distance = (9 * (reply - 9 - 7*r)) mod 16.
```

Here mod means the nonnegative residue. There are nine possible distances
from any fixed target, so fewer than four bits of one reply cannot always
identify the answer. Only bits 27 through 24 of the instruction result
are needed. The physical return port is still 32 bits. The interactive
[reader](lab.html) uses this construction. The timed verification program
uses the simpler preceding equality check.

**A more general identity.** Let q = 2^w for w ≥ 2. Suppose n < q layers
send a chosen one in b to n distinct positions in a and there are enough
other positions for padding. Choose S to be M or its complement with at
most q/2 members. Put ones in its positions and pad a to q/2 ones.
With h = q/2 + 1, a missing layer contributes −(h − 2) = h − q.
Every mismatch contributes h modulo q. Because h² = 1 modulo q,
multiplying the score change from S by h recovers the distance to S.
If S is the complement, subtract that answer from n. This needs w
observable score bits, not a limit on the absolute total. Choosing the
smallest such w meets the counting bound for n ≥ 2. At n = q, distance
zero and distance q alias. The eight-layer implementation exercises one
case. The [test](../tests/test_edge_distance_rtl.py) also checks the
abstract arithmetic for widths two through six.

## Four fixed reads recover an unknown setting with one bad reply

Here are the four operands as unsigned hexadecimal words, high half b
first. The final column gives the eight layer coefficients in order.
For each setting add the base to the selected coefficients.

| Query | Base | E0 through E7 |
|---|---:|---|
| `98a865f0fd07a60f` | 32 | 22 20 22 20 12 12 18 6 |
| `9b870fdb894bffe1` | 38 | 14 12 20 14 14 26 16 14 |
| `7ba17a87ae4ea8c8` | 33 | 21 13 17 15 13 21 9 17 |
| `74c34fbb71c35ce2` | 35 | 9 13 15 23 19 21 11 17 |

The [finite certificate](probes.py) enumerates all 256 settings. For
every pair of rows the resulting pairs of answers are distinct. The
maximum totals are 164, 168, 159 and 163. All fit in one byte. Other
inputs can exceed 255 beyond six selected layers. The packet contract
returns totals modulo 256.

Two clean replies identify the setting. With one corruption, choose
the setting matching at least three replies. Two such settings would
share at least two matching positions, impossible by the certificate.
The [independent test](../tests/test_edge_signature_rtl.py) drives all
1,024 reads through the emitted RTL and separately checks all 261,120
single substitutions of the resulting words. Python decodes an unknown
mask. The four-read guest variant tests whether the requested setting
agrees at least three times.

**Why no shorter recovery scheme works.** Every layer count has the
same parity as the raw population, since every pair of ones removes
two. For a known weight of four, a single query offers at most 65
distinct totals, even sums from zero to 128 plus a fixed base. There
are 70 settings. For weight three there are 49 sums and 56 settings.
Wrapping cannot add more totals.

For weight two, discard the common parity from the eight counts and
divide by two. The resulting integers lie between zero and 16. Any
duplicate yields a collision by pairing both copies with the same third
index. Otherwise there are 28 positive differences in 16 bins. If all
distinct-index pair sums were different, equal differences must share an
endpoint. Disjoint pairs would give equal cross sums. A repeated
difference therefore forms a progression of three points. There cannot
be three copies of one difference, since three distinct equal-length
intervals cannot all share endpoints pairwise. Each of the six interior
points can be the midpoint of at most one such progression, or two
outer pairs would have equal sums. This permits at most 16 + 6 = 22
differences, contradicting 28. The certificate checks all 24,310 sets
of eight integers in that range. Complementing preserves collisions
for weights five and six.

Choose two settings that collide on the first query. Reply truthfully
for the first setting on the second query and for the second setting
on the third. Either setting fits with at most one false reply, even
when the next question depends on the transcript. That proves the
four-read lower bound. For weight one or seven, the query
`5a3724e958a6172d` has eight distinct coefficients. Use once or repeat
three times. A promised empty or full set requires no query.

## What can fail

The original probe (a = 1, b = 0) could count layers but missed equal-size
swaps. For the split design, [two bank reads](race.c) of
`269e10ea793d8893` separately identify the two halves by their 16
distinct subset sums each. Adding the two subtotals first loses this
guarantee. The full-score tests assume correct fixed wiring during reads,
apart from the stated byte error. They do not diagnose a broken adder,
a permanently unreliable bus, hidden state that changes during a check,
or candidate-lane defects. Two false bytes can force a wrong answer.

## How we found the four queries

[Search code](find.cpp) examines a seeded stream of 64-bit operands.
For each it records which of the 3,280 nonzero signed subset differences
up to sign collide. Two rows are compatible if their collision sets are
disjoint. Four mutually compatible operands give the certificate. Search
time is offline development work. The independent verifier needs only
the four published words.

```sh
mkdir -p runs/edge-find
c++ -std=c++17 -O3 edgepulse/find.cpp -o runs/edge-find/find
runs/edge-find/find
python3 -B -m edgepulse.probes
```

This is a concrete constrained instance of identification with errors.
[Pelc's survey on searching games](https://www.sciencedirect.com/science/article/pii/S0304397501003036)
describes adversarial answers. [Bshouty and Mazzawi, ECCC TR11-124](https://eccc.weizmann.ac.il/report/2011/124/download/)
study noisy coin weighing. The issue here is which measurements can
actually be formed from eight coupled permutations and one byte of a
specific processor. We make no priority claim for the coding argument
or the broader field.
