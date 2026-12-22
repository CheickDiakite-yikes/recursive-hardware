# Pen trajectories for a timing check

Both existing readers receive the same four batches of 32 previously unused
binary grids. The inputs are independent of model selection. The two readers
share 128 examples. No Pen Digits answers enter the experiment. This check
cannot measure recognition accuracy, writer independence or performance for
the population of pen users.

## Source and permissions

E. Alpaydin and F. Alimoglu (1996),
[Pen-Based Recognition of Handwritten Digits](https://doi.org/10.24432/C5MG6K),
UCI Machine Learning Repository. [UCI dataset 81](https://archive.ics.uci.edu/dataset/81/pen+based+recognition+of+handwritten+digits)
describes eight resampled coordinate pairs, a separate test split and a
[CC BY 4.0 license](https://creativecommons.org/licenses/by/4.0/).
The [license text](../../pulse/data/CC-BY-4.0.txt) is available offline.
We retrieved [pendigits.tes](https://archive.ics.uci.edu/ml/machine-learning-databases/pendigits/pendigits.tes)
on 22 December 2026 UTC. We removed the final field, packed coordinates into
bytes, rasterized and filtered a prefix, and batched the resulting grids.
No endorsement is implied.

## Local selection freeze

[The frozen specification](freeze.json) records the decisions made at
19:25:31 UTC on 22 December 2026, before downloading the test rows. The
digest is a local record. It does not provide an external timestamp.
The 234,366 source bytes have SHA-256
`8bd03229c5c5291fefe43e45465dd948d2645bf23328b9d993e0b777666b2015`.
The offline copy [pendigits.xy](pendigits.xy) holds all 3,498 records in
source order with 16 unsigned coordinate bytes per record and no header.
The importer hashes the complete source file and discards the last field
of each row before parsing the coordinates.

1. Interpret each pair as horizontal and vertical positions on a 0 to 100
   scale. Set column to the nearest integer to `7*x/100` and row to the
   nearest integer to `7*(100-y)/100`. We chose an upward y-axis. Round
   half ties up at every step.
2. Connect consecutive rounded points. Take as many equal steps as the
   larger of the two absolute coordinate differences, at least one. Mark
   both endpoints and each intermediate position, rounding each axis.
   Joining all points can bridge a pen lift. This transformation gives
   timing inputs and need not recover the original strokes.
3. Set bit `8*row + column` for every marked square. Bit 0 is the top left.
   The top half occupies the low 32 bits.
4. Reject any grid found among all Optical Digits training and test rows,
   all Semeion rows, either reader's ten templates, or the empty grid. These
   sources yielded 7,006 distinct blocked words. The old encodings are
   documented for [Optical Digits](../../pulse/data/README.md) and
   [Semeion](../../pulse/data/SEMEION.md). Reject repeated grids within
   this sequence. Stop at 128 accepted rows in file order.

Rows 45 and 112 repeated earlier grids. All other rows through 130 passed.
The 128 trajectories and their rasters are each distinct. None hit the
blocked set. Exact exclusion leaves possible near matches and unknown
writer overlap. A prefix can reflect the ordering of the data.

[selection.json](selection.json) lists one-based row numbers, exclusions
and SHA-256 digests. Each batch digest covers 32 consecutive little-endian
64-bit words. In [batches.json](batches.json) the keys `pen_optical` and
`pen_semeion` identify the existing reference model. Each `service`
array holds the same four groups of 16-character hexadecimal strings.

## Replay

From the repository root with Python 3.10 or later, verify the files and
rerun the transformation offline. The tests include a second rasterizer
using rational arithmetic, the actual service partitions, an injected
prior overlap and corrupted input.

```sh
shasum -a 256 -c journal/inputs/freeze.sha256
python3 -B -m journal.inputs.build
python3 -B -m unittest -v journal.inputs.test_inputs
```

For an optional check against UCI, fetch the original into a temporary
directory. The source includes labels, so only the stripped copy ships.

```sh
mkdir -p runs/journal/inputs
curl --fail --location --silent --show-error --max-time 35 \
  'https://archive.ics.uci.edu/ml/machine-learning-databases/pendigits/pendigits.tes' \
  --output runs/journal/inputs/pendigits.tes.download
python3 -B -m journal.inputs.build --source runs/journal/inputs/pendigits.tes.download
```

Add `--write` to the last command to recreate missing artifacts. Existing
files must match. The offline command can also recreate the selection and
batch files from `pendigits.xy` with `--write`.
