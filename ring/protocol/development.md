# Development record, 20 December 2026

This series is independent of the archived three-operation trial. No confirmatory data have been opened.

* The first route screen on ECP5-25K seed 7 supported all 256 variable rules in 2,332 combinational cells, inside 2,400. A static trio (22, 58, 150) used 2,180 cells. Both passed a separate combinational SAT check, with the externally visible effect defined on both 32-bit operands. These values are single placements.
* Initial code generation overflowed the firmware partition. Omitting frame pointers removed the prologue from the 512 tiny leaf functions and reduced the three-prefix prototype to 13,199 bytes. The linker asserts the memory partition.
* For seed 11, development only, a programmable-core probe with rule 135 available chose 168 out of 256 on a noisy two-rule problem. Software took 734,798 cycles, enabled prefix 592,810 and unrestricted programmable control 405,207. The probe supplied a prefix to test the plumbing. Only the later sequential experiment actually recovers the prefix.
* The printed instruction ID is the entire ternary truth function. A compiler enumerates expressions of increasing tree cost using AND, OR, XOR and NOT and emits straight-line code for all rules. Prefix formulas are inlined in software. The selected rule's PCPI implementation is synthesized from that expression. A fixed competitor indexes an eight-bit immediate by the local neighborhood. No inference of a new operation beyond this finite grammar is claimed.

To reproduce in an empty output directory, run `. tools/env.sh` then `python3 -B -m ring.feas runs/ring/screen01` and `python3 -B -m ring.probe runs/ring/probe01`. The host retains full traces and countervalues under runs/. The test suite also compiles a native guest and verifies all candidate bounds against full enumeration.
