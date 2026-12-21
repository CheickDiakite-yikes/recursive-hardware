# What the fourth replacement can hide

Mathematical note, 21 December 2026. These are arguments for a particular discrete model. The proofs below are subject to review. Computational checks are separate.

## The rules

Each distinct word has four letters and a positive weight. A press prints one free letter or one purchased substring. A dictionary has k slots. A word is printed separately using as few presses as possible, with a fresh parse after each change. We minimize weighted presses. The private start holds any k heaviest whole words. We assume at least k distinct words. A swap removes one entry and inserts one other entry. Radius means the fewest starting entries missing from **any** strictly cheaper dictionary. Loss means the smallest peak excess over the start on any one-swap path to a strict improvement. When there is no improvement we leave both undefined.

The support of a pair counts **distinct words** in which it occurs. Multiplicities do not change support. A shared stamp helps at least two distinct words. A stamp confined to one word can be upgraded to its whole word. Duplicates after upgrading may be dropped and empty places padded with distinct whole words. This preserves or decreases cost and can be done without increasing distance from the private start. Private upgrades keep the shared stamps fixed.

For a fixed set of shared stamps, compute the cost of each word. Its remaining saving if purchased whole is its weight times its current press count minus its weight. Buy the largest such savings. To compute radius, enumerate how many restored whole words come from the start and take the largest savings separately from the two lists. Whole words are independent because their lengths are equal.

The reduced state graph also suffices for a **peak ceiling**. First project each entry individually to itself if shared, otherwise to its containing whole word. Neighboring projected sets lose at most one element and gain at most one. Starting from a padded superset of the first, maintain a size-k superset of each successive projected set. If a new member is missing, evict one outside the new set to make room. A superset can only lower the cost. This argument need not preserve monotonicity from one state to the next. We verify claimed monotone paths directly.

## 1. Two words per pair

**Theorem 1.** At pair support at most two, an improvement, if one exists, occurs within two swaps. This holds for words of length four **and five**. The bound is tight for both.

For length four, a pair can be used twice in one word only in its square. Only one distinct word is that square. So any purchased pair saves at most three presses summed over one copy of each word. For length five, a pair is used at most twice per word, and a triple at most once. Both save at most four presses across two words. Call the stamps in these bounds short. No short stamp fits beside a longer purchased stamp in one printing.

In an improving parse take the p short stamps together. On the words using them their unweighted saving is at most (length minus one) times p. Each word can save at most length minus one presses per copy. Under these limits the largest weighted saving fills the heaviest words first. Thus buying the p heaviest affected words whole, or all of them if fewer, matches or beats the short stamps. Retained starting words use their own whole stamp. Fill any vacant slots with whole words and print them by their own stamp before grouping.

Now every word uses at most one purchased stamp. Assign each nonretained word using such a stamp to its chosen new stamp. Charge each new stamp the discarded starting entries for its assigned words. There are at most two because every stamp contains a pair. Unassigned discarded entries each form a separate deletion. Each group has net slot change +1, 0 or -1. Match opposite changes, leaving balanced groups alone. Each resulting exchange discards at most two originals. The assigned printings have additive savings across the exchanges, so one balanced exchange wins. Reoptimizing can only help.

For length four use ABCD and ABCE seven times each, FGHI and FGHJ five times each. For length five use ABCDE and ABCDF seven times each, GHIJK and GHIJL four times each. Set k = 2. No single stamp can replace a discarded heavy word at a profit. Buying the two shared prefixes wins. The checker enumerates the full dictionaries.

## 2. A sharp constant when all weights agree

**Theorem 2.** With equal weights, regardless of support, if improvement is possible then **at most five swaps suffice along a path that never gets worse**. Five is necessary. When at least three distinct words are outside the starting dictionary, four suffice.

Normalize weights to one. Write m for the number of distinct words and h = m - k. Consider an improving dictionary with p proper stamps, after private upgrades. The h + p uncovered words must save more than 3p presses compared with spelling them out. Each can save at most two. Hence 1 ≤ p < 2h. Some proper stamp contributes at least four units of saving in this parse.

If one stamp can give four units on at most h + 1 words, take a smallest such collection. It contains at most four words. By ties move all but at most one of them outside the resident whole words, keeping one resident to exchange for the stamp. If none is resident just drop any resident. There are enough whole words outside the collection to keep k - 1. The resulting gain is positive and at most four swaps were used. This handles h ≥ 3. At h = 1 the only possibility is p = 1 and the same argument works.

Suppose h = 2 and the shortcut fails. No stamp contributes four units on any three words. A stamp contributing four must therefore be a pair t used on four different words, with no double use. With p = 2, all four uncovered words use t. To exceed six, at least three must also use the other stamp u. Only tu and ut can do so, impossible.

With p = 3 all five uncovered words must save two each. At least four of them contain t in a two-pair printing. Both other stamps u and v must be pairs. One other pair could form only tu and ut with t, and a triple cannot fit beside it. The four possibilities are tu, ut, tv and vt. The fifth cannot be uu or vv, since that pair would reach four units on three words. It is uv or vu. Start by leaving tu and ut outside the dictionary via at most two neutral whole-word swaps. Replace tv with t and the fifth word with u. These moves save three then six units on the uncovered words, exactly paying for the missing whole stamps. Replace vt by v. Ten units beat nine. The whole path has at most five swaps.

For sharpness take t = AA, u = BB and v = CC. Start with the five words above including uv. Add DEFG and HIJK as spare words. The only shared proper stamps are t,u,v. One of them can earn at most three on three uncovered words. Two can earn at most six on four. Three need to earn ten on five, which forces all five initial words to be uncovered. Hence radius five for this particular tied start. This example also explains why a large radius alone does not demonstrate a need for a temporary loss.

## 3. How large can a prize behind a complete replacement be?

**Theorem 3.** Suppose k > 1 and every improving dictionary replaces every entry. Let A be the starting saving relative to spelling every word with letters. The maximum improvement G obeys

    (k - 1) G ≤ 2A / 3.

Choose a winning dictionary and fix its parsings. Credit each use of a stamp of length l with l - 1 units times the word weight. The credits sum to A + G. Removing a least credited stamp loses at most (A + G)/k, since all its uses can be spelled out. Add the heaviest original word back. It was absent, so doing this saves at least its weight, which is at least A/(3k). By hypothesis the resulting dictionary cannot improve. Rearranging proves the inequality. This also applies to a nearest winner at radius r > 1 with k replaced by r and A by the initial saving of the discarded entries. The retained whole words always print themselves. For length L the coefficient 2/3 becomes (L - 2)/(L - 1).

A complete replacement can require a large loss, but its relative reward must shrink. This constraint applies at every pair support. It is a reason to distinguish complete replacement from a proportional benefit.

## 4. One instance forces both a complete replacement and a large loss

**Theorem 4.** For every even n ≥ 320 there exists a four-letter instance with k = 9n/2 slots, pair support at most three and weights in {9, 11, 12}. It has a unique improving dictionary. It changes every entry and saves one press. Every single-swap path to it loses at least

    3 ceil(n/12) - 2 ≥ k/18 - 2

presses at some point. Here the alphabet grows with n. Together with Theorem 3 the relative prize has optimal order 1/k for this complete-replacement question.

### A graph with an expensive halfway cut

Start with a cycle on n labelled vertices and add a uniformly random perfect matching. Parallel edges are allowed. The graph is connected, cubic and loopless. We show that some such graph has at least ceil(n/12) crossing edges at **every** bisection.

A bisection with j changes of side on the cycle has at most 2 C(n,j) possible labelings. For any fixed balanced labeling, the probability that l matching edges cross is at most C(n/2,l) 2^(n/2) / C(n,n/2). To see this, fix the matching and uniformly shuffle the balanced labels instead. Choose the crossing pairs. Each pair, crossing or not, allows two labelings before we impose balance. A union bound followed by the binomial convolution bounds the probability of a bad bisection by

    2 · 2^(n/2) · sum_{r < n/12} C(3n/2,r) / C(n,n/2).

In the sum, multiply by (1/17)^r and bound the resulting series by (18/17)^(3n/2), then compensate by 17^(n/12). The sum is below 2^(15n/32) because 18^144 < 2^45 · 17^136. Also C(n,n/2) ≥ 2^n/(n+1). Thus the probability is below 2(n+1)·2^(-n/32), less than one at n = 320 and decreasing thereafter, since (322/321)^32 < 2. This is an existence argument. It does not certify a particular large graph.

### Encoding the graph

Give each vertex a fresh letter and each edge its own fresh marker letter, including parallel edges. For each incidence of vertex i with marker j use iijj. Add jjjj once for every marker. These 9n/2 distinct main words have weight 12 except for one incidence of weight 11. Add 2n spare words of weight 9, each made of four fresh letters. All main words form the unique best private start. The only shared proper stamps are double letters. A vertex touches three incidence words. A marker touches two incidences and its square.

Select x original and y marker stamps. Let c count incidence words with just one end selected. There are (3x + 4y - c)/2 main words with both ends selected, counting marker squares. In units of saving, value each released private slot at 27, the price of a spare, even if too few spares remain. For an ordinary main word, releasing it loses 36, 24 or 12 units with zero, one or two selected ends. Allowing it to stay gives net credit at most 0, 3 or 15. The exceptional incidence raises these bounds by 0, 2 or 1. Each selected stamp costs 27. Consequently the gain satisfies

    G ≤ 15(3x + 4y - c)/2 + 3c - 27(x + y) + 2
      = -9x/2 + 3y - 9c/2 + 2 ≤ 2 - 3c.

The last inequality uses 2y - 3x ≤ c, by counting selected marker ends on incidences. With any nonempty proper selection the subdivided graph is connected, so c ≥ 1 and the gain is negative. With no shared stamp, private upgrades suffice. With all selected, exactly 2n slots remain. A spare saves 27 while restoring any main word saves at most 12. The unique best completion uses all spares. It costs 126n - 2, compared with 126n - 1 initially. Replacing any spare by a fragment of it also loses at least nine. This proves uniqueness including dominated stamps.

Every path to a win must pass through x = n/2, even with detours. Each original edge across that cut forces at least one crossing incidence regardless of its marker. Hence c ≥ ceil(n/12) there. This proves the loss bound. The [earlier construction](../crossing/BOUNDARY.md) used different examples for the two properties. Its proportional-reward claim concerns a different question.

See [the greedy-resistant construction](HARD.md) for a simultaneous result that forces every forward greedy start, plus a lower bound allowing extra slots and simultaneous writes.

## Scope

These arguments describe exchanges and intermediate costs. They do not bound how long an algorithm takes to compute an answer or require hardware to install an inferior configuration. A designer may plan in scratch memory and commit several entries together. A four-byte word in the EPFL test has only 256 possible letters. The asymptotic construction does not fit that alphabet for arbitrarily large n. No theorem about processor compounding follows.
