# Which pixels can the classifier forget?

The two images below differ in one pixel. Read each row from left to
right, with input bit 0 at the top left. The classifier calls the first
image a 3 and the second a 9.

```text
    3              9
  ..###...       ...##...
  ..####..       ..####..
  ..#.##..       ..#.##..
  ..####..       ..####..
  ...###..       ...###..
  .....#..       .....#..
  ....##..       ....##..
  ..###...       ..###...
```

These are constructed inputs. Cover the third pixel in the first row
and the images become identical. No rule that always skips that pixel
can reproduce both answers.

**Exactly 35 of the original 64 pixels are necessary and sufficient**
to reproduce every decision of the [ten fitted templates](data/README.md).
The [certificate](support.json) gives such a pair for every necessary
pixel. Removing all 29 others preserves the winning class, including ties,
on the entire binary cube. This result concerns agreement with the original
classifier. A person might disagree with either answer.

## A rule for any number of templates

Give each class one binary template of the same length. Return the winning
template's index as the class. Each index names a **distinct** class.
Choose the fewest disagreements with the image, breaking ties by the
smaller index. We seek a **fixed** set of original pixel positions. The
decision rule applied to those pixels may be arbitrary.

**Theorem.** The unique smallest sufficient set consists of the positions
where the templates do not all agree.

**Sufficiency.** At each constant position, either every class incurs one
disagreement or every class incurs zero. Removing that position subtracts
the same number from every score. All comparisons, including ties, survive.

**Necessity.** Choose a varying position *i*. Among pairs that differ
there, choose the smallest triple *(d, a, b)* in lexicographic order,
where *d* is the distance between the templates and *a < b* are their
indices in the very same order used to break classification ties. Call
those templates *A* and *B*. Walk from *A* to *B* by flipping
each differing bit once. Make the flip at *i* the step immediately after
⌊*d*/2⌋ other flips. This is possible even when *d* is one.

After *t* flips, the image *z* is *t* steps from *A* and *d − t* from *B*.
For any template *C* agreeing with *A* at *i*, its distance to *B* is at
least *d*, by the choice of the pair. The triangle inequality gives

```text
distance(C, z) ≥ distance(C, B) − distance(z, B) ≥ d − (d − t) = t.
```

Equality forces *C* and *B* to be a minimum pair too. If *C* had a lower
index than *a*, that pair would have been chosen first. Thus *A* wins
within its group. The same argument using *A* shows that *B* wins within
the other group. A lower index than *b* there would yield an earlier pair
with *A*, after sorting the indices. The two groups exhaust the templates.

Just before flipping *i*, *A* wins, by the tie rule if needed. Just after,
*B* wins strictly against *A*. The two images differ only at *i*. Any fixed
set that omits *i* sees the same input twice and must fail at least once.
This proves the claim for each varying position. Repeated templates and
an empty set of varying positions are allowed.

**How many template pairs are needed?** Draw one edge between the two
chosen indices for each position, merging repeated edges. These edges
form a forest. Otherwise choose the largest triple on a cycle and a bit
that chose this edge. The rest of the cycle connects templates differing
at that bit, so some earlier edge on the cycle crosses it too. That
contradicts the minimum rule. For ten templates at most nine distinct
pairs suffice. Our 35 witnesses use all nine. This bounds the number of
template pairs used by the construction, not the number of input pairs.

**Why distinct labels matter.** Gemini Neon Extra High challenged the
extension to multiple templates per class. Consider the four
(template, label) pairs `(00, 0)`, `(10, 0)`, `(01, 1)` and `(11, 1)`.
Every input exactly matches one template. The high bit changes the winning
index, yet the label is always the low bit. A theorem for template indices
alone cannot establish the same minimum for pooled labels.

## Consequences for this circuit

The exact mask is `0x7c7c7c7c3c3c343c`. Every byte contains an essential
pixel. Even a **single** whole-byte deletion must change an answer somewhere,
however well it scores on a sample. The compiler may select the 35 bits
and corresponding template bits in any common order, then count differences.
The actual numerical distances can change by a common input-dependent offset.

Each witness also gives 2²⁹ disjoint pairs by assigning the 29 constant
positions identically on the two sides in every possible way. Omitting a
necessary pixel therefore forces at least 2²⁹ disagreements among 2⁶⁴
images. Pairs for different pixels can overlap. This worst-case statement
does not estimate the frequency of errors on handwriting.

The theorem assumes unit costs and a fixed priority among classes. It gives
no minimum for adaptive queries, learned features, linear combinations,
circuit area or latency. Measuring those costs requires a separate experiment.
This is an exact simplification from the templates alone. No hardware
feedback or claim of historical priority is needed.

## Reproduce offline

From the repository root with Python 3.10 or later, run

```sh
python3 -B -m pulse.support
python3 -B -m pulse.support --emit | cmp - pulse/support.json
python3 -B -m unittest discover -s tests -p test_pulse_support.py -v
```

[The compiler](support.py) constructs the witnesses by taking other
differing bits in increasing order. The checker independently inspects
each column and scores each image one bit at a time against every original
template. The first pair above is `0x1c3020383c343c1c` and
`0x1c3020383c343c18`. JSON values are unsigned integers and require
exact 64-bit parsing. [Tests](../tests/test_pulse_support.py) try every
projection of every ordered triple of three-bit templates, as well as
ties, duplicate templates, the high bit and corrupted proofs. No design,
validation or official test examples enter the proof.
