# Does the earlier codec help on Pulse?

We replayed the [compact frame codec](../analysis/compact.py) on the truth
tables from both standalone classifiers. **Allowing mixed fragments saved
zero bits** over the simpler aligned menu on every complete block we tested.
Both menus beat sending the tables literally. A single dictionary for the
whole network beat both, and zlib produced the smallest files.

This is an exploratory comparison chosen after the designs were available.
It measures storage for the LUT4 truth tables alone. The stream omits cell
names, connections, carry logic, registers, placement and routing. It cannot
rebuild a circuit on its own. No transfer times or FPGA configuration sizes
follow from these numbers.

## What we encoded

From `direct/net.json` and `reduced/net.json` in [receipts.zip](receipts.zip)
we sorted the cells in module `classifier` by name and took only LUT4 cells.
Each 16-bit binary INIT became two bytes, low byte first. The direct design
has 848 such cells and 144 distinct tables. The reduced design has 576 cells
and 155 distinct tables. The replay checks a pinned SHA-256 for each stream.

All sizes below are bytes. The receiver knows the original length and
format, including block size and capacity. Every encoding was decoded and
compared byte for byte with the original.

| Format | Direct | Reduced |
|---|---:|---:|
| Literal | 1696 | 1152 |
| Skip zero bytes | 1795 | 1209 |
| Skip zero LUTs | 1802 | 1224 |
| Global LUT dictionary | 1137 | 887 |
| zlib level 9 | 1055 | 814 |

Zero skipping sends one flag per unit, padded to a byte, then all nonzero
units literally. Neither design had a zero LUT. The global dictionary sends
one byte for the number of distinct LUTs minus one, each distinct two-byte
LUT once, then one index byte per cell. This requires at most 256 distinct
tables. Both global formats can exploit repetition across blocks. zlib
sizes include the wrapper and checksum and may vary by version (here 1.2.12).

## Bounded dictionaries

Each pair of successive LUTs forms one four-byte word. A complete block of
`n` words may use up to `k` dictionary entries. The aligned menu chooses
literal words or a dictionary of four-, two- or one-byte units. The extended
menu also allows mixed two- through four-byte fragments inside words.
We charge the mode bits, table count and entries, literal and reference
bits, a two-byte little-endian frame bit count, and zero padding to a whole
byte per frame. We send the final incomplete block literally. The tail
column shows bytes **already included** in both totals.

| Design | n | k | Aligned | Extended | Tail |
|---|---:|---:|---:|---:|---:|
| Direct | 32 | 7 | 1326 | 1326 | 32 |
| Direct | 32 | 8 | 1300 | 1300 | 32 |
| Direct | 64 | 7 | 1314 | 1314 | 160 |
| Direct | 64 | 8 | 1284 | 1284 | 160 |
| Reduced | 32 | 7 | 924 | 924 | 0 |
| Reduced | 32 | 8 | 908 | 908 | 0 |
| Reduced | 64 | 7 | 928 | 928 | 128 |
| Reduced | 64 | 8 | 903 | 903 | 128 |

The replay also checks each bit count against the earlier implementation
before padding. The 64 block and capacity comparisons overlap because we
reuse the same two streams. The tie is specific to this order, representation
and menu. In particular, one aligned unit already matches a whole LUT.
We measured neither decoder hardware cost nor the effect of changing the
order. Round trips check losslessness on these inputs. The frame format
has no integrity checksum.

## Replay from the repository root

```sh
python3 -B -m pulse.packing
python3 -B -m unittest discover -s tests -p test_pulse_packing.py -v
```

The first command prints the sizes, hashes and paired bit counts. With
the original runs available, `python3 -B -m pulse.packing runs/pulse-standalone`
reads each design's `try0/net.json` directly.
