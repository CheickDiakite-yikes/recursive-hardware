# When can a processor plan its own upgrades in advance?

[Working paper](../output/pdf/frontier.pdf) · [Proof of optimality](LEMMA.md) · [Tight tie bound](TIES.md) · [Review](reviewer.md) · [Measured tables](results.json) · [Claim ledger](claims.csv) · [Offline evidence](evidence.zip)

**A fourth instruction used the first, yet the original processor found an equivalent final design sooner.** This is a test of whether installing hardware early helps. The mathematical result is narrower. It concerns how many dynamic instructions a specific class of rewrites can remove at a given action budget.

## Run it

From the project root use Python 3.10+ for the archive, a C++17 compiler for the fast count, and the [hardware tools](../README.md#commands-and-dependencies) for live runs. ReportLab 4.4.10 generates the PDF. No network, board or external compute is needed after tool installation.

```sh
make frontier-audit
make frontier-quick
make frontier-live
make frontier-full TAG=first
make frontier-paper REPORT_PY=python3
```

The audit uses the shipped results and reruns the short census. The quick command independently checks the bound through length ten. The live demo builds a fresh processor, compares raw decision streams and custom transactions on the search that finds the nested instruction, proves equivalence of the archived circuits and replays a deliberately wrong specification. The full target also recomputes the two large enumerations, compiles the guest planner, reruns all generations and routes the witness systems. Use a new tag for a new experiment. Interrupted enumeration lengths and hardware stages have atomic completion files. Check source identity before resuming. The table builder verifies its inputs against [the archive digest](evidence.sha256). See [reproduction details](reproduction.md) for the original jobs and costs.

## Main statement in plain language

A chain updates a single destination register, with each subsequent instruction reading its predecessor. Each move replaces two or three consecutive instructions at one site by their composition. There may be at most two distinct nonconstant external register inputs. The compressed result may be used in a later move. Every move costs one credit. Keep the execution counts fixed and the operands syntactic. The goal is to maximize the number of dynamic instructions removed.

In this model, take a move with the biggest immediate saving. Break ties at the earliest address. We give a proof that this attains optimum for **every** action budget. Break ties however you like and the resulting savings are at least **3/4** of optimum. Both guarantees allow nesting and overlaps. An area budget, measured time, sharing the same definition over many locations for a single charge, or feedback from a changing workload would change the problem. No priority claim.

A convenient algorithm follows from the exchange argument. Scan a chain into a stack of blocks. Whenever the last three blocks make a legal triple, contract them and check the new suffix. No earlier triple was available before that push. Then match adjacent residual pairs left to right. Each operation pushes a word or shortens the stack. Under constant-time live-input tests this takes linear time per chain. The algorithm supplies two numbers, T triple actions and R total removed words. For a chain executed f times, its best score at budget k is

```text
f * min(2k, k + T, R).
```

The complete marginal gains list has T entries of 2f followed by R-2T entries of f. Merge these lists in descending order across chains. [The C++ checker](check.cpp) uses original interval endpoints and precomputed legality to test this construction. Our actual RV32I comparison uses the separate interval dynamic program in [solver.c](solver.c), which also emits the site locations. We did not time an optimized guest implementation of the stack algorithm.

## Evidence for the sharp example

Take six instructions that read and update D. Give words 3 and 5 an additional input A and B respectively. All three initial triples starting at words 1, 2 and 4 remove the same number of words. Taking the earliest one preserves another triple. Choosing the central one leaves room only for a pair. The whole difference occurs before any implementation or timing model is applied.

| Two actions, 257 loop iterations | Cycles | Instructions removed | Result |
|---|---:|---:|---:|
| Original | 9,015 | 0 | 3 |
| Earliest tied triple | 4,903 | 1,028 | 3 |
| Closest to center | 5,931 | 771 | 3 |

Here the two guest selectors see identical six-word input and first-round candidates. The second inputs differ after their choices. Each selects twice on the unmodified core. Each chosen program then runs from a shared checkpoint with its own unmodified control. A direct miter checks the complete six-word transformation for all register inputs. The 3/4 ratio concerns savings. The example was constructed after exhaustive search suggested it.

## Feedback test

The original selector had no winner spanning more than two words. A host pass moved commuting definitions closer to their use via 12 adjacent swaps, each checked for register hazards and control boundaries. No custom calls were inserted. The rescheduled selector is still the same algorithm. One PicoRV32 guest searches a copy of that executable. Raw PC counts from one uniform-weight run supply the fixed profile. The host retains the first count at each contracted site, emits the selected logic and relocates instructions. All planning and selection comparisons below include the common 45,142-cycle profile. Host transformation and installation are outside the guest clock.

| Horizon | Same staged code without acceleration | Staged and accelerated | Original CPU, joint plan | Optimal removed words |
|---|---:|---:|---:|---:|
| 3 actions | 177,160 | 175,052 | 110,416 | 436 |
| 4 actions, exploratory | 219,999 | 216,227 | 116,843 | 545 |

At three actions the original word intervals were [89,91), [99,101) and [101,104). Action four extended the last block to [101,105). The nested function masks the second operand to zero if the first operand equals 19 and otherwise returns the second. The earlier mask instruction retired 104 times in the search that selected its successor. Its original opcode retired zero times on the next pass because the new circuit included its logic. The comparison at four actions predates the new hardware runs but follows a host forecast. It is a diagnostic.

The static planner received credit for the same expansions. A length-four root costs two actions even though its final form needs only one opcode. Both implementations reached the identical cover. Their opcodes differ in numbering. We proved the three surviving mappings against separately written functions on all operands. The fixed workload then took 42,962 simulated cycles in both cases. Staging never repays a positive setup premium at that common clock on an identical repeated workload. This does not imply that software wins every search or that equivalent scores generally lead to equal physical implementations.
