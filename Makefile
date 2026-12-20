SHELL := /bin/sh
export PYTHONDONTWRITEBYTECODE := 1
TAG ?= local
.PHONY: env minimal test demo live pilot adaptive audit paper formal miter
env:
	. tools/env.sh && python3 --version && cc --version && zig version && verilator --version && yosys -V && nextpnr-ecp5 --version && sby --version && df -h .
test:
	python3 -B -m unittest discover -s tests -v
minimal: test
	python3 -B fixtures/qimeng-bit88/check.py
	python3 -B tools/check_pilot.py
	python3 -B tools/smoke.py runs/smoke-$$(date +%s)-$$$$
	python3 -B analysis/demo.py
demo:
	python3 -B analysis/demo.py
live:
	. tools/env.sh && python3 -B analysis/demo.py --live
pilot:
	. tools/env.sh && python3 -B tools/pilot.py runs/pilot01
adaptive: pilot
	. tools/env.sh && python3 -B adaptive/run.py runs/pilot01 runs/adapt-$(TAG)
	. tools/env.sh && python3 -B adaptive/controls.py runs/pilot01 runs/adapt-$(TAG) runs/controls-$(TAG)
	. tools/env.sh && python3 -B analysis/reclock.py runs/pilot01 runs/adapt-$(TAG) runs/reclock-$(TAG)
formal: pilot
	. tools/env.sh && sby -d runs/bmc-$$(date +%s) formal/check.sby
	. tools/env.sh && python3 -B formal/negative.py runs/fault-$$(date +%s)
miter:
	. tools/env.sh && python3 -B tools/miter.py runs/miter-$$(date +%s)
audit:
	python3 -B analysis/summary.py
paper:
	python3 -B analysis/paper.py
	mkdir -p output/pdf
	SOURCE_DATE_EPOCH=1797799680 tectonic --only-cached -o output/pdf paper/main.tex
