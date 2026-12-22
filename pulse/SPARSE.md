# When software stops counting empty rows

Four rows disappear from the eight-by-eight input, one at a time. The original software kept counting all eight. Would the special instruction still help if software could skip rows as they disappeared?

**In one implementation software won the search by 1,815 cycles and lost the full run by 301,288.** Those two observations come from the same checkpoint. The special instruction mostly earned its time back while classifying digits between searches. Changing how the compiler sees the same calculation changes which arm wins the search.

This is a follow-up on the same four windows, designed after seeing the original results. We tried five implementations and kept all five. The rows below are engineering comparisons on one history. They give no independent replication, estimate of uncertainty across histories, or evidence that hardware improvements compound.

## Counting the work

Each window has 32 service examples and 128 search examples. For each digit the machine compares ten templates. One row occupies a byte. To learn what removing a row would do, subtract the number of mismatches in that row from the current distance. Software can get the current distance by adding up the very same row counts. The instruction computes that distance directly but the machine still needs each row count to decide which row to remove.

The guest makes a sorted list of active byte positions at the start of each search. It picks a loop unrolled for eight, seven, six or five positions. All arms skip inactive lookups and candidate comparisons. All pay for building the list. Ties favor the lower class and then the lower row index. No mask or winning choice is compiled in.

- **bytes** loads individual active bytes before taking their XOR. Only the instruction arms also need whole words for the parent distance.
- **word** takes two 32-bit XORs first and reads the active bytes of that result. Both variants give software a separately compiled inner loop.
- **compact** shares the word loop across arms with runtime method selection.
- **scaled** stores 16 times each byte count in a second 256-byte table. The low four bits can then hold the digit. Subtracting the scaled row contribution leaves both the candidate distance and the tie breaker in one number. Software again has its own loop.
- **small** shares this scaled loop. Its firmware is 1,200 bytes smaller than the original. The sparse images omit unused modes 3 and 5.

## Four searches, in simulated guest cycles

Search starts at the end of service and ends at emission of the new mask. Lower is better. Selected uses the parent mask instruction. Generic uses ordinary population count after software masking. Software uses no custom operations.

| Firmware | Bytes | Selected | Software | Generic |
|---|---:|---:|---:|---:|
| Original | 8,892 | 2,366,907 | 2,868,557 | 2,422,106 |
| bytes | 12,224 | 2,884,687 | 2,433,279 | 3,037,015 |
| word | 11,248 | 2,116,824 | 2,196,388 | 2,269,152 |
| compact | 7,544 | 2,122,052 | 2,256,460 | 2,402,380 |
| scaled | 11,348 | 2,032,669 | 2,030,854 | 2,172,197 |
| small | 7,692 | 1,999,194 | 2,108,002 | 2,253,922 |

The fastest observed selected search total beats the fastest software total by 31,660 cycles, about 1.56% of the software total. That comparison uses **different firmware images**, each selected after seeing these windows. The two strongest versions expose how little it takes to flip the answer inside a common image.

| Active rows | scaled selected | scaled software | small selected | small software |
|---:|---:|---:|---:|---:|
| 8 | 626,371 | 666,942 | 615,376 | 652,498 |
| 7 | 539,426 | 544,147 | 530,496 | 562,498 |
| 6 | 484,940 | 451,526 | 459,861 | 486,743 |
| 5 | 381,932 | 368,239 | 393,461 | 406,263 |

Each successive window also changes the examples. Declining counts alone cannot identify the causal effect of width. The four fixed circuits reproduce the corresponding search counts exactly in every arm. Their counts are checks of the same work.

## Continuous run from the fork

These are cycles from dispatch through completion, including service, search, loop overhead, updates and probes. Each sparse image has a 119-cycle prefix, plus 8,193 loading and reset cycles outside the table. All count toward the 10,000,000-cycle limit. The RAM image is 32 KiB with the same code, data and stack boundaries as the original.

| Firmware | Selected | Software | Generic |
|---|---:|---:|---:|
| Original | 2,427,880 | 3,232,438 | 2,519,747 |
| bytes | 2,945,401 | 2,797,096 | 3,134,576 |
| word | 2,177,538 | 2,560,205 | 2,366,713 |
| compact | 2,182,766 | 2,620,277 | 2,499,941 |
| scaled | 2,093,383 | 2,394,671 | 2,269,758 |
| small | 2,059,908 | 2,471,819 | 2,351,483 |

Service code stays as in the original guest, including eight lookup positions for software. In scaled, selected spends 59,482 service cycles against 363,550 for software. From the 304,068-cycle difference subtract 1,815 lost during search and 965 lost in updates and other overhead. That leaves the observed 301,288. Inferring a search benefit from total time would get the sign wrong. An arm that uses the same hardware service and switches to software for search is a stronger control.

All observations here use prebuilt Verilator models. The table excludes host compilation, verification, routing and physical reconfiguration. It cannot establish deployment payback, superiority to the best one-shot design, or measured device speed.

## Checks and limits

Each variant has one continuous live checkpoint and four single-window fixed checkpoints. Within each fork the simulator restores the same saved state for selected (0), software (1), generic (2) and software sham (4). Firmware changes require new checkpoints. The four branches never share a timed execution. The checker reconstructs operation order, instruction words and operands, scores, masks and predictions. All match the original decisions and outputs. The sham and software transcripts agree exactly after removing the mode tag. No new held-out labels enter this experiment.

Search permits whole bytes only. The host rejects partial bytes and histories that would search below five active rows. The guest separately traps invalid search widths or partial bytes through its error port. Inference alone retains arbitrary 64-bit masks. Tests exercise the host guard, including all 256 byte subsets, and corrupt an actual selected-arm score. We did not execute malformed masks in the guest.

For the original instruction arms, an inactive row can have more raw mismatches than the active total. Subtracting it in unsigned C can wrap. The original loop never emits those rows or considers them for the winner. Original software first zeros those bytes. The sparse loop excludes them throughout. On every retained row the contribution is bounded by the active total. Partial bytes would break that reasoning.

## Replay

From the repository root, the first two commands need only Python and the checked-in data and archives.

```sh
python3 -B -m pulse.sparse
python3 -B -m unittest discover -s tests -p 'test_pulse_sparse.py' -v
```

The verifier replays the original five transcripts from `pulse/receipts.zip` alongside 25 new ones from `pulse/sparse.zip`. It regenerates RAM, checks hashes and counters, and compares every stage. Saved checkpoints are checked as bytes. Restoring a simulator requires a local build. The archive includes generated source, flat firmware, checkpoints, RAM, command events, simulator identities and result files. The original run used the existing M4 Pro simulator binaries. The five serial builds and 25 simulation commands in the archive took 12.274 seconds in aggregate, with peak recorded child RSS 61,669,376 bytes. Python auditing time is separate.

To repeat from a locally built Pulse run, use a fresh directory and the local toolchain. The command builds only alternate firmware and runs the existing simulators. The original experiment must have produced the live and four fixed simulator manifests first.

```sh
. tools/env.sh
python3 -B -m pulse.sparse --run runs/pulse-sparse/new --original runs/pulse-v1 --rebuilt
python3 -B -m pulse.sparse --archive runs/pulse-sparse/new/sparse.zip
```

Without `--rebuilt`, the host executables must match the published hashes. With it, local executable bytes must match their build manifests and the generated simulation RTL, core and harness must still match the published versions. The first exploratory invocation stopped before simulation because the checker source had changed. The audit now applies the current checker to both the old and new transcripts and requires matching original results. All five exploratory binaries matched their final reruns byte for byte.
