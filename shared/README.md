# When does a shared instruction pay?

[Working paper](../output/pdf/shared.pdf) · [Interactive replay](replay.html) · [Proofs](WEIGHTED.md) · [Reproduction](reproduction.md) · [Claims](claims.csv) · [Reviewer objections](reviewer.md)

A simulated processor used its first invention while choosing the next one. Its next search finished **1,408 cycles earlier**. The same successor was already present in the original plan. It reduced deployment cycles by **0.614%**, missing our 1% requirement. These are measured guest cycles for one lineage. We have no evidence here that repeated redesign outperformed a strong fixed implementation.

## A test that can eliminate search

Take independent three-operation blocks. One dictionary slot buys a repeated pair or an entire block. Either pair saves one instruction in a block. Its own triple saves two. The compiler can decide where to use each definition. Give each block its execution count as a weight.

For each pair, sort the weights of the distinct blocks it appears in, lightest first. If every weight is at least the sum of the earlier ones, that pair can be deleted without sacrificing the best score at **any** budget. If any pair violates this condition, **some** budget benefits strictly from sharing. For equal weights, the threshold is a third distinct use.

Consider blocks ABC, ABD and ABE of weights 4, 3 and 2. Their shared AB earns nine. The best private triple earns eight. If the weights were 5, 3 and 2, AB could safely be eliminated. The distinction matters because support count alone cannot resolve the general weighted case.

* [ONSET](ONSET.md) proves the unit-weight criterion, an exact simultaneous curve under sparse supports and a collision limit that accounts for dependent adjacent pairs.
* [WEIGHTED](WEIGHTED.md) gives the converse, a price certificate, the random weighted limit and closed forms. The model predicts that sharing helps most often near a budget fraction of 0.283, but the mean gain peaks near 0.197. These are results in a specific sampling model. The relative gain vanishes in its sparse limit.
* [FOUR](FOUR.md) and [DEDUCTIONS](DEDUCTIONS.md) address mixtures of longer blocks, missing diminishing returns, growing lookahead and sharp greedy bounds. The same limiting constant for four operations occurs in earlier compression work. See the [prior-art objection](../research/prior_art.md#shared-definitions-token-dictionaries-and-collision-laws).

These are mathematical drafts. No claim of priority, independent proof review or general compiler optimality is made.

## Which claims survived intervention?

| Question | Result | Important limit |
|---|---|---|
| Can a greedy rule fail even with optimal placement? | All 2,925 portfolios gave a unique optimum of 102. Each greedy step was unique and the final plan scored 75. | Designed example. Unrolling and combining adjacent XORs shrank a 408-cycle advantage to four. |
| Does deleting redundant pairs speed up exact selection? | The simple support rule won 77 of 80 fresh comparisons against general branch and bound, median ratio 1.190. | The full weighted rule beat that cheaper rule on just three. |
| Does the learned instruction actually run during design? | It retired 172 times by the last of 56 logged scores. Both arms had identical portfolio traces. | The subsequent design did not pass the deployment gate. |
| Does the hardware survive a different algorithm? | Five faster programs had zero literal matches. Repeated-register binding and commuting addition recovered 960 cycles per program over eight tasks. | A matching policy can change the answer. |
| Is redesign more useful than keeping the old set? | With 20 fresh tasks, replacement saved 2.06% versus 0.85% for the inherited pair at 25 MHz. | The three active fixed shifts saved 2.92%. A fixed two-shift clone tied the replacement. |
| Does this ranking depend on timing? | Under each design's achieved frequency the replacement beat the four-shift control on 10 of 12 new layouts. | A placement estimate cannot establish board performance. |

## Inspect and reproduce

Open [replay.html](replay.html) locally in a browser. The green and blue steps come from event logs. Drag the cutoff, inspect each score, flip the faulty bit and compare clocks. Changing the cutoff demonstrates sensitivity. It does not define an ex post success criterion.

From the repository root, run the following commands. The static audits use only Python. The live demo also requires the pinned hardware tools.

```sh
make shared-all
make shared-live
make shared-full shared-compare TAG=checkout
make transfer-full migration-full TAG=checkout
make shared-native TAG=checkout
```

Use a fresh tag for a fresh run. The original studies, scripts and data remain available. The [command ledger](reproduction.md) describes dependencies, exact sequencing, raw data, local protocol commits, deviations and comparison checks. No external compute is required after installing the tools.
