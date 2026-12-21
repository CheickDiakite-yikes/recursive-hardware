# What the processor is allowed to choose

A new candidate is an odd distance s in 1,3,…,15. For each of 32 sites j the denoiser predicts the majority of x[j−s], x[j] and x[j+s], wrapping indices modulo 32. The instruction consumes a noisy word and its clean reference and returns the Hamming loss. The noisy data are not made by applying one of those eight candidate filters. No earlier answer is a required operand. The instruction is useful for training or evaluating a model given a reference, not for returning a restored image.

The guest screens all eight topologies on the first eight examples and keeps two. It scores those on the remaining 88 examples and adds the first scores back in. Ties use the smaller distance. Each batch takes exactly 240 example evaluations. An independent full search on the host measures selection regret. The same clean labels never reach the guest for held-out evaluation. In a stream each winner can only affect the next batch. Code generation is external and the set of possible hardware images is built ahead. We are testing an optimistic case of reuse across searches. This design does not demonstrate autonomous synthesis or online bitstream generation.

**Hardware.** The RV32I fallbacks rotate the input and evaluate x XOR ((x XOR left) AND (x XOR right)), followed by packed popcount or a shared Hamming instruction. Every specialization retains the latter fallback. The simulation checks retirement and compares against a scalar majority. The synthesis and routing build omits RVFI. A 16-edge symbolic check covers a pair of identical isolated requests with stable operands and idle between. It is bounded, with no claim of arbitrary-program correctness.

**Pilot.** Commands from the root after sourcing tools/env.sh.

```sh
python3 -B -m drift.build runs/drift/cores s2 d0 d1 d2 d3 d4 d5 d6 d7 d
python3 -B -m drift.execute runs/drift/pilot01
```

All ten cores passed the unit check and three routes. Three training batches for seed 33 compared loop unroll factors 1, 2, 4, 8. At eight, the full time-shared implementation took 7002–7361 cycles. The one-filter unit took 12578–16105. Use eight for hardware and include a separate four-way RV32I comparison because it saved another 50 cycles on these batches. Use the same eight-way image for paired disabling.

**Revised hypothesis.** A single resident topology could only cover at most 96/240 evaluations. Even knowing both finalists ahead of time would leave 48 screening evaluations uncovered. Check exactly what this costs and whether concentrating *low latency*, without dropping any of the eight operations, has a measurable benefit in correlated sequences. Compare against an order permutation using exactly the same batches. A fixed bank that time-shares can be cheaper than changing hardware even with scarce space.

## Development chronology

The initial natural alternative to a dedicated circuit was to give its topology the shortest path through a shared circuit. Each odd a is invertible modulo 32. Replacing displacement s by a·s, then identifying ±s, permutes the eight available displacement magnitudes. For a fixed input, unchanged predictions can therefore be obtained with different assignment of waiting times. This is genuine wiring specialization under a fixed ISA. The proposal identifies one topology. Host policy uses that emitted ID to index the cheapest available implementation for the next task. The guest never designs the rotating register structure or the ranking policy.

At 57ed5e7 run the development command `python3 -B -m drift.study runs/drift runs/drift/dev01 drift/protocol/dev.json` after the cores have been built. Its source receipt includes the actual development scripts, which preceded the larger test runner. The [development record](evidence/dev.json) holds all 72 synthetic outcomes, the configuration, hashes, pilot timings and receipts for the complete 84-batch job. It took 28.94 seconds and 99,941,230 bytes of raw files. The optimizer had no input from the official UCI test split. Of the five full banks available then, m11 won on summed development cycles. Zero-cost remapping saved a mean 1.14% of development cycles. The two-stage search kept the first screening winner in all 72 synthetic tasks. The ranking changed three times among twelve UCI development tasks. This motivated checking a real early exit and reporting its accuracy.

An alternative ECP5 mapping changed the answer. With wide LUTs disabled the same complementary-stride circuit fits in 2272 cells, down from 2543. The [amendment](protocol/frontier.md) expanded the analysis before fresh testing. We screen repeated logical circuits in two technology mappings, give the full bank seven additional Boolean representations and charge their physical footprints. Excluding direct hardware by construction would make the conclusion fragile. The data cannot certify the minimum area of an arbitrary circuit.

For the secondary trial, the average cost over random permutations has a direct check. Fix the first task. Each ordered edge from the first task into the tail occurs with probability 1/(n−1). Two given distinct tail tasks are consecutive in a specified order with the same probability, by treating the two as one item. Sum these edge costs and divide by n−1, then add the fixed first cost. This argument requires the online choice to depend only on the previous output. With longer memory, the edge formula need not apply.
