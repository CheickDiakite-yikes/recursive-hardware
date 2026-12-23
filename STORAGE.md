# Keeping experiment history off the build disk

Keep the Git checkout, toolchain, working inputs and the small published
evidence bundles local. Run simulations on local storage. A synced build
directory can interleave hundreds of thousands of writes with uploads.
Use a private Drive folder for **finished, immutable copies**.

## Before a long run

1. From the repository root run `make storage`. It reports file allocation,
   which can differ from actual free space on a volume with shared blocks.
   The 4 GB scratch and 10 GB free-space reminders are advisory. The
   scratch threshold allows for about 2.5 GB of retained dependencies.
2. Choose a fresh tag. Keep one large build active. Record the commit,
   inputs, time, hashes and failures. Keep the verifier's inputs too.
3. After a release, group only completed runs. Check for open files, links,
   unrelated files, personal data and credentials. Leave tools, active
   inputs, the main Git directory and unpublished work alone.

## Read and audit without restoring the run archive

Keep the latest full paper, a compact reading kit and the source bundle
chain in Drive. The [kit](tools/reading_kit.py) checks the switching and printing proofs in a fresh folder. To audit all 16 reports from a committed
revision, run `make report-replay` on that revision. The
[runner](tools/replay_reports.py) exports one copy, checks one study at
a time, saves a log for each, then removes only its own temporary
directory. Allow at least 2 GB of free space for this check. Measurements
from the full run are in the [previous audit](flagship/REVIEW40.md). The [current audit](flagship/REVIEW44.md) identifies the two repeated checks.

After a release, a Git bundle containing just the new commits avoids a
second upload of the full history. Use the last **verified and retained**
snapshot tip for BASE. Keep every prerequisite bundle and its digest.

```sh
git bundle create tmp/new-release.bundle main ^"$BASE"
git bundle verify tmp/new-release.bundle
git bundle list-heads tmp/new-release.bundle
```

An incremental bundle alone cannot restore the project. Keep the base
snapshot and apply the increments in order. The private inventory records
the chain. Verify sizes and checksums after upload.

## Make a snapshot

Use Python 3.14 or later, including its standard library Zstandard module.
The other project commands can use their own Python versions. Replace
`runs/example` and the dated target below with the completed directory and
a new destination. The packer never removes originals.

```sh
python3 -B tools/run_archive.py pack tmp/snapshot-01 runs/example
python3 -B tools/run_archive.py check tmp/snapshot-01
shasum -a 256 tmp/snapshot-01/catalog.json
```

The tool records relative paths, file bytes, modes, modification times,
empty directories and symlink targets. It stores identical content once.
It preserves ordinary executable permissions. It does not archive ownership,
ACLs, extended attributes or hard link relationships. It is intended for
research files. Use a separate Git bundle for repository history.

Upload the entire snapshot to a fresh private Drive folder. Keep the
catalog digest, remote file IDs, byte sizes and provider SHA-256 checksums
outside the snapshot. Compare every uploaded object with the original
before considering a local cleanup. Download and restore a sample. The
command below needs the inventory, the catalog and only the listed payload
files, all in one directory. Preserve their names when downloading.

```sh
python3 -B tools/run_archive.py list tmp/snapshot-01 runs/example
python3 -B tools/run_archive.py restore tmp/snapshot-01 runs/example --into tmp/restored-example
diff -qr runs/example tmp/restored-example/runs/example
```

The destination must be new. Specify a directory or one file. Omit the
prefix for the entire snapshot. Restore only trusted data after matching
the catalog digest to an independent record. Symlinks are skipped unless
you request `--links` after reviewing their destinations. Toolchain links
in old copies can point to the original Mac.

## Before removing local copies

Move the verified inactive subset aside on the same volume. Check
`make successor`, `make journal-audit` and `. tools/env.sh && make test`
without it. Check live dependencies for the experiments you still run.
Recompare the moved files with the snapshot, including paths, timestamps,
modes, symlinks and hashes. Recheck for active files. Keep changed and
unrecognized files. Remove only the verified subset authorized for cleanup.
Record space before and after. Keep two copies of irreplaceable source
material whenever possible. Drive file IDs and author details belong in
the private recovery folder, outside the public repository.

The published checks consume tracked evidence. To re-export an old study
from its original scratch paths, restore that run first. For example,
`ring/next.sh` expects `runs/ring/confirm01`. The archived export is already in
`ring/evidence/study.zip`. Use fresh directories for a new experiment. Do
not mix new measurements into an old snapshot.
