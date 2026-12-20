# Can a learned local rule help recover a different one?

Development branch of the study, 20 December 2026. This work is separate from the archived three-operation pilot. The guest fits an update rule for a binary cellular system by testing rival circuits. An earlier recovered circuit can execute inside later candidates. The study asks whether implementing it on the core makes the next fit cheaper, and whether a fixed programmable circuit can do at least as well.

An operator takes two 32-bit words split into four independent circular arrays of eight bits. For each cell it selects a bit of an eight-bit rule using the left, center and right cells of the current word. The result is XORed with the corresponding cell from the previous word. The returned word becomes current, and current becomes previous. The valid rule space comprises all 256 three-input Boolean functions. Distinct IDs have a one-cell witness. Hardware and software must agree for all register pairs. Correctness of the inferred circuit on the synthesis task is a separate question.

Study status and exact commands will accompany the pilot. No locked tasks have been inspected.
