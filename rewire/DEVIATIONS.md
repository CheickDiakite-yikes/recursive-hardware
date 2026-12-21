# Execution log

The pre-draw commit is 98bce66. Seed commitment c338291 followed before evaluation. The raw failure with private paths removed is in [first-attempt.log](first-attempt.log).

The frozen driver propagated the first generator failure, preventing unrelated lineages from starting. At lineage 2, after the third build, the generator exhausted its 2,000 attempts. We retained the build, stopped this lineage, recorded it as incomplete and continued the remaining original indices using [resume.py](resume.py). This copies the frozen dispatch loop with a catch for that single failure. The generator, clock, eligibility rule, seeds and firmware were left alone. No additional sample. Do not use complete-only analyses to make a positive claim. Stage-three intervals use the five surviving lineages. The six-lineage interval includes the costs of every observed prefix and does not impute a fourth job for lineage 2.

Two development issues preceded the freeze. Counter-enabled cores with the programmable engine exceeded the envelope. Both contestants now use the smaller core described in QUESTIONS.md. The first formal monitor failed to lower edge-sensitive checks. Running async2sync before chformal fixed it. Base and induction checks then passed with Z3. The frozen runs used Boolector for speed. The previous simulator clock was replaced with an external edge counter after removing the guest's CSR counters. Deployment omits the monitor.

The first hardware pilot saved 50 cycles over the programmable engine on six trials. A pilot that continued to a fifth task ran out of distinct outcomes. Neither was included in the six new lineages. Exact failure analysis, the stop predictor, extra timing attacks and native benchmarks came after the draw.
