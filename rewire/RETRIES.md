# Does careful selection buy anything over asking again?

Post hoc check on the 33 usable failures in the [fresh probe experiment](PROBES.md). The original comparison gave the new method a second opportunity and extra host work. It cannot isolate the value of greedy selection. We therefore compared it with random retries, holding the 2,000 settings fixed. A retry draws a uniformly random set of twelve distinct starting points. Retries are independent and can repeat. We analyze only the ability to get 24 distinguishable graphs. We do not compare the resulting target difficulty or rerun hypothetical random jobs.

For each failed draw with enough distinct full graphs, we counted every successful twelve-element subset. There are 225,792,840 possible subsets. Each point partitions the graphs by the output on its row. Taking a new point refines the current partition. Keep the number of partial selections reaching each partition at each cardinality. Once the partition has at least 24 blocks, every completion to size twelve is good. Add its known binomial multiplicity and stop following that branch. At the end, require successes and failures to exhaust all subsets. The [code](retries.py) keeps all partitions distinct up to renaming their blocks. [Counts by case](retries.csv) · [Totals](retries.json).

If p is the exact fraction of successful subsets and k is a retry allowance, the probability of at least one success is 1 − (1 − p)^k. Summing across these 33 failed jobs gives the expected number recovered. Rounding occurs only after counting. The greedy algorithm scores all remaining inputs at each step. If it takes d steps it spends 32 + 31 + ... + (33 − d) scores, then fills unused positions. We grant one full random set per score of a candidate partition. This is a measure of search effort, with the same graph pool. It does not equalize wall time, memory traffic, random number generation, input observations or circuit costs. A complete random set can cost more to score than one incremental change.

| Policy | Expected recoveries among 33 |
|---|---:|
| One extra random set | 19.4441 |
| Up to four | 29.1968 |
| Up to 83 per failure, a common cap of 2,739 total | 32.9803 |
| Allow each case exactly its observed greedy scoring budget, 2,751 total | 32.999932 |
| Greedy, actually observed | 33 |

The last random budget uses hindsight about the greedy algorithm. The common cap avoids per-case hindsight. Under the matched caps, stopping at the first success would use about 92.73 random set scores in expectation. The chance of recovering all 33 with independent retries is about 99.9932%. The control can cheaply detect the other 37 failures from their graph pools before trying any subsets, just as the greedy algorithm did.

## Why the hardest case is small enough to inspect by hand

In case 107, exactly 24 different graphs appeared. Every pair has to be separated. For each pair write down all points where the two maps disagree. We must hit every such list. Remove duplicate lists and any list containing a smaller required list. Just five disjoint groups remain.

    {7, 13}   {4, 18}   {1, 14, 23}   {17, 24}   {28}

Any acceptable probe set contains a member of each group. Five points suffice and fewer cannot work. Greedy chose seven, starting with 0 and then 7, 2, 1, 17, 4 and 28. Thus it is demonstrably suboptimal for the number of distinct starting points needed. Inclusion-exclusion over the five groups gives 10,458,030 successful twelve-point sets, or 4.6317%. This independent calculation checks the partition count for every case with exactly 24 graphs.

**Conclusion.** Giving the generator another opportunity was effective. These data give little reason to choose the greedy policy over bounded random retries on a search-effort basis. For expensive real-world observations, scoring every possible input might itself be impossible. Here the host already has a complete model of all the candidate graphs.
