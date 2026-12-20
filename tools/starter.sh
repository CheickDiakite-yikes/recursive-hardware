#!/bin/sh
set -eu
out=$1
mkdir "$out"
capture() {
  name=$1
  shift
  echo "$*" > "$out/$name.cmd"
  status=0
  /usr/bin/time -lp "$@" > "$out/$name.out" 2> "$out/$name.err" || status=$?
  echo "$status" > "$out/$name.exit"
  cat "$out/$name.out" "$out/$name.err"
  test "$status" = 0
}
capture enumeration python3 -B fixtures/qimeng-bit88/check.py
capture symbolic python3 -B tools/check_pilot.py
capture tests python3 -B -m unittest discover -s tests -v
du -sk "$out"
