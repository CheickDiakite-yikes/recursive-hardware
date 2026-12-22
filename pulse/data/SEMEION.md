# Semeion handwriting

Tactile Srl, Brescia, Italy, created the data and donated them to
Semeion Research Center of Sciences of Communication, Rome, according
to [the repository notes, lines 18–23](https://archive.ics.uci.edu/ml/machine-learning-databases/semeion/semeion.names).
UCI Machine Learning Repository (1998), [Semeion Handwritten Digit](https://doi.org/10.24432/C5SC8V).
[Catalogue and CC BY 4.0 license](https://archive.ics.uci.edu/dataset/178/semeion+handwritten+digit)
· [license text](CC-BY-4.0.txt). No endorsement is implied.

We retrieved [the university's original data file](https://archive.ics.uci.edu/ml/machine-learning-databases/semeion/semeion.data)
on 22 December 2026 UTC after the ZIP request timed out. The 2,889,702 bytes
have SHA-256 `f43228ae3da5ea6a3c95069d53450b86166770e3b719dcc333182128fe08d4b1`.
The included copy uses zlib level 9. The decoder verifies that hash before
using any row. The hosted data file and the archive were not compared.

Each of 1,593 rows has 256 binary values and one of ten indicators set.
We used the zero-based index of that indicator, pooled every four adjacent
pixels in a 2 by 2 square into one majority bit with ties on, and removed
one duplicate without a label conflict. We learned fresh templates from
640 rows. We transformed these data into the masks, simulation images,
checks and held-out predictions in the [transfer test](../TRANSFER.md).

UCI describes about 80 people writing digits at two speeds. We made a
deterministic, input-disjoint split. We cannot assign writer identities
or infer performance on unseen people from it. This is a scheduling
experiment on a second source, outside UCI's suggested validation protocol.
