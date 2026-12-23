# What every path has to pay

How can one extra press saved at the end cost more than a thousand along
the way? A pair of letters is useful in several words. Buying it means
giving up space that used to hold a whole word. The new pairs work
especially well together. Halfway through the change, many words have
only one of the two pairs they need.

We sharpen the **lower bounds** for the same two orders in
[When starting over also fails](HARD.md). Each box has 1,440 places.
Each trade replaces one stamp. A loss is the number of extra presses
needed to print the **same complete order** with the box then on hand.
We bound the largest loss encountered before the first strict improvement.
We neither add losses over time nor assert that a path attains the bound.

| Which marker squares lose one copy | Starting cost | Best cost | Previous lower bound | New lower bound |
|---|---:|---:|---:|---:|
| Just the first | 1,791,999 | 1,791,998 | 391 | **1,115** |
| All 480 | 1,791,520 | 1,791,040 | 145 | **900** |

These are finite examples. The second improvement saves about 0.027% of
the initial cost. The alphabet grows in the general construction.
Installing a whole box at once evades the intermediate loss. These numbers
give no frequency estimate for real circuits and no hardware speedup.

## 1. Two stages a printer cannot skip

Use the [four-letter rules](PROOF.md) and the ordered, oriented
[edge list](hardened.json) for 320 points. Each point gets a letter. Each
line gets a distinct marker letter. For the directed line from A to B with
marker J, the order includes AAJJ, BBJJ and JJJJ. It also includes 640
other words, each made of four fresh letters, each requested 400 times.
The box initially holds the 1,440 line words. The earlier proof shows that
every sequence of largest immediate savings from empty reaches this box.

Let S be the points whose double letters are in the box. Write x for
their number and y for the number of marker pairs in the box. There is a
mismatch when exactly one of a point and its incident marker has its pair
in the box. Write c for their number and d for the mismatches with the
point pair present. Counting the selected ends of the incidences gives

    3x − 2y = d − (c − d),     y = (3x + c)/2 − d.

Let G be the starting cost minus the current cost. The
[credit argument](HARD.md#the-inequality-that-pays-for-every-possible-detour)
gives G ≤ y − 28c for either order. Let b count lines with just one point
in S. Each forces one mismatch regardless of the marker choice, so c ≥ b.
Section 2 proves

    b ≥ (11197/31250) x(1 − x/320).

For 1 ≤ x ≤ 160 this implies G ≤ 3x/2 − 55c/2 < 0. At x = 0 we have
c = 2y and G ≤ 0. Therefore **every** strict improvement requires more
than 160 point pairs. Each trade changes x by at most one. Every path
from the starting box to a strict improvement must visit both x = 136 and x = 160, even if it
backtracks or uses private fragments. We chose these two stages to
tighten the bound for each example after inspecting the graph.

## 2. Counting five-step walks

Forget the directions temporarily. Let A be the adjacency matrix, counting
parallel edges. Each point has degree three. We first certify that every
eigenvalue on the space perpendicular to the constant vector is below
14/5. This one-sided bound suffices. It is specific to this graph.

Define integer polynomials

    R₀(z) = 1,    R₁(z) = 200z + 21,
    Rᵢ₊₁(z) = 2(200z + 21) Rᵢ(z) − 579² Rᵢ₋₁(z).

For z ≥ 14/5 put t = (200z + 21)/579 > 1 and rᵢ = Rᵢ(z)/579ⁱ.
Then r₀ = 1, r₁ = t and

    rᵢ₊₁ − rᵢ = (rᵢ − rᵢ₋₁) + 2(t − 1) rᵢ.

Induction gives positive, increasing values as t increases for i ≥ 1.
The [checker](cut_bound.py) evaluates the following inequality by applying
the recurrence to each of the 320 unit vectors eᵢ with integer arithmetic.

    0 ≤ Σᵢ ‖R₅₀(A)eᵢ‖² − R₅₀(3)² < R₅₀(14/5)².

Because A is real symmetric, removing the constant direction leaves the
sum of squares of R₅₀ on the other eigenvalues. Even one eigenvalue at
least 14/5 would violate the strict inequality.

Now count walks that never immediately reverse the **same edge**.
We use the standard recurrence in [Alon, Benjamini, Lubetzky and Sodin,
section 2](https://arxiv.org/pdf/math/0610550#page=6). For parallel edges
the identity of the edge matters.
Let Pₖ(A) count such walks of length k by starting and ending point.
We have P₁(z) = z and P₂(z) = z² − 3. For k ≥ 3,
Pₖ(z) = z Pₖ₋₁(z) − 2 Pₖ₋₂(z). Indeed, when extending a walk, each
forbidden reversal comes from a walk of length k − 2 with two possible
out-and-back continuations. Thus

    P₅(z) = z⁵ − 9z³ + 16z,     P₅(3) = 48.

The maximum of P₅ on [−3, 14/5] is P₅(14/5) = 19.33568. At −3 the
value is −48. At an interior critical point, u = z² solves
5u² − 27u + 16 = 0 so u lies in (0,1) or (4,5).
There P₅(z) = z(64 − 18u)/5 and its absolute value is below 16.

Take f equal to the indicator of S minus its mean. The number of
five-step walks that start in S and end outside equals

    fᵀ(48I − P₅(A))f ≥ (48 − 19.33568) x(1 − x/320).

Each must cross a line leaving S at least once. For a fixed occurrence
of that directed crossing in one of the five positions, there are two
choices for each of the four remaining steps, working back toward the
start and forward toward the end. Counting all such occurrences gives at
most 5 × 16 × b walks from S to its complement. Dividing by 80 proves
the asserted inequality. It gives 28.66432 at 160 and 28.0193728 at 136.
Since 3x counts each internal line twice and each crossing line once, b
is even in both cases. Consequently **b ≥ 30** at both stages.

## 3. Which lines cross?

The first 320 lines form the directed cycle in numerical order. The last
160 form a perfect matching. Let h be the number of crossing cycle lines.
If h < 6 then S is one or two circular intervals. We can check every
such set without enumerating arbitrary subsets of the graph.

Assign a distinct bit to each matching edge and mark its two endpoints
with that bit. The exclusive OR over S has a set bit exactly when a
matching edge crosses. Prefix sums under exclusive OR on two consecutive
copies of the cycle allow each interval to be checked by its endpoints.
Start the shorter interval anywhere. Try its length from 1 through
floor(x/2) and the following gap from 0 through 320 − x − 1. The rest of
S forms the other interval. Zero gap includes a single interval. This
covers all possibilities, including wraparound and ties.

| x | Minimum crossing matching edges when h < 6 |
|---:|---:|
| 160 | 62 |
| 136 | 58 |

Thus a small cut must cross the cycle at least six times. A cut meeting
the cycle only twice or four times has many more mismatches instead.

## 4. Charging each mismatch

As in the earlier proof, value each released place at 1,200, the saving
from one more whole word requested 400 times. For a line word of the
form AAJJ requested w times, assign 400 to AA and 800 − w to JJ.
Both together account for the full available credit, 1,200 − w. With
only one pair, releasing the whole stamp has credit 1,200 − 2w, and
keeping it has credit zero. Subtract the better credit from the selected
pair's allocation to obtain a penalty D. Summing these penalties over
mismatches gives

    G ≤ (number of selected discounted markers) − ΣD.

This upper bound permits the best choice of whether to keep each whole
word and even grants spare-word credit when too few spares remain.
Private fragments can be replaced by their whole word without losing
any shared stamp. The bound therefore covers every intermediate box.

| Incidence weight | Only point pair present | Only marker pair present |
|---|---:|---:|
| High H, from 708 to 716 | 400 | 800 − H |
| Low M, from 428 to 436 | 2M − 800 | M − 400 |

Every matching line is last at both endpoints. Its weights H = 716
and M = 436 give D ≥ 36. On a cycle line leaving S the two possible
penalties are 400 and M − 400, hence at least 28. On a line entering S
they are 2M − 800 and 800 − H, hence at least 56. Exactly half of the h
crossings enter S. A noncrossing cycle line causes either no mismatch
or two, costing at least 72 together. We conclude

    ΣD ≥ 36c + 6h.

For the second order, subtracting y instead of one lets us also count
d in the penalty. An entering line costs at least 57 after this change.
The 56 case has the point alone present, adding one to d. With the
marker alone the penalty was already at least 84. Therefore

    ΣD + d ≥ 36c + 13h/2.

At x = 160, h ≥ 6 and c ≥ 30 imply a loss of at least
36 × 30 + 6 × 6 − 1 = **1,115** in the first order. If h < 6 then
c ≥ 62, which gives a larger bound even without the cycle bonus.

At x = 136 the second order loses at least
36c + 13h/2 − (3x + c)/2. For h ≥ 6 this is at least
36 × 30 + 39 − (408 + 30)/2 = **900**. If h < 6 then c ≥ 58 and
again the bound is larger. This finishes the two arguments.

## Reproduce

Run these commands from the repository root with Python 3.10 or newer.
No downloads, solver or fresh simulation are needed.

```sh
python3 -B -m flagship.certificate
python3 -B -m bridge.cut_bound
python3 -B -m unittest discover -s tests -p 'test_cut_bound.py' -v
```

The first command checks the earlier cost and greedy calculations.
The second checks the exact ordered graph, polynomial inequality,
integer rounding, interval counts and charge bounds. The human
argument above explains why those checks constrain every path. As a
cross-check, the tests try every subset of point and marker pairs on
cycles of four and six points with opposite points joined. Both discount
rules together give 67,584 cases. Each uses the best possible completion
by whole words, calculated directly in presses.
