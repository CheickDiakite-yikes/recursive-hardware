# Software sensitivity replay

To repeat, run the dry and locked study commands in [the run list](../README.md) to produce the original directories and dry archive. The programmable simulator binary comes from the locked run. The additional firmware only changes the loop mapping and population count. The dynamic SWAR version must reproduce the dry-run anchor times.

```sh
. tools/env.sh
python3 -B -m ring.sensitivity.run tmp/dry.zip ring/evidence/study.zip runs/ring/confirm01/cores/all/a00 runs/ring/sw01
python3 -B -m ring.sensitivity.run pack runs/ring/sw01 tmp/extra.zip
python3 -B -m ring.sensitivity.analyze ring/evidence/study.zip tmp/extra.zip tmp
```

Dry-run tuning uses the 13-step bootstrap and reuses the same eight development IDs. The earlier tuning experiment used the four-step bootstrap, so the sums differ. A phase label in a new firmware row records the origin of the inputs. All measurements here are exploratory. The archive includes the emitted binary, commands, initial metadata and all three event traces. Full operation streams are retained locally with their hashes recorded.
