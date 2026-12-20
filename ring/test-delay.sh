#!/bin/sh
set -eu
. tools/env.sh
study=ring/evidence/study.zip
delay=ring/evidence/latency.zip
raw=${1:-runs/ring/delay01}
python3 -B -m ring.latency.run "$study" "$raw"
if ! test -f "$delay"; then
 python3 -B -m ring.latency.run pack "$raw" "$raw/export.zip"
 mv "$raw/export.zip" "$delay"
fi
python3 -B -m ring.latency.analyze "$study" "$delay" ring/tables
