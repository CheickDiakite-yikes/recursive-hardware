# The cost of falling behind

A processor with just the first rule installed can still read the same
drawings after the second decision. It has to compute the missing part
each time. [This supplement](PLAN.md) fills in every intermediate circuit
for the 12 batches in the [handwriting check](../diverse/README.md).
We now have all the reading rates needed to move a fixed set of drawings
between the three gaps while holding the images constant.

Each row gives the old pen result, the observed range over 12 new
batches, and the difference from the fully current circuit for the same
batch. A gap number counts prior choices, and the installed column counts
how many were on the circuit. Units are simulated ticks from the first
start marker to the next, including loop overhead.

| Model | Gap | Installed | Old | New range | Extra ticks |
|---|---:|---:|---:|---:|---:|
| Optical | 2 | 1 | 40781 | 40763–40804 | 23423 |
| Optical | 3 | 1 | 53142 | 53110–53148 | 35775 |
| Optical | 3 | 2 | 40790 | 40758–40796 | 23423 |
| Semeion | 2 | 1 | 40787 | 40770–40800 | 23423 |
| Semeion | 3 | 1 | 53128 | 53123–53147 | 35775 |
| Semeion | 3 | 2 | 40776 | 40771–40795 | 23423 |

The extra cost was constant in the recorded comparisons. Combining
[the original launches](../device/README.md), the 12-batch study and
these intermediate cases gives 87 comparisons one layer behind, 58 two
layers behind and 29 three layers behind. The costs were 23,423, 35,775
and 51,039 ticks respectively. The counts are related observations. We
have no all-input guarantee from this test. We held each batch in
memory and read it twice. Repeating any of these rates many times in a
price calculation is a projection.

## Reproduce

[Results](results.json) and the [archive](traces.zip) cover all 72
launches with duplicate controls, independent readout and search
checks, 18.72 summed host simulation seconds, 80 MiB scratch and
2,215,369 public archive bytes. The same dates, input transformations
and [UCI Pen Digits attribution](../inputs/README.md) apply.
The grids derive from E. Alpaydin and F. Alimoglu (1996),
[Pen-Based Recognition of Handwritten Digits](https://doi.org/10.24432/C5MG6K),
[CC BY 4.0](../../pulse/data/CC-BY-4.0.txt), with labels removed.

From the repository root, replay all three studies offline with
Python 3.10 or later. The last check reads timing markers and RAM bytes
independently of the simulation checkers, compares the three commitments
and rejects four deliberate mismatches. These include another batch,
another installed prefix, one tick of timing error and using the fully
wired rate for the programmable processor.

```sh
python3 -B -m journal.device.study
python3 -B -m journal.device.negative
python3 -B -m journal.diverse.study
python3 -B -m journal.stale.study
python3 -B -m journal.stale.check
```

For a new run using the original simulator trees, use a fresh directory.

```sh
python3 -B -m journal.stale.study --run runs/journal/stale/all
python3 -B -m journal.stale.replay runs/journal/stale/all --pack
```

After rebuilding the [processors](../device/README.md) and the
[12-batch experiment](../diverse/README.md), pass
`--base runs/journal/device/fresh --earlier runs/journal/diverse/all`
to both commands and `--wired-root runs/edge-rebuild-journal/boards`
to the first. The independent `check` command examines the shipped data.
