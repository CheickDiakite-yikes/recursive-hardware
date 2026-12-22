# How far can the counterexample sit from a tie?

A win of one press can disappear in a transcription error. We therefore
asked for a large saving and a large temporary loss at the same time.
Let G be the gain at the target, L the least peak excess over the starting
price along any one-spare route to it, and g = min(G,L). Normalize by
the starting bill. In coverage use the starting covered weight and reverse
the sign of changes. Assume G > 0.

The [516 example](README.md) has G = L = 3. It attains **1/172** in the
dictionary and **1/168** in coverage. A repeated piece beats the first
ratio. The [852 example](examples.json) has G = L = 6 and attains **1/142**.
Each is sharp in its stated uniform family. We also bound what a particular
argument can certify in a larger family, leaving open whether another
bottleneck can do better.

## Actual loss in the uniform family

Use the eight edges of the complete graph on A through E except AB and
CD. Each has weight w. Give each vertex bonus b and each of the three
isolated columns bonus M > 0, with 0 ≤ b ≤ M. For the dictionary use the
same words as before, so each lowercase word weighs M/3 and each tagged
outside word weighs b. Delete zero-weight outside words if needed.

Here G = 3M + 5b − 8w and w < M. Starting coverage is 24w and the
starting bill is 8w + 4M + 20b = 40w − 8M + 4G. If L = 0 the result is
immediate. Otherwise follow one of the two routes below. A single letter
means the doubled stamp, AC means AACC, and 1 through 3 are the lowercase
whole words. A slash separates the stamp removed from the one installed.

| Range | Steps in order | Maximum excess including the start |
|---|---|---|
| 2w ≤ M | /1 AC/A AD/2 AE/3 CE/C DE/E BC/D BD/B BE/ | max(0, 7w − 2b − 3M) |
| 2w ≥ M | /A AC/C AE/1 CE/E AD/2 DE/D BC/3 BD/B BE/ | max(0, 3w − 2b − M) |

For the first route the initial four moves each leave the bill at or below
the start. After CE/C each subsequent swap reduces excess by b, and the
last deletion ends at −G. For the second route b > (8w − 3M)/5 ≥ 2w − M.
The first swap costs w − 2b above the start. AE/1 brings this to
3w − 2b − M. Later paired swaps change it by 2w − M − b or less when
measured at the corresponding peaks. The [rational checker](margin.py)
regenerates every step and compares affine prices at all vertices of the
two parameter ranges split at zero excess.

Since L > 0, the relevant peak expression is positive. Hence

    7g ≤ 2G + 5L ≤ min(w, 19w − 9M).

Indeed substitution gives 19w − 9M for the low range and M − w for
the high range. It follows that 24w ≥ 168g. Also 9M ≤ 19w − 7g, so

    40w − 8M + 4G ≥ (208w + 92g)/9 ≥ 172g.

Equality forces w = 7g, M = 14g, b = 3g. The exhibited paths and lower
cut establish equality there. The word example scales g to 3 for integer
frequencies.

## An attack that improved the example

Gemini suggested replacing each outside word like AAmn by AAAA. A single
slot then earns two presses a copy. Keep the same five vertex bonuses
by halving those frequencies. More generally, each tagged word can be
either version. Use the same b as before for the saving per vertex, so
a repeated word has weight b/2. The shared stamps remain exactly the same.
For example AAA occurs only in AAAA and projects to that whole word.
The two schedules above keep exactly the same excesses.

The new starting bill is at least 8w + 4M + 10b = 24w − 2M + 2G.
Use the bounds on w and M above to get

    24w − 2M + 2G ≥ (178w + 32g)/9 ≥ 142g.

Equality is attained for w = 42, M = 84 and b = 18. Use three lowercase
words of weight 28 and five repeated words of weight 9. There are 65 legal
stamps. The job costs 852 at the start and 846 at the only better
destination. The minimum peaks at zero, one and two spares are 942, 858
and 852. The lower bound follows from the [516 proof](README.md) by
doubling all its excesses. The original bills do not double. We checked
both cuts again on the full stamp universe. This improvement invalidates
extension of the tagged 1/172 ratio to repeated outside words.

## Limit of the two-vertex argument with nonuniform weights

Allow any eight distinct nonloop edges on five vertices, arbitrary
positive row weights d[e], nonnegative vertex bonuses b[v] and three
isolated bonuses m[j]. Use the maximal overlaps from the construction.
Let D = sum d. Use a common M at least as large as every outside slot
credit, including all 3b[v] for the dictionary. Then

    G = sum b + sum m − D.
    H(S) = M − sum(v in S) b[v]
           + sum(e) min(0, d[e] (3 − |e intersect S|) − M),     |S| = 2.

Every path first reaches two shared vertices and has loss at least H(S)
there, by the slot argument. Write a = min(G, min H). We bound **a**, not
the true g, which could be larger.

Every such graph contains a five-cycle. If the missing pairs are AB and
CD use A C B D E A. If they are AB and AC use A D B C E A. Give the
cycle edges weight t[e] = 1/2 and all others zero. The sum of weights at
every vertex is one. Add G and the weighted H(e) for the cycle. Every
vertex bonus cancels. In each cut replace the internal term by d[e] − M,
keep the terms for crossing edges, and drop the nonpositive terms on
disjoint edges. The total cut weight crossing any edge f is 2 − 2t[f].
Since sum m ≤ 3M,

    (7/2) a ≤ U = 3M − sum(e) (1 − t[e]) ( d[e] + 2 max(0, M − 2d[e]) ).

At all d[e] = M/2, U = D/16 and 48U = 5D − 8M. Moving any one weight
away only increases both D/16 − U and 5D − 8M − 48U. Indeed the expression
in parentheses has slope −3 on the left and 1 on the right, and
1 − t[e] ≥ 1/2. Thus 168a ≤ 3D, the starting coverage. The starting
dictionary price is D + 4 sum b + (4/3) sum m = 5D + 4G − (8/3) sum m.
This last identity is for single-use tagged words. Their starting bill is
at least 5D − 8M + 4G ≥ 172a.

For mixtures of tagged and repeated words, the starting bill is at least
D + 2 sum b + (4/3) sum m = 3D + 2G − (2/3) sum m. By the same slopes,
40U ≤ 3D − 2M with equality when all weights equal M/2. Hence the bill
is at least 3D − 2M + 2G ≥ 142a. The uniform examples attain the bounds
for this certificate. The checker uses all 45 labeled graphs.

## A failed attempt to go farther

A restricted solver experiment searched for a larger margin by allowing
only limited missing endpoints. It proposed an assignment whose unrestricted
coverage problem has 35 better endings and a completely safe route. The
[regression test](../tests/test_eighth.py) reprices its 65,536 subsets.
A wider query timed out after 45 seconds. Neither licenses a claim of
optimality over arbitrary weights, graphs or move bottlenecks.
