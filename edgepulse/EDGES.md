# Three dots change the answer

Here is one image and its two closest templates. A `#` marks a dot.
The top left corner is bit 0. Read across each row, then down.

```text
   image       class 0      class 1
  #.......     ........     #.......
  ........     ........     ........
  ........     ........     ........
  ........     ........     ........
  ##......     ........     ........
  ........     ........     ........
  ........     ........     ........
  ........     ........     ........
```

Count the pixels that disagree. Class 1 wins, two against three. Now
ask a second question. Where the image and template disagree at the
top, do they also disagree at the bottom? Penalize a pair by one when
exactly one end disagrees. Pair each top pixel first with the one four
rows down, then with its horizontal neighbor there, swapping adjacent
columns in pairs.

| Template | Pixel cost | Straight pairs | Swapped pairs | Total |
|---|---:|---:|---:|---:|
| Class 0 | 3 | 1 | 1 | **5** |
| Class 1 | 2 | 2 | 2 | 6 |

Class 0 wins outright. Label this image 1 and the extra rules made a
mistake. Label it 0 and they fixed one. A new rule can change an answer.
Its usefulness depends on the labels.

## Exactly what changes

Write the 64 disagreement bits as two 32-bit words `a,b`. Let `h` count
their ones. For layer `k` from 0 to 7, pair bit `i` of `a` with bit
`i XOR k` of `b`. Let `E_k` count the unequal pairs. The distance for
mask `M` is `D_M = h + sum(E_k for k in M)`. A mask names any subset
of the eight layers. Classes tie in favor of the lower index.

**All 256 scores are different functions.** Let `p` turn on just bit 0
and `q` just bit `32+k`. Consider

```text
D_M(p OR q) - D_M(p) - D_M(q) + D_M(0).
```

This difference is zero for any fixed sum of separate pixel costs,
including every ordinary weighted pixel mask. Layer `k` contributes
−2 because it pairs these two bits together. All other layers contribute
zero. Eight such probes recover the entire mask. No single application
of the [old masked count](../pulse/hardware.py) to raw disagreements
can equal a nonempty mask's score on all inputs.

## How many different classifiers?

**All 256 are possible with the same ten distinct templates.** Use the
two templates above. Give each remaining class a single dot in a different
column of row two, bits 8 through 15. Give the image a dot at bit 0 and
any subset `T` of the eight positions in row five. The eight other
templates always lose to class 0. Their extra dot costs one pixel plus
one per layer because no pairing crosses a byte boundary.

Write `r = |M|`. Removing bit 0 from the disagreements saves class 1
one pixel. In layer `k` that removal costs one if `k` belongs to `T`,
and saves one otherwise. Thus

```text
score(class 1) - score(class 0) = 2 |T ∩ M| - r - 1.
```

Class 0 wins exactly when a strict majority of the selected positions
are on. Every selected position matters. Turn on exactly `floor(r/2)`
of the **other** selected positions, then flip the chosen position.
The answer changes. Unselected positions have no effect. The decision
table therefore identifies the mask. For every nonempty mask the rule
uses a pixel where all ten templates agree. A common additive raw-pixel
score cancels all such costs, so it cannot reproduce these decisions.
The [pixel cancellation theorem](../pulse/SUPPORT.md) assumes ordinary
Hamming distance on original pixels.

**One classifier is also possible with ten distinct templates.** Take
identical top and bottom halves. Make each of the four rows in a half
entirely blank or entirely full. Choose any ten of the sixteen patterns.
Every allowed pairing joins equal template bits. Each extra layer now
adds exactly the same cost to every class for any image. All 256 masks
agree on all 2⁶⁴ images. Different scores alone cannot establish distinct
classifiers on the fitted data.

## What the old processor can compute

For any image or template `x`, define `f_k(x)` as the 32 XORs between
paired pixels. The permutation of the bottom word uses three conditional
swaps within each byte, of groups of 1, 2 and 4 bits. XOR commutes with
this permutation, so for an image `x` and template `c`,

```text
E_k(x XOR c) = popcount(f_k(x) XOR f_k(c)).
```

Cache those words once per image and template. The old processor can
count two selected 32-bit differences per 64-bit popcount, padding an
odd last word with zeros. One base call plus `ceil(r/2)` calls suffices
per distance. Four layers need three calls. This construction pays for
the transforms, loads, XORs and sums separately. It emulates a score,
without returning individual candidate counts from a packed sum.
The [demo](separate.py) checks the operands in Python. It measures
neither area nor instruction latency.

The expanded image retains the original 64 pixels and appends the chosen
parity words. Its ordinary Hamming distance is exactly `D_M`. This
injective map makes the distance a metric, including the triangle
inequality. Each layer pairs every bit once and consumes one zero and one
one for each unequal pair. Therefore

```text
h ≤ D_M ≤ h + r min(h, 64 − h).
```

Fill the low half with ones first, then the high half. This attains the
upper bound at every `h` for every mask. The maximum is 64 without
layers and `32(r+1)` otherwise, reaching 160 at four layers and 288
at eight.

## Reproduce offline

```sh
python3 -B -m edgepulse.separate
python3 -B -m unittest discover -s tests -p test_edge_separate.py -v
```

The checks use constructed images only. They enumerate all 256 masks
on all 256 row-five patterns in the first family. For the second family
they check the vanishing features on every template. The proofs above
give the all-input conclusions.
