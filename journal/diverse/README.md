# Does the lead depend on the handwriting?

In all 72 comparisons the fully updated circuit read a resident batch
faster than the programmable circuit. The difference ranged from 1,163 to
1,234 simulated ticks per 32 drawings. Those are 46.52 to 49.36
microseconds at an assumed 25 MHz. This is a reading measurement. It
leaves the cost of making and loading a circuit to the separate
[schedule analysis](../PLAN.md).

[We fixed the procedure](PLAN.md) after seeing the original integrated
results. We ran the original program on the next 384 distinct grids from
the [same unlabeled UCI Pen Digits source](../inputs/README.md).
The first 128 ended at row 130. We retained rows 131 through 516 except
371 and 457, which repeated earlier grids. The exact same 12 batches
appear in both histories and all three gaps. A gap starts immediately
after that many training decisions. These observations share training
histories, drawings, hardware and code. They cannot measure accuracy,
generalization to new writers, or the cost of moving a stream of images.

Each cell shows the old pen reading followed by the range across the
12 new batches. P accepts a new setting. W has the current rules wired
in. W0 uses the initial circuit and fills in missing rules in software.
The last column subtracts within each batch before taking the range.

| Model | Gap | P | W | W0 | P minus W |
|---|---:|---:|---:|---:|---:|
| Optical | 1 | 18547 / 18545–18571 | 17369 / 17336–17384 | 40792 / 40759–40807 | 1178 / 1168–1224 |
| Optical | 2 | 18539 / 18542–18569 | 17358 / 17340–17381 | 53133 / 53115–53156 | 1181 / 1163–1229 |
| Optical | 3 | 18568 / 18536–18577 | 17367 / 17335–17373 | 68406 / 68374–68412 | 1201 / 1163–1234 |
| Semeion | 1 | 18576 / 18560–18584 | 17365 / 17351–17392 | 40788 / 40774–40815 | 1211 / 1182–1233 |
| Semeion | 2 | 18574 / 18564–18588 | 17364 / 17347–17377 | 53139 / 53122–53152 | 1210 / 1194–1225 |
| Semeion | 3 | 18566 / 18562–18586 | 17353 / 17348–17372 | 68392 / 68387–68411 | 1213 / 1197–1220 |

In gap 2 of Optical, the original programmable timing lies three ticks
below the new minimum. Ranges here describe observed data only.

## Reproduce

[Results](results.json) contain the selected rows, grids and paired
measurements. In [the archive](traces.zip), each of the 216 launches
has two identical restores. We measure the time between the first and
second start markers in one restore. This includes the loop overhead.
Each restored arm also ran a complete one-round search after reading.
Its scores and decisions matched the original model. The checks used
[the same binary, simulator identities and oracle](../device/README.md).
The extra simulations took 45.44 summed host seconds and 197 MiB of
scratch. The public archive occupies 5,831,558 bytes.

Offline replay from the repository root uses only Python 3.10 or later.

```sh
python3 -B -m journal.diverse.study
```

To run against the original simulator trees and then archive, use a fresh
output directory. Keep that directory for [the intermediate circuits](../stale/).

```sh
python3 -B -m journal.diverse.study --run runs/journal/diverse/all
python3 -B -m journal.diverse.replay runs/journal/diverse/all --pack
```

After [a clean local rebuild](../device/README.md), pass
`--base runs/journal/device/fresh` to both commands and add
`--wired-root runs/edge-rebuild-journal/boards --serial-root runs/edge-rebuild-journal/serial`
to the first. New host times and executable hashes belong to the local
build. The table uses the original simulator trees.

Grids derived from E. Alpaydin and F. Alimoglu (1996),
[Pen-Based Recognition of Handwritten Digits](https://doi.org/10.24432/C5MG6K),
UCI Machine Learning Repository, [CC BY 4.0](../../pulse/data/CC-BY-4.0.txt).
We stripped labels, rasterized and filtered the trajectories.
