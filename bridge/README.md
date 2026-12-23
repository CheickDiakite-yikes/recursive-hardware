# One empty slot

[Read the nine-page paper](../output/pdf/one-slot.pdf) · [Download the offline demo](https://github.com/CheickDiakite-yikes/recursive-hardware/raw/refs/heads/main/bridge/one-slot.html) · [Challenge the claims](REVIEW.md) · [Reproduction manifest](../MANIFEST.md)

On a block from EPFL’s barrel shifter, a dictionary that costs 62 presses can be replaced by one that costs 60. Every one-entry route must reach at least 65. Temporarily fitting one extra stamp gives **62 → 50 → 55 → 60**. We can store those four complete states in **695, 623, 668 and 677 bits**, including the fifth stamp. An external host planned the updates. A simulated reader decoded them.

The later [seven-entry result](../seven/PROOF.md) settles the first failure left open here. The paper and the counts below describe the earlier experiment.

## What follows from the rules

Each press writes a single letter or a purchased substring. No joining across words. Price every word by its shortest printing after each move. For the usual starting dictionary, fill the box with the most frequent whole words. The *radius* counts how many of these must be replaced for any strict gain. The *barrier* is the smallest possible peak cost above the start on a one-swap path to any gain. A faraway answer may be reachable by ties. A nearby one may require loss.

* [One spare](STAGING.md) suffices to install **any chosen no-worse destination** changing at most four entries from an all-whole start, for words of length four. One spare is sometimes necessary. Two exact linear arithmetic solvers support the extension to five and six via a shared reduction. [Solver ledger](solver.json). A step may cost more than the preceding step.
* [Two words or three](PROOF.md). At length four, if an adjacent pair occurs in at most two distinct words, radius never exceeds two. Allow a third word and the whole box may have to change. This can coexist with a linear temporary loss. Complete replacement also forces a bound on the reward. With equal weights, five swaps without a loss always suffice, and five can be necessary.
* [The length effect](LENGTH.md). At support at most two the worst radii for common lengths 3 through 7 are 0, 2, 2, 6 and 2. Zero means no improvement exists. At every fixed length L of at least four the bound is finite at support two and unbounded at support three. The examples use growing alphabets.
* [Why more room matters](HARD.md). For infinitely many large dictionaries, even the best immediate purchase from empty, with any tie rule, leads to a start that demands a linear loss or linear resources to escape. The 1,440-entry example with one possible improvement must lose at least 1,115 presses to save one. A separate variant must lose at least 900 before any win, and its best gain is 480. [Check the stronger finite bounds](CUT_BOUND.md) with `make cut-bound`. These are proofs about paths in a model. No search time lower bound follows.

## What happened on externally supplied circuits

Before mapping, [we froze the test](PROTOCOL.md) at e477b15 on all 20 arithmetic and random/control circuits of the [EPFL benchmark suite](https://github.com/lsils/benchmarks/tree/82d8cc6910419298e713a46644ed59fd3df53038). We excluded the three very large circuits by design. ABC mapped 134,927 lookup tables. Yosys independently checked each table. A later readback test checked the behavior of all 20 reconstructed networks against their original inputs.

Of 8,425 blocks of 16 tables, 7,078 were already optimal. A strict win required one, two, three or four changes in 1,080, 229, 37 and one block respectively. In 257 of the 267 beyond one change, a different tied private start admits an immediate exit. **No block required a temporary loss.** In a follow-up we saved nonincreasing paths to all 1,347 optima. The reversal, shuffle and five-input-only controls also had zero barriers at 16. A separate C++ oracle checked the 27,948 optimum values across these overlapping analyses.

[After seeing that null](FOLLOWUP.md) we changed block size. Loss was necessary in 11 of 4,208 original blocks at 32 tables, six of 2,100 at 64 and five of 1,046 at 128. For reversed addressing the counts were six, eight and three. The positive lists do not overlap at a given size. We verified the 39 examples allowing every substring. [All 120 common address orders](PINS.md) encounter some barrier at 32 and at 128. At 64 exactly six avoid all barriers. This describes storage order. No LUT is rewired.

[Packed storage](PACKED.md) changes the answer twice. Two starts already use raw bytes. For each of the 37 remaining barriers, the fifth stamp and the bits signaling it fit inside the old complete frame’s bit limit. We routed matched readers to ECP5 and tested each frame in RTL simulation. The spare adds 18 combinational cells and one register. Sending the whole sequence after the common start takes 192,054 ticks against 61,527 for sending the answers directly. The original experiment on processor redesign remains [a separate negative result](../rewire/README.md).

## Reproduce

From the repository root on a POSIX machine with Python 3.10+ and a C++17 compiler. Use the normal interpreter with assertions enabled. Each replay directory is new. Change the tag on subsequent attempts.

```sh
python3 -B -m bridge.audit
make bridge TAG=quick1
make bridge-full TAG=full1
make bridge-demo
make bridge-paper BRIDGE_PYTHON=python3
```

The first command checks archived tables and reports. The second also runs tests, audits the bundled public inputs, recomputes the graph certificates and prices the primary data. The full target adds the length and pin scans, storage, greedy rival and installation routes. No network is required. The paper alone needs ReportLab 4.4.10. Run time for the full replay was 83.4 seconds on the M4 Pro. Peak recorded child RSS was 209 MiB. The two new readers and the all-circuit comparison use separate commands.

For the optional external tool runs, unpack OSS CAD Suite 20261220 in `.local/oss-cad-suite` and install GNU Make, a working C++ compiler and Python. The mapping step also requires the pinned EPFL checkout. The original suite binary hashes are checked. Rebuilding on another platform may need a documented change to the binary comparison. Start with the portable offline replay.

```sh
git clone https://github.com/lsils/benchmarks.git .local/epfl
git -C .local/epfl checkout --detach 82d8cc6910419298e713a46644ed59fd3df53038
make bridge-map TAG=live1
make bridge-rtl TAG=live1
make bridge-cec TAG=live1
make bridge-readers TAG=live1
make bridge-lemma TAG=proof1
make bridge-solvers TAG=proof1
```

The three first make commands share a tag. The solver target resumes from matching query digests. It also demands a satisfiable instance when a necessary counting constraint is dropped. The 1,676 queries took about six minutes on this Mac. The [clean export](receipts/replay/events.jsonl) reproduced all of them. The solver check is separate from the offline replay. All inputs, commands and timing logs are indexed in the [manifest](../MANIFEST.md). `.zlib` files except the five-byte records in `cells.zlib` are compressed JSON. `networks.xz` holds alternating length-prefixed source and decoded circuit files. See [bundle.py](bundle.py) and [the EPFL license](EPFL-LICENSE).

The [literature record](../research/prior_art.md) distinguishes this from earlier compression and reconfiguration work. Codex implemented and analyzed the study. Gemini Neon Extra High in Antigravity independently suggested the forest and six-letter example and supplied adversarial feedback. No human peer review, physical-board execution, paid compute job or journal submission.
