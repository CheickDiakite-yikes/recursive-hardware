# At the same deadline, a different next rule

At 300,000 simulated ticks, the Optical search using its first circuit had
chosen rule 1. The same machine bypassing that instruction still preferred
rule 0. Both had finished scoring at least one rule. On the 128 practice
drawings rule 1 got 89 right and rule 0 got 87. Given time to finish,
both picked rule 1.

**The stronger programmable rival had already finished the entire search.**
Its earlier packed routine reached the final choice at 286,470 ticks on
Optical and 290,114 on Semeion, including its 32-drawing reading job.
It produces the finished answer in a group, with no promise of an early
intermediate answer. This check gives a concrete consequence of the order
and speed of a search. The earlier accuracy failures stand.

## The experiment

After seeing the earlier results we wrote a [plan](PLAN.md) for a
different program. It runs the second choice alone. One 5,396-byte
[RV32I binary](search.c) scores each remaining rule on all 128 labeled
drawings in increasing rule order. After each trial one output store
reports the rule, its correct count, and the best rule and count so far.
Ties favor the lower rule number. The candidate order, outcomes and
choice history were already known. We did no new testing on held data.

For each history we saved one state of the actual simulated first wired
processor after boot and before dispatch. The simulator restores that
state with the instruction enabled or bypassed, plus a duplicate bypass
control. The enabled arm uses the custom score for the first decision.
The bypass uses a plain bit count, prepares the first rule in software
and counts its 32 mismatch bits alongside the candidate's 32 in a single
64-bit count. The inherited score instruction is never issued by the
bypass. Both use exactly two custom calls per digit comparison, 17,920
total. The comparison includes code layout and preparation differences.
There is no claim the fallback is optimal.

The programmable circuit P gets the same RAM bytes on its own processor.
It restores its own state twice. It writes the first choice, checks it
three times, then queries one bank per comparison. It too emits one
candidate at a time here. Its earlier packed routine, discussed above,
comes separately from [the integrated study](../device/README.md),
using each original history's own reading inputs and its one-round
`s-1-1` launch at n = 1. The two programs have different interfaces.

## Every deadline

The clock includes the 8,193-tick load, boot, dispatch, all preparation
and all computations through the completed store. We ran through the
last choice without interruption. At each integer deadline, use the
last complete incumbent available. This models immediate observation
of a store. It does not measure the cost of a physical interrupt.
The denominator runs from zero through the slowest last score store,
inclusive. All arms keep the same final answer thereafter.

| History | Neither has an answer | Enabled alone | Bypass alone | Same rule | Different rules |
|---|---:|---:|---:|---:|---:|
| Optical | 146865 | 40845 | 0 | 975826 | 70797 |
| Semeion | 150793 | 37084 | 0 | 882281 | 164024 |
| Blank | 151993 | 37084 | 0 | 1053778 | 0 |

| History | Inclusive deadlines with two different proposals | Enabled rule and correct count | Bypass rule and correct count |
|---|---:|---:|---:|
| Optical | 289124–359920 | 1, 89 | 0, 87 |
| Semeion | 293008–360043 | 2, 96 | 1, 94 |
| Semeion | 438280–535267 | 3, 99 | 2, 96 |

On blank inputs every candidate got 128 right. There was a timing
difference and no disagreement once both arms had a score. Deadlines
are related observations of one trace. Counts do not measure independent
trials or a probability distribution.

For comparison, the full candidate-by-candidate jobs through exit took
the following numbers of ticks.

| History | Enabled | Bypass | P |
|---|---:|---:|---:|
| Optical | 1013844 | 1234397 | 1036489 |
| Semeion | 1017456 | 1234248 | 1040177 |
| Blank | 1026127 | 1242919 | 1048848 |

These are simulations on existing processors. They omit initial circuit
construction, program compilation, transfers, host verification and
building any proposed successor. No new successor was installed here.
These choices earned no new quality certificate. No schedule in the
main study was repriced.

## Failed run and replay

In the [first attempt](rejected.zip), the loop locating the first rule
tested an entire shifted word instead of its low bit. On Optical it
mistook rule 2 for rule 0. The bypass reported 81 correct on its first
candidate instead of 87. Packaging also refused a private build path in
the intermediate ELF. We fixed the bit test, omitted the ELF while
retaining its hash and the actual flat binary, then reran every history
and arm. No candidate ordering or endpoint changed. The two attempts
took 3.76 and 2.17 summed host command seconds respectively, including
compilation. Raw working copies and caches used about 68 MiB.

The [archive](traces.zip) includes the original checkpoints, complete
stdout and firmware. [Results](results.json) record every score, tick
and deadline interval for all three methods. [Replay](check.py) checks
the byte digests, commands, saved RAM, duplicate controls, bit-by-bit
instruction operands, answers, waits and timing. It checks the practice
scores against [the independent expanded-feature oracle](../../edgepulse/oracle.py)
and rejects a deliberately corrupted incumbent. [A second calculation](dense.py)
reads the stores directly, checks every integer deadline individually
and confirms that the first attempt fails the operand check.

From the repository root, Python 3.10 or later suffices offline.

```sh
python3 -B -m journal.deadline.study
python3 -B -m journal.deadline.dense
```

The original local simulators under `runs/edge-v1` and `runs/edge-complete`
are required to repeat the simulation with the recorded executable hashes.
These Mac executables are not redistributed. A fresh rebuild would need its
own simulator identities. To use the matching original executables, choose
a fresh run directory.

```sh
. tools/env.sh
export ZIG_GLOBAL_CACHE_DIR="$PWD/runs/journal/deadline/zig-global"
export ZIG_LOCAL_CACHE_DIR="$PWD/runs/journal/deadline/zig-local"
python3 -B -m journal.deadline.study --run runs/journal/deadline/fresh
python3 -B -m journal.deadline.check --save runs/journal/deadline/fresh
```

Drawings derive from [UCI Optical Digits](../../pulse/data/README.md)
and [Semeion](../../pulse/data/SEMEION.md), rasterized as documented
there under [CC BY 4.0](../../pulse/data/CC-BY-4.0.txt).
