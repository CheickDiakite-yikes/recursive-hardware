# How much did the clever part save?

22 December 2026 UTC. Exploratory software experiment. We reused the
[published block data](../eighth/RESULTS.md) and changed our comparisons
as we read the results. There is no new held-out sample.

Give a compressor a list of four-byte words. It can keep a short list of
the most common words and send their numbers instead. Let it also try
halves and single bytes, one width for the whole block. How much is left
for a search that can combine pieces of different lengths?

**A short list helped more than a more elaborate search.** Letting the
simple method choose the size of its table and shorten its references
saved 372,877 bits (4.42%). Adding the option to mix pieces then saved
29,573 bits (0.367% of the smaller total). About 76% of the latter saving
came from just two circuits, hyp and div. The original spare-slot question
counts presses. The savings here are in final printed bits.

## What the numbers count

The same 20 EPFL designs supply 12,616 overlapping block and capacity
choices. Each full block appears with seven and eight places. The 64-word
partition reuses words from the 32-word partition. These sums describe
the test matrix. They are neither an independent sample nor the size of
one deployable file. Both readers know the block size and the capacity.
Every transmitted state includes the selector, table and content.
Each bit string is decoded in Python and checked against the source words.

| Final representation | Bits across cases | Bytes if each block is padded separately |
|---|---:|---:|
| Simple formats, fixed slots | 8,433,914 | 1,060,542 |
| Same plus fixed-slot fragments, split the byte prefix | 8,433,675 | 1,060,519 |
| Same plus fixed-slot fragments, split the raw prefix | 8,433,211 | 1,060,460 |
| Simple formats, variable count and index width | 8,061,037 | 1,013,283 |
| Same plus tightly packed fragments, split the raw prefix | 8,031,464 | 1,009,415 |

The four simple choices use 00 for raw, 01 for whole words, 10 for aligned
halves and 11 for bytes. To add a fifth, replace 00 with 000 for raw and
001 for fragments. In the other trial we split 11 instead. A decoder can
tell which format to read from those bits alone. A raw block can cost an
extra bit. The baseline still has the other three modes. No claim that
these are the best possible codes.

### What changed the answer

1. We tried a fixed table of 34 bits per fragment (two bits of length,
   four bytes of space) and nine bits per token, using the
   [published optimal dictionaries](../eighth/optima.zlib). It beat a
   whole-word table in only 11 cases. A whole-word reference costs a flag
   and a three-bit index, a miss costs a flag and 32 bits. A common first
   bit lets either side send raw.
2. We charged fragments the same four bits per reference and nine per
   literal byte, then searched again. The result beat whole words in 1,592
   cases, including eight of the 16 where the original press problem needs
   one spare. A full miss costs 36 bits. There is no per-word escape.
3. We gave each side a choice. Raw, whole or mixed fragments beat raw,
   whole or aligned halves in 60 cases, lost in 4,812 and tied in 7,744.
   Both use 0, 10 and 11. On mem_ctrl block 52 at 64 words and eight slots
   the two bills are 1,750 and 1,552 bits. Adding byte mode to the simple
   control leaves at most 763 bits of additional saving for the fixed-slot
   fragment mode **if** its selector could still cost only two bits.
   This last calculation is a bound for that particular menu. Five
   distinct two-bit codes do not exist.
4. Gemini Neon Extra High in Antigravity questioned the unused bytes in
   each short entry. We changed the codec. Both sides may now send one to
   k entries. A three-bit field stores the count minus one. Indices cost
   the ceiling of log base two of that count, plus the hit flag. Each
   fragment carries two length bits and exactly its own bytes. Simple
   formats infer entry width from the mode. We allowed both sides to
   optimize their table size. The new option saved bits on 2,664 cases
   and tied on 9,952. It saved bits on 4 of the 16 prior spare cases.
   Those sixteen describe ten distinct blocks. The earlier theorem does
   not imply a spare is needed under this changed price function.

| Words | Places | Simple bits | With packed fragments | Smaller / cases |
|---:|---:|---:|---:|---:|
| 32 | 7 | 2,126,955 | 2,118,071 | 923 / 4,208 |
| 32 | 8 | 2,092,234 | 2,078,007 | 1,305 / 4,208 |
| 64 | 7 | 1,953,372 | 1,950,807 | 169 / 2,100 |
| 64 | 8 | 1,888,476 | 1,884,579 | 267 / 2,100 |

Gemini's final objection was that the new option occupied a cheap code.
We checked the rows. The compact control never chose raw, so splitting
its prefix penalized no winning control block. To charge even more,
prepend a reserved bit to every extended block. The aggregate saving falls
to 29,573 − 12,616 = 16,957 bits (0.210%). All 9,952 earlier ties become
losses. This sensitivity is arithmetic on the archived rows.

Recomputing the size breakdown from those rows gives 23,111 bits saved
out of 4,219,189 at 32 words (0.548%) and 6,462 out of 3,841,848 at 64
(0.168%). These correct the percentages in the automated critique.
Of the total saving, 19,474 bits came from cases already optimal under
the original press objective. Most of this gain therefore has a different
explanation from escaping a local minimum in presses.

### Checking the search

For a simple format, try each allowed count and buy the most frequent
aligned units. In fragment mode the encoder separately finds a cheapest
spelling for each word by considering every last piece. A piece can
never cross a word boundary. Fragments are two to four bytes long.

In the fixed-slot search a piece confined to one distinct word can be
replaced by that whole word at no extra table cost. The compact search
has to consider private pieces. For example, a single copy of `abab`
can use `ab` twice for 23 bits before the mode prefix. A count of one
needs no index bits. Two private entries for the same word cost at least
36 bits in records alone. Replacing both with the 34-bit whole word
also shortens the spelling. So at most one local purchase per word is
needed. For any chosen shared subset take the largest remaining positive
local benefits, including record costs. Try every possible index width.
A table using fewer entries than the width implies was already available
at its shorter width.

To bound any unexplored branch, erase each future shared piece from a
proposed spelling and pay literals in its place. Its saving cannot exceed
what that piece could save alone, minus its own record cost when using
packed entries. This accounts for repeated uses in a word. Retain the
best possible remaining local purchases, limiting all purchases together
to the available places.

The [C++ check](check_frames.py) reprices all eight cuts of every word
and visits 192,786,831 shared subsets without branch pruning. It agrees
with all 12,616 **fixed-table tagged** payload prices. It shares the
reduction of private fragments. For the later variable-size search,
[small exhaustive tests](../tests/test_frames.py) include private pairs,
repeated pieces, zero-width indices, truncation, wrong capacity and
corruption. We have no second full enumeration for that version.

## Reproduce

From a clean checkout with Python 3.10+ and C++17, run serially.

```sh
python3 -B -m analysis.frames | cmp - analysis/frames.json
python3 -B -m analysis.check_frames
python3 -B -m analysis.compact | cmp - analysis/compact.json
python3 -B -m unittest discover -s tests -v
```

Use `--rows` on either Python experiment to emit every case as JSON Lines.
Each row starts with design, block size, capacity, zero-based block number
and original press classification. [Fixed rows](frame-rows.jsonl.zlib)
end with the per-mode bit counts. [Compact rows](compact-rows.jsonl.zlib)
end with the simple and extended bit counts. Both files use zlib.
The [first](frames-first-replay.json) and [second](frames-replay.json)
clean exports record commands, return codes, output hashes and timings.
The row hashes cover uncompressed data. A pilot timing wrapper could not
read the clock rate in the sandbox. Subsequent runs use Python's monotonic
clock and child resource counters.

The second export ran on an Apple M4 Pro, 12 cores, 24 GiB, macOS 26.7.4
arm64, Python 3.14.6 and Apple Clang 21. The compact run took 11.2 s.
Both tables matched byte for byte and all 140 tests passed. This is a
same-team replay. Codex implemented and ran the experiments. Gemini
reviewed assumptions and code without running the experiments.

No search time, writer, transfer, decoder area, scratch memory, verification
or service interruption is included in the bit totals. No chip changed in
this experiment. A test of continuous service still needs a live writer,
a direct update, a second bank when it fits, a real service deadline and
an independent check for stale reads. The [earlier staged transfer](../bridge/PACKED.md)
lost to direct installation.
