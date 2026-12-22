# Handwritten digits and the ten templates

E. Alpaydin and C. Kaynak (1998), [Optical Recognition of Handwritten
Digits](https://doi.org/10.24432/C50P49), UCI Machine Learning Repository.
The [dataset page](https://archive.ics.uci.edu/dataset/80/optical+recognition+of+handwritten+digits)
identifies the creators and the [Creative Commons Attribution 4.0
International license](https://creativecommons.org/licenses/by/4.0/).
The [full license](CC-BY-4.0.txt) is included. Attribution applies to the
data and its transformed representations. No endorsement is implied.

We retrieved the [UCI archive](https://archive.ics.uci.edu/static/public/80/optical+recognition+of+handwritten+digits.zip)
on 22 December 2026 UTC. We kept the two feature tables in their original
order, with their exact original bytes compressed separately using zlib
level 9. The archive also offers raw images, which we omitted. We derived
the binary features, templates and experimental divisions locally.

## Identifying the sample

[UCI's notes, sections 4–7](https://archive.ics.uci.edu/ml/machine-learning-databases/optdigits/optdigits.names)
describe 30 training writers and 13 different test writers. Each of the
64 values counts ink pixels within one 4 by 4 portion of a normalized
image. The final column is the label. The 65-column files have no writer
identifier, so we cannot verify individual writer assignments or assume
writer independence inside the training table.

| Source in original order | Rows | Role |
|---|---:|---|
| `optdigits.tra` rows 1–3,000 | 3,000 | Fit the ten templates |
| `optdigits.tra` rows 3,001–3,823 | 823 | Available for design and development |
| `optdigits.tes` | 1,797 | UCI's separate test split |

The two portions of the training table share zero exact 64-value vectors.
Thresholding leaves 2,920 distinct binary images in the first portion and
816 in the second. Twenty-four binary images occur in both, accounting
for 28 rows in the second portion. A row split alone cannot guarantee
unseen binary inputs. The test split is public, so any blind evaluation
depends on the experimental protocol. Even different writers may produce
the same thresholded image.

## Model and checks

[The loader](../data_model.py) reads the training and test files separately.
For an image, the first feature is bit 0, and the last is bit 63. A count
of at least eight sets the bit. For each digit, a bit of the template is
one when at least half its fitting examples have that bit set. The closest
template wins by the number of differing bits. The lowest digit wins a tie.

The unmasked classifier got **2,370 of its own 3,000 fitting examples**
right. This is a training check only. The ten templates, concatenated
as little-endian unsigned 64-bit words in digit order, have SHA-256
`be25d493f861e153440b4c5cfea696ad39c9cd892ea3346cdc04a49017f1d0cb`.
Reproduce offline from the repository root with Python 3.10 or newer.

```sh
python3 -B -m pulse.data_model
python3 -B -m unittest discover -s tests -p test_pulse_data.py -v
```

The checks cover the uncompressed table sizes and hashes, input order,
independent column counts, feature collisions, ties, damaged records
and a trap immediately beyond the fitting boundary. They do not calculate
accuracy on any held-out example.

## Source hashes

These SHA-256 hashes cover the original archive and its uncompressed
members. The row boundaries preserve the source line endings.

| Bytes | SHA-256 |
|---|---|
| UCI archive | `0d7b054fea010270e9b3f06411c654c5e59547732ad626381980baffe0a23fb0` |
| `optdigits.tra` | `e1b683cc211604fe8fd8c4417e6a69f31380e0c61d4af22e93cc21e9257ffedd` |
| Training prefix | `95520a39f336c8731bd93ad2e66ff37804013a20d8f46fee5f9843c7b283111f` |
| Training suffix | `1336a9909a939c5760fc4210cb2fde0060d457c59e934e9efa3777b52eef969c` |
| `optdigits.tes` | `6ebb3d2fee246a4e99363262ddf8a00a3c41bee6014c373ed9d9216ba7f651b8` |

To compare the offline copies to a freshly downloaded archive, save it as
`digits.zip` and run the following from the repository root.

```sh
python3 -B - <<'PY'
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import zlib

source = Path("digits.zip")
if sha256(source.read_bytes()).hexdigest() != "0d7b054fea010270e9b3f06411c654c5e59547732ad626381980baffe0a23fb0":
    raise ValueError("source archive changed")
with ZipFile(source) as archive:
    for name in ("optdigits.tra", "optdigits.tes"):
        local = Path("pulse/data", name + ".zlib")
        if zlib.decompress(local.read_bytes()) != archive.read(name):
            raise ValueError(name)
        print(name, "identical")
PY
```

## Native comparison input

[The native harness](../native.py) writes a separate `native.bin` for each
history. Its 5,720 bytes begin with ASCII `PULSE64` and byte 1, followed by
the ten little-endian templates. Each of the four windows holds 32 service
images, 128 design images and 128 one-byte design labels. All images are
unsigned little-endian 64-bit words. The program never receives service
labels. The returned metadata includes the SHA-256 of this file and of the
[C source](../native.c).

The harness checks every service prediction, candidate score and winning
mask against the separate [oracle](../oracle.py). Direct population counts
and, on ARM64, eight candidate deletions in parallel with NEON use the same
input. After warming both, 15 batches per method alternate execution order.
One batch times 64 complete histories. A compiler barrier forces every
history's outputs to be materialized. We keep both medians and take the
faster one as a strong native rival. The timed history includes service,
search, choosing each new mask and writing results to memory. Compilation,
process launch, file transfer, verification and result printing are outside
the timed loop. Repeated timings are measurements on one input.

```sh
python3 -B -m unittest discover -s tests -p test_pulse_native.py -v
```

This last check uses synthetic inputs, including complete ties, and
requires a C11 compiler with GCC or Clang extensions on a little-endian host.
