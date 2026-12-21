# Pilot before opening new operations

21 December 2026 UTC. One Apple M4 Pro Mac, 24 GiB, 12 CPU cores, macOS 26.7.4, about 7 GiB free. No external compute. Pilot program in this revision and its raw logs are development evidence. The subsequent freeze fixes the exact policies before the evaluation root is drawn.

* The first logic used 2,222 cells, 513 registers and 16 embedded memories. A first four-generation case cost 81,429 deployed cycles using live parents, 74,800 with temporary tables compiled from ordinary data. Hypothesis revised. It is cheaper to compile the whole candidate than to make every state call virtual.
* Added vector composition with a resident table on either side. A direct three-edge proof timed out at 90 seconds. A separate RAM shadow equality and combinational table check passed. The mapping cost 2,547 cells, above the original 2,400 limit. Explicit multiplexers took 2,474. With wide LUTs disabled the same design fits in 2,307 cells, 513 registers and 16 blocks, minimum 78.13 MHz on three routes. The proof observes one extra wire. Deployment omits it. The address mutation still fails. These results supersede the four-operation interface in the protocol, for all competitors.
* Eight all-permutation development lineages, 32 service sequences per generation. The temporary-table baseline won all eight against both inherited implementations. The vector path saved time relative to its own disabled calls but lost to the simpler scratch program. Looking only at its ablations would give the wrong economic answer.
* Pilot decision. Separate instrumentation for factorial causal masks from production code that knows all parents are hot. Give the permanent programmer the corresponding cold reload and scratch-only alternatives. Reassess all contenders on the development examples. Reusing the development set for this optimization is intentional. Hold out the non-permutation jobs and sample seeds.

## Final pilot and prediction before the draw

The production pair took a different approach. Both wrote the trial directly into scratch and tested it there. Only the hot path reserved permanent addresses for old functions. After the first eight reruns (eleven programs), it beat cold reload by 433 cycles each time. Added a twelfth program that leaves the result in a predetermined fixed address without copying. Rebuilt everything, checked cold programs cannot read leftover data and repeated all eight. Hot won again by 433 over cold each time. The home address reduces writes, but makes indexing dearer. The final pilot is the selection set. Both teams may select from the same frozen binary. All twelve use one unmodified programmable core.

For search with g prior slots, let C(S) be cycles from the checkpoint through emission, enabling only subset S of prior calls. Write D(S) = C(empty) − C(S). In all eight development cases, for **every** nonempty S,

    D(S) − sum_{i in S} D({i}) = sum over trials using two distinct parents both enabled in S of (51 + 24 n)

for the scalar program. Here n is the number of demonstrations actually evaluated by that proposal, 1 through 12. For the vector program the prediction is zero. The latter still uses inherited functions. This is an empirical prediction specific to the compiled programs. We will count every miss. A local two-operand effect gives a strong rival explanation for apparently increasing returns. A wrong answer contributes as readily as a right one.

Across these eight pilot lineages the largest sample SD of the newest-parent fractional contrast over stages and programs was 2.99 percentage points. At 64 independent primary lineages, a normal planning approximation gives a half width near 0.73 points. This is a precision target for exploration. The pilot is small and the new family differs. Use 32 further lineages per stress condition. Budget 400,000 cycles per deployment, over four times the highest hot pilot cost. One local job at a time.
