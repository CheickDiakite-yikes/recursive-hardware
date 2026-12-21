# The curious case of six letters

An extension of [the four-letter analysis](PROOF.md). The forest argument and the key six-letter example originated in the requested Gemini Neon Extra High audit in Antigravity. We restate the reasoning here, including a derivation of the bounds and a separate computer check. This is a draft. The automated critique is not peer review.

Let L ≥ 3 be a common word length. Let R(L) be the largest possible radius of a strict improvement from a best private start over **improvable** instances at pair support at most two, with positive weights, arbitrary budget and arbitrary finite alphabet. Write zero if none exists. As before, radius counts replaced entries.

| Word length | 3 | 4 | 5 | 6 | 7 |
|---|---:|---:|---:|---:|---:|
| R(L) | 0 | 2 | 2 | **6** | 2 |

The support bound stays the same all the way across. A longer word can make a hard case disappear. More generally R(L) is finite and at most (L - 2)². At support three, for **each fixed L ≥ 4** there are arbitrarily large dictionaries that must be replaced in full. Thus the boundary between a uniform finite radius and an unbounded one survives the change of length.

## A forest for support two

Among better dictionaries of size k take one with the fewest proper stamps. Fix a shortest printing of every word, assigning useful occurrences to that printing alone. A proper stamp used on only one word can be replaced by that word. An unused stamp can be replaced by an absent whole word. Both contradict minimality. Every proper stamp therefore serves two distinct words. Draw it as an edge between them, even if it prints more than once on either. A word printed with an edge has no whole stamp present.

A component with e edges and v ≤ e vertices can be bought whole using at most e slots, which again contradicts minimality. Pad with whole words and reparse if necessary. So each component is a tree with e edges, e + 1 words and b ≥ 2 leaves.

Let u(w) be the number of presses saved on **one copy** of w. The sum of u over a component must exceed (L - 1)e. Otherwise buy its e heaviest words whole. With u(w) ≤ L - 1 and that total limit, the heaviest e give at least the weighted saving. This contradicts minimality too. Each word uses at least its degree in presses and at least two presses, hence

    (L - 1)e < sum u(w) ≤ L(e + 1) - 2e - b,
    e + b ≤ L - 1,    e ≤ L - 3.

For L = 3 no tree can remain. For L = 4 or 5 see [Theorem 1](PROOF.md).

### How to charge whole slots

Discarding every old whole stamp printed by a component would overcharge words that were never in the starting dictionary. Instead split each tree at the vertices outside the start. For each connected part on v old vertices, group its v discarded whole entries with its v - 1 internal edges and its h edges to outside vertices. The net slot demand is h - 1. An edge between two outside words is a separate group demanding one slot. Each purchased new whole word likewise demands one and each unserved discard releases one.

On every outside word, each edge gets credit only for the disjoint pieces it actually printed. Those pieces can always be printed by themselves with free letters filling the gaps. Inside each old group all assigned edges move together. Thus any collection of groups realizes at least its assigned gain. Their gains sum to a strict improvement. Every releasing group releases exactly one slot. Attach enough such groups to each demanding group to balance it. At least one resulting exchange, or an already balanced group, wins.

No group discards more than L - 2 old entries. No demand exceeds L - 3 for L ≥ 4. Hence an improving exchange drops at most (L - 2)². A sharper estimate for h ≥ 2 follows because the h outgoing edges lead to separate branches, each with a leaf. Thus b ≥ h and e ≥ v - 1 + h, so v ≤ L - 2h. Such an exchange drops at most

    L - 2h + (h - 1)(L - 2).

### Why length six is different

At L = 6, e + b ≤ 5 implies that every tree is a path. Three leaves require at least three edges. Every releasing group drops at most four, while a demanding group drops at most two and demands just one. Six is an upper bound.

Here is a witness with six slots and eight words. No adjacent pair appears in more than two different words. The six heaviest words are the unique private start.

| Multiplicity | Words |
|---:|---|
| 11 | ABCDEF, DEFGHI, JKLMNO, MNOPQR |
| 9 | ABCABC, GHIGHI |
| 8 | JKLJKL, PQRPQR |

The first chain releases one slot when its four words become three stamps. The second chain spends that slot. All six triples ABC, DEF, GHI, JKL, MNO, PQR together print every word twice per copy. The best press counts by exact distance are **158, 159, 160, 161, 158, 159, 156**. The [counting check](math.json) accounts for all 622,614,630 ways to choose six of the 90 stamps. It enumerates shared subsets, solves each word's private choices, combines them by number of slots and retained originals, and verifies every binomial count. It does not assume that a shared pair is dominated by its triple.

A small hand check is also possible. Every shared substring lies inside a single three-letter block. Upgrading a shared pair to that block cannot disrupt any other shared block. Multiple upgrades to the same block can be merged, then padded with whole words. Upgrade private fragments first. This leaves at most 14 choices. The [second checker](verify.py) tries every one of the 3,003 six-entry subsets of those choices.

### Seven letters

Every edge of a tree with e ≥ 2 meets a vertex with at least two incident stamps, so its length is at most five. A leaf using only one stamp type of length 2 through 5 saves at most four on seven letters, repetitions included. Every other vertex saves at most five. Thus the sum is at most 5(e + 1) - b ≤ 5e + 3 ≤ 6e when e ≥ 3. For two edges the middle can save at most four unless both stamps tile all seven positions in two presses. If they do, their lengths are 2 and 5 or 3 and 4, and the two leaf savings together are at most seven. Either way the total is at most twelve. Only single edges remain. Balanced exchanges drop at most two. [The tight examples](math.json) complete the table.

## Why support three stays unbounded

Use letter blocks whose letters are all different, with disjoint alphabets across blocks. Use fresh letters for separators and for every spare. A stamp crossing a block boundary is private, since each boundary pair occurs in only one word. Upgrade private fragments first. Every remaining shared stamp is internal to one block. Upgrade to that block, merging any duplicates. This never increases distance from the all-main start. For the following radius proofs it suffices to rule out any closer winner in this reduced form.

For L = 2r ≥ 4 use n ≥ 3 blocks A of length r on a circle. For each block A and its successor B, include AA and AB, each of weight W = 2(2r - 1), except one AB of weight W - 1. For L = 2r + 1 ≥ 7 insert a unique separator in each word between the two blocks and take W = 2r, again with one incidence reduced by one. In both cases use 2n slots and n spares of weight four. Each internal pair has support three.

A spare earns P = 4(L - 1). With no, one or two ends available, releasing a whole word loses respectively (L - 1)W, (L - r)W or (L - 2r + 1)W. Give credit only for positive P minus loss. Without the exceptional word the three credits are 0, 0, P/2. The exception raises them by at most r + 1, and raises double credit by exactly L - 2r + 1. For s blocks, e internal words and c crossings we have 4s = 2e + c. Thus

    G ≤ P e/2 - Ps + (r + 1) = -Pc/4 + (r + 1).

A nonempty proper selection cuts at least two edges and loses strictly. With every block selected the spares are strictly better than restoring main words, and omitting one costs more than the one- or two-press gain. Empty selection cannot improve. This proves the radius claim.

Length five needs a different construction. Make n triples A and n pairs B. Connect each A to B at the same and next index cyclically by a word AB of weight 12. Include one word Axy of weight 10 per A and one BzB of weight 10 per B, with one BzB reduced to 9. Letters x, y and z are fresh at every occurrence. There are 4n slots and 2n spares of weight eight. The slot price is 32. For x selected triples, y selected pairs and e edges selected on both sides, put a = 2x - e and b = 2y - e. Credits on the AB words are 20 on double, 8 on A-only, zero otherwise. The extra words give 12 per selected vertex plus at most two for the exception. Hence

    G ≤ 20e + 8a + 12(x + y) - 32(x + y) + 2 = -2a - 10b + 2.

A nonempty proper selection has a + b ≥ 2. Selecting everything plus all spares wins by two. Restoring even one main word in place of a spare loses at least twelve. This completes the unbounded side. The growing alphabets and equal slot prices matter.
