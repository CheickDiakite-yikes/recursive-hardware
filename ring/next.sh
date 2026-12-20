#!/bin/sh
# Run after the frozen batch has completed. Preserve failures in the named directories.
set -eu
. tools/env.sh
root=runs/ring
study=ring/evidence/study.zip
test -f "$root/confirm01/report.json"
python3 -B -m ring.infer "$root/confirm01"
if ! test -f "$study"; then
 python3 -B -m ring.results.export "$root/confirm01" "$root/export.zip"
 mv "$root/export.zip" "$study"
fi
python3 -B -m ring.results.audit "$study"
python3 -B -m ring.results.native "$study" "$root/native01"
cp "$root/native01/native.json" ring/evidence/native.json
python3 -B -m ring.results.analyze "$study" ring/tables ring/evidence/native.json
