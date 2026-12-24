SHELL := /bin/sh
.DEFAULT_GOAL := env
export PYTHONDONTWRITEBYTECODE := 1
TAG ?= local
.PHONY: journal journal-audit journal-paper journal-figures
journal:
	python3 -B -m journal.inputs.build
	python3 -B -m journal.compare
	python3 -B -m journal.crosscheck
	python3 -B -m journal.volume
	python3 -B -m journal.intervals
	python3 -B -m journal.decision
	python3 -B -m journal.overlap
	python3 -B -m journal.layout
	python3 -B -m journal.robust
	python3 -B -m journal.lookahead.check
	python3 -B -m journal.mechanism
	python3 -B -m journal.supplement.make --verify
	python3 -B -m unittest -v journal.test_comparison
	python3 -B -m journal.verify
journal-audit: journal
	python3 -B -m flagship.handwriting
	python3 -B -m unittest -v journal.inputs.test_inputs journal.prices.test_audit
	python3 -B -m journal.prices.audit
	python3 -B -m journal.device.study
	python3 -B -m journal.device.negative
	python3 -B -m journal.diverse.study
	python3 -B -m journal.stale.study
	python3 -B -m journal.stale.check
	python3 -B -m journal.replay_unequal
	python3 -B -m journal.longer.study
	python3 -B -m journal.longer.check
	python3 -B -m journal.deadline.study
	python3 -B -m journal.deadline.dense
journal-figures:
	$(REPORT_PY) -B -m journal.figures
journal-paper:
	$(REPORT_PY) -B -m journal.paper
	python3 -B -m journal.supplement.make
	python3 -B -m journal.verify

.PHONY: successor successor-paper
successor: returns cut-bound windows
	python3 -B -m flagship.evidence
	python3 -B -m flagship.handwriting
	python3 -B -m unittest discover -s tests -p 'test_handwriting_review.py' -v
	python3 -B -m flagship.matched.study
	python3 -B -m flagship.matched.check
	python3 -B -m flagship.figure
	python3 -B -m unittest discover -s tests -p 'test_flagship.py' -v
	python3 -B -m flagship.check
successor-paper:
	python3 -B -m flagship.figure
	$(REPORT_PY) -B -m flagship.paper
	python3 -B -m flagship.check

.PHONY: edgepulse edgepulse-test edgepulse-rebuild edgepulse-paper edgepulse-terminal
edgepulse:
	python3 -B -m edgepulse.report
	python3 -B -m edgepulse.ticks
	python3 -B -m edgepulse.repeat
	python3 -B -m edgepulse.fault
	python3 -B -m edgepulse.separate
	python3 -B -m edgepulse.lab
	python3 -B -m edgepulse.terminal
	python3 -B -m edgepulse.horizon
edgepulse-test:
	. tools/env.sh && python3 -B -m unittest discover -s tests -p 'test_edge*.py' -v
edgepulse-rebuild:
	. tools/env.sh && python3 -B -m edgepulse.rebuild $(TAG)
edgepulse-terminal:
	. tools/env.sh && python3 -B -m edgepulse.terminal runs/edge-terminal-$(TAG)
edgepulse-paper:
	$(REPORT_PY) -B -m edgepulse.paper
	python3 -B -m edgepulse.check_paper
.PHONY: pulse pulse-test pulse-compile pulse-rebuild pulse-paper
pulse:
	python3 -B -m pulse.audit
	python3 -B -m pulse.support
	python3 -B -m pulse.sparse
	python3 -B -m pulse.isolate | cmp - pulse/matched.json
	python3 -B -m pulse.transfer | cmp - pulse/transfer.json
	python3 -B -m pulse.noise | cmp - pulse/noise.json
	python3 -B -m pulse.trap | cmp - pulse/trap.json
	python3 -B -m pulse.structure
	python3 -B -m pulse.packing
pulse-test:
	python3 -B -m unittest discover -s tests -p 'test_pulse*.py' -v
pulse-compile:
	python3 -B -m pulse.compiler compile runs/pulse-export-$(TAG)
	python3 -B -m pulse.compiler check runs/pulse-export-$(TAG)/certificate.json
pulse-rebuild:
	. tools/env.sh && python3 -B -m pulse.rebuild runs/pulse-rebuild-$(TAG)
pulse-paper:
	$(REPORT_PY) -B -m pulse.paper
	python3 -B -m pulse.check_paper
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

STUDY = ring/evidence/study.zip
RINGTABLES = ring/tables
.PHONY: ring-env ring-smoke ring-audit ring-live ring-replay ring-demo ring-paper ring-theory ring-formal ring-batch ring-replicate
ring-env: env
	python3 -B -c 'from ring.packed.study import sources,load,require; require(sources()==load("ring/protocol/freeze.json")["inputs"]["sources"],"frozen source drift")'
ring-smoke: test
	python3 -B -m ring.demo.live
	python3 -B -m ring.demo.live --adverse
ring-audit:
	python3 -B -m ring.results.analyze $(STUDY) $(RINGTABLES) ring/evidence/native.json
	python3 -B -m ring.results.diagnose $(STUDY) $(RINGTABLES)
	python3 -B -m ring.results.deadlines > $(RINGTABLES)/deadlines.json
	python3 -B -m ring.peer.analyze $(STUDY) ring/evidence/peer.zip $(RINGTABLES)
	python3 -B -m ring.sensitivity.analyze $(STUDY) ring/evidence/compiler.zip $(RINGTABLES)
	python3 -B -m ring.latency.analyze $(STUDY) ring/evidence/latency.zip $(RINGTABLES)
	python3 -B -m ring.folded.analyze $(STUDY) ring/evidence/folded.zip $(RINGTABLES)/folded.csv
	python3 -B -m ring.formal.export ring/evidence
ring-live:
	. tools/env.sh && python3 -B -m ring.demo.live --live
ring-replay:
	python3 -B -m ring.demo.live
ring-demo:
	mkdir -p output
	python3 -B -m ring.demo.build $(STUDY) output/replay.html ring/evidence/witness.json
ring-theory:
	mkdir -p tmp
	python3 -B -m ring.theory.check ring/evidence/cover.json
	python3 -B -m ring.theory.suffix tmp/suffix.json
	python3 -B -m ring.theory.paths tmp/paths.json
	python3 -B -m ring.theory.reach tmp/paths.json
	cmp tmp/suffix.json ring/evidence/suffix.json
	cmp tmp/paths.json ring/evidence/paths.json
ring-formal:
	. tools/env.sh && python3 -B -m ring.formal.check runs/ring/controls-$$(date +%s)
ring-paper: ring-audit
	python3 -B -m ring.paper.assertions
	python3 -B -m ring.paper.generate
	mkdir -p output/pdf
	SOURCE_DATE_EPOCH=1797799680 tectonic --only-cached -o output/pdf ring/paper/ring.tex
ring-batch:
	. tools/env.sh && python3 -B -m ring.packed.study runs/ring/study-$(TAG) ring/protocol/confirm.json
ring-replicate:
	. tools/env.sh && python3 -B -m ring.replicate $(STUDY) runs/ring/replica-$(TAG) 10012

.PHONY: drift-test drift-audit drift-live drift-demo drift-paper drift-figures drift-resume
REPORT_PY ?= python3
drift-test: test
drift-audit:
	python3 -B -m drift.report
	python3 -B -m drift.supplement
	python3 -B -m drift.diagnostic
	python3 -B -m drift.independent
	python3 -B -m drift.claims
drift-live:
	. tools/env.sh && python3 -B -m drift.live
	. tools/env.sh && python3 -B -m drift.live --repeat
drift-demo:
	python3 -B -m drift.demo
drift-figures:
	$(REPORT_PY) -B -m drift.figures
drift-paper: drift-audit
	mkdir -p output/pdf
	SOURCE_DATE_EPOCH=1797811200 tectonic --only-cached -o output/pdf drift/paper/drift.tex
drift-resume:
	. tools/env.sh && python3 -B -m drift.study runs/drift runs/drift/confirm01 drift/protocol/confirm.json drift/protocol/confirm-lock.json

.PHONY: self-audit self-live self-study self-paper
GEN ?= 1
self-audit:
	python3 -B -m analysis.self_audit
self-live:
	. tools/env.sh && python3 -B -m analysis.self_live runs/self-live-$$(date +%s)-$$$$ $(GEN)
self-study:
	. tools/env.sh && python3 -B -m bootstrap.experiment runs/lineage-$(TAG)
	. tools/env.sh && python3 -B -m analysis.self_controls runs/lineage-$(TAG) runs/control-$(TAG)
	. tools/env.sh && python3 -B -m analysis.self_static runs/lineage-$(TAG) runs/single-$(TAG)
self-paper: self-audit
	$(REPORT_PY) -B -m analysis.self_paper

.PHONY: frontier-audit frontier-live frontier-paper frontier-quick frontier-full
frontier-audit:
	python3 -B -m frontier.audit
frontier-live:
	. tools/env.sh && python3 -B -m frontier.live runs/frontier/live-$$(date +%s)-$$$$
frontier-paper: frontier-audit
	$(REPORT_PY) -B -m frontier.paper
frontier-quick:
	mkdir -p tmp
	c++ -O3 -Wall -Wextra -std=c++17 frontier/check.cpp -o tmp/chain-check
	tmp/chain-check
frontier-full:
	python3 -B -m frontier.census runs/frontier/$(TAG)/tables 10
	c++ -O3 -std=c++17 -DLIMIT=12 frontier/check.cpp -o runs/frontier/$(TAG)/cuts
	runs/frontier/$(TAG)/cuts
	. tools/env.sh && python3 -B -m frontier.study runs/frontier/$(TAG)/study
	. tools/env.sh && python3 -B -m frontier.witness runs/frontier/$(TAG)/witness runs/frontier/$(TAG)/study
	. tools/env.sh && python3 -B -m frontier.prove runs/frontier/$(TAG)/miter runs/frontier/$(TAG)/study runs/frontier/$(TAG)/witness

# Shared templates. Install the same pinned toolchain used by frontier.
SHARED_RUN = runs/shared-$(TAG)
.PHONY: shared-full shared-audit shared-live shared-paper shared-compare shared-quick
shared-quick:
	python3 -B -m shared.check $(SHARED_RUN)/s1
shared-full: shared-quick
	. tools/env.sh && python3 -B -m shared.deploy $(SHARED_RUN)/h1
	. tools/env.sh && python3 -B -m shared.controls $(SHARED_RUN)/closed
	test -f $(SHARED_RUN)/xc/result.json || python3 -B -m shared.exchange $(SHARED_RUN)/xc
	python3 -B -m shared.scaling $(SHARED_RUN)/scale
	python3 -B -m shared.weighted $(SHARED_RUN)/wstudy
	. tools/env.sh && python3 -B -m shared.engine $(SHARED_RUN)/engine $(SHARED_RUN)/closed
	. tools/env.sh && python3 -B -m shared.prune $(SHARED_RUN)/prune $(SHARED_RUN)/closed $(SHARED_RUN)/engine
shared-audit:
	python3 -B -m shared.audit
shared-compare:
	python3 -B -m shared.compare $(SHARED_RUN)
shared-live:
	. tools/env.sh && python3 -B -m shared.live runs/shared-live-$$(date +%s)-$$$$
shared-paper: shared-all turning-audit
	$(REPORT_PY) -B -m shared.paper
	python3 -B -m shared.claims --pdf
.PHONY: transfer-full transfer-audit
transfer-full:
	. tools/env.sh && python3 -B -m shared.transfer $(SHARED_RUN)/transfer
	python3 -B -m shared.transfer_archive $(SHARED_RUN)/transfer
transfer-audit:
	python3 -B -m shared.transfer_archive
.PHONY: migration-full migration-audit shared-all
migration-full:
	. tools/env.sh && python3 -B -m shared.migration $(SHARED_RUN)/migrate
	. tools/env.sh && python3 -B -m shared.routes $(SHARED_RUN)/routes
	python3 -B -m shared.migration_archive $(SHARED_RUN)
migration-audit:
	python3 -B -m shared.migration_archive
shared-all: shared-audit transfer-audit migration-audit
	python3 -B -m shared.cost
	python3 -B -m shared.demo
	python3 -B -m shared.claims
.PHONY: shared-replay shared-native
shared-replay:
	python3 -B -m shared.demo --write
shared-native:
	python3 -B -m shared.cost $(SHARED_RUN)/native

.PHONY: turning-audit turning-full
turning-audit:
	python3 -B -m turning.boxes
	python3 -B -m turning.demo
	python3 -B -m turning.audit
	python3 -B -m turning.distance
turning-full:
	. tools/env.sh && python3 -B -m turning.study runs/turning-$(TAG)
	python3 -B -m turning.audit --compare runs/turning-$(TAG)

.PHONY: crossing-audit crossing-raw crossing-live crossing-full
crossing-audit:
	python3 -B -m crossing.study check
	python3 -B -m crossing.audit
	python3 -B -m crossing.receipts
	python3 -B -m crossing.boundary
	python3 -B -m crossing.odds
	python3 -B -m crossing.frontier runs/verify-$$(date +%s)-$$$$
	python3 -B -m crossing.terminal runs/terminal-$$(date +%s)-$$$$
	python3 -B -m crossing.demo --check
	mkdir -p tmp
	c++ -O3 -std=c++17 crossing/attack.cpp -o tmp/cross-attack
	tmp/cross-attack >tmp/cross-census.json
	cmp tmp/cross-census.json crossing/census.json
	python3 -B -m unittest discover -s tests -p test_crossing.py -v
crossing-raw: crossing-audit
	python3 -B -m crossing.audit --full
crossing-live:
	. tools/env.sh && python3 -B -m crossing.core runs/cross-fit-$(TAG)
	. tools/env.sh && python3 -B -m crossing.counts runs/cross-odds-$(TAG) runs/cross-fit-$(TAG)
	. tools/env.sh && python3 -B -m crossing.fork runs/cross-fork-$(TAG) runs/cross-fit-$(TAG)
	python3 -B -m crossing.compare runs/cross-fork-$(TAG)
crossing-full: crossing-live
	. tools/env.sh && python3 -B -m crossing.replay runs/cross-live-$(TAG) runs/cross-fit-$(TAG) 51000 32 4 384
	. tools/env.sh && python3 -B -m crossing.dispatch runs/cross-fast-$(TAG) runs/cross-fit-$(TAG) runs/cross-live-$(TAG)
	python3 -B -m crossing.compare runs/cross-fork-$(TAG) runs/cross-live-$(TAG) runs/cross-fast-$(TAG)
.PHONY: crossing-paper
crossing-paper:
	python3 -B -m crossing.demo
	$(MAKE) crossing-audit
	$(REPORT_PY) -B -m crossing.paper
	pdftotext -layout output/pdf/sixteen.pdf - | python3 -B -m crossing.check_paper

.PHONY: unseen-audit unseen-full
unseen-audit:
	python3 -B -m unseen.audit
unseen-full:
	. tools/env.sh && python3 -B -m unseen.board runs/unseen-board-$(TAG)
	. tools/env.sh && python3 -B -m unseen.study run runs/unseen-full-$(TAG) runs/unseen-board-$(TAG)
	python3 -B -m unseen.audit --live runs/unseen-full-$(TAG)

.PHONY: unseen-twins unseen-twins-live
unseen-twins:
	python3 -B -m unseen.counterexample
unseen-twins-live:
	. tools/env.sh && python3 -B -m unseen.board runs/unseen-board-$(TAG)
	. tools/env.sh && python3 -B -m unseen.twins runs/unseen-twins-$(TAG) runs/unseen-board-$(TAG)
	python3 -B -m unseen.counterexample --live runs/unseen-twins-$(TAG)

.PHONY: unseen-fault unseen-fault-live
unseen-fault:
	python3 -B -m unseen.fault
unseen-fault-live:
	. tools/env.sh && python3 -B -m unseen.fault run runs/unseen-fault-$(TAG)
	python3 -B -m unseen.fault live runs/unseen-fault-$(TAG)
.PHONY: unseen-native unseen-demo unseen-all unseen-paper
unseen-native:
	python3 -B -m unseen.native
unseen-demo:
	python3 -B -m unseen.demo
unseen-all: unseen-audit unseen-twins unseen-fault unseen-demo
	python3 -B -m unseen.costs
	python3 -B -m unittest discover -s tests -p test_unseen.py -v
unseen-paper: unseen-all
	$(REPORT_PY) -B -m unseen.paper

.PHONY: rewire-audit rewire-live rewire-aliases rewire-bits
rewire-audit:
	python3 -B -m rewire.audit
	python3 -B -m rewire.break_clock
	python3 -B -m rewire.boundary
rewire-live:
	. tools/env.sh && python3 -B -m rewire.resume runs/rewire-$(TAG)
	python3 -B -m rewire.audit --live runs/rewire-$(TAG)
	python3 -B -m rewire.capacity runs/rewire-$(TAG)
rewire-aliases:
	. tools/env.sh && python3 -B -m rewire.aliases runs/rewire-aliases-$(TAG)
rewire-bits:
	. tools/env.sh && python3 -B -m rewire.archive roundtrip

.PHONY: rewire-screens rewire-screen-live rewire-native
rewire-screens:
	python3 -B -m rewire.screen_audit
	python3 -B -m rewire.dual_audit
rewire-screen-live:
	. tools/env.sh && python3 -B -m rewire.screen run runs/rewire-$(TAG)
	python3 -B -m rewire.screen_audit --live runs/rewire-$(TAG)
	. tools/env.sh && python3 -B -m rewire.dual run runs/rewire-$(TAG)
	python3 -B -m rewire.dual_audit --live runs/rewire-$(TAG)
rewire-native:
	python3 -B -m rewire.native

.PHONY: rewire-unused
rewire-unused:
	. tools/env.sh && python3 -B -m rewire.unused runs/rewire-unused-$(TAG)

.PHONY: rewire-probes rewire-probes-live rewire-all
rewire-probes:
	python3 -B -m rewire.repair
	python3 -B -m rewire.retries
	python3 -B -m rewire.probe_audit
rewire-probes-live:
	. tools/env.sh && python3 -B -m rewire.questions run runs/rewire-$(TAG)
	python3 -B -m rewire.probe_audit --live runs/rewire-$(TAG)
rewire-all: rewire-audit rewire-screens rewire-probes
	python3 -B -m rewire.costs
	python3 -B -m rewire.unused
	python3 -B -m rewire.check_report
	python3 -B -m unittest discover -s tests -p test_rewire.py -v

.PHONY: rewire-demo rewire-paper
rewire-demo:
	python3 -B -m rewire.demo
rewire-paper: rewire-all rewire-demo
	$(REPORT_PY) -B -m rewire.paper
	python3 -B -m rewire.check_report --pdf

# Four-letter dictionaries on independent EPFL LUTs. Offline except acquisition.
.PHONY: bridge bridge-full bridge-map bridge-rtl bridge-cec bridge-paper bridge-demo bridge-tests
bridge-tests:
	python3 -B -m unittest discover -s tests -p 'test_bridge.py' -v
bridge: bridge-tests
	python3 -B -m bridge.replay runs/bridge-check-$(TAG)
bridge-full: bridge-tests
	python3 -B -m bridge.replay runs/bridge-full-$(TAG) --full
bridge-map:
	. tools/env.sh && python3 -B -m bridge.maps $(TAG)
	cmp bridge/sources.json runs/bridge-$(TAG)/sources.json
	python3 -B -c "from bridge.maps import designs; from pathlib import Path; assert list(designs()) == list(designs(Path('runs/bridge-$(TAG)')))"
bridge-rtl:
	mkdir -p runs/bridge-rtl-$(TAG)
	c++ -std=c++17 -O3 bridge/best.cpp -o runs/bridge-rtl-$(TAG)/best
	. tools/env.sh && python3 -B -m bridge.live runs/bridge-rtl-$(TAG) runs/bridge-rtl-$(TAG)/best
bridge-cec:
	. tools/env.sh && python3 -B -m bridge.cec runs/bridge-$(TAG) runs/bridge-rtl-$(TAG) runs/bridge-cec-$(TAG)
	python3 -B -m bridge.compare runs/bridge-rtl-$(TAG) runs/bridge-cec-$(TAG)
BRIDGE_PYTHON ?= python3
bridge-paper:
	$(BRIDGE_PYTHON) -B -m bridge.paper
bridge-demo:
	python3 -B -m bridge.demo

.PHONY: bridge-readers bridge-solvers
bridge-readers:
	. tools/env.sh && python3 -B -m bridge.frames runs/bridge-readers-$(TAG)
	cmp bridge/readers.json runs/bridge-readers-$(TAG)/readers.json
bridge-solvers:
	. tools/env.sh && python3 -B -m bridge.stage_solver runs/bridge-solvers-$(TAG)
	cmp bridge/solver.json runs/bridge-solvers-$(TAG)/solver.json

.PHONY: bridge-lemma bridge-audit
bridge-lemma:
	mkdir -p runs/bridge-lemma-$(TAG)
	. tools/env.sh && python3 -B -m bridge.lemma runs/bridge-lemma-$(TAG)/lemma.json
	cmp bridge/lemma.json runs/bridge-lemma-$(TAG)/lemma.json
bridge-audit:
	python3 -B -m bridge.audit

.PHONY: seven seven-test seven-rebuild seven-hints
seven:
	python3 -B seven/upper.py
	python3 -B seven/check.py
seven-test:
	python3 -B -m unittest discover -s tests -p 'test_seven*.py' -v

.PHONY: seven-transfer
seven-transfer:
	python3 -B seven/transfer.py
seven-hints:
	. tools/env.sh && python3 -B -m seven.hints runs/seven-$(TAG)/hints
seven-rebuild: seven-hints
	python3 -B -m seven.generate runs/seven-$(TAG)/hints runs/seven-$(TAG)/proof
	python3 -B -m seven.search runs/seven-$(TAG)/cert.json
	cmp seven/cert.json runs/seven-$(TAG)/cert.json
	cmp seven/layer.jsonl.xz runs/seven-$(TAG)/proof/layer.jsonl.xz
	$(MAKE) seven

.PHONY: seven-coverage seven-extra
seven-coverage:
	python3 -B -m seven.coverage
seven-extra:
	. tools/env.sh && python3 -B -m seven.extra runs/seven-$(TAG)/extra
	cmp seven/extra.jsonl.xz runs/seven-$(TAG)/extra/extra.jsonl.xz
	$(MAKE) seven-coverage

.PHONY: seven-paper
seven-paper:
	$(REPORT_PY) -B -m seven.paper

.PHONY: seven-demo
seven-demo:
	python3 -B -m seven.demo

.PHONY: seven-sensitivity
seven-sensitivity:
	python3 -B -m seven.sensitivity

.PHONY: seven-audit
seven-audit: seven seven-test seven-coverage
	python3 -B -m seven.audit

.PHONY: eighth eighth-test eighth-rebuild
eighth:
	python3 -B -m eighth.margin
	python3 -B seven/upper.py
	python3 -B eighth/check.py
	python3 -B -m eighth.witness
	python3 -B -m eighth.reprice
	python3 -B -m eighth.moves

eighth-test:
	python3 -B -m unittest discover -s tests -p test_eighth.py -v

eighth-rebuild:
	@test -n "$(TAG)" || (echo "use TAG=fresh"; exit 1)
	. tools/env.sh && python3 -B -m eighth.rebuild runs/eighth-$(TAG)

.PHONY: eighth-optimum
eighth-optimum:
	python3 -B -m eighth.ties
	python3 -B -m eighth.verify_optimum
	python3 -B -m eighth.edge

.PHONY: eighth-paper
eighth-paper:
	$(REPORT_PY) -B -m eighth.paper

.PHONY: eighth-demo eighth-audit
eighth-demo:
	python3 -B -m eighth.demo

.PHONY: eighth-review
eighth-review:
	python3 -B eighth/referee.py seven/layer.jsonl.xz eighth/proof.jsonl.xz
	python3 -B -m eighth.six_letters
	python3 -B -m eighth.bytespace
	python3 -B -m eighth.orders

eighth-audit: eighth eighth-test eighth-optimum eighth-review
	python3 -B -m eighth.audit

.PHONY: storage
storage:
	python3 -B tools/run_budget.py

.PHONY: returns cut-bound report-replay
returns:
	python3 -B -m journal.returns
	python3 -B -m journal.return_check
	python3 -B -m flagship.delivery
	python3 -B -m unittest discover -s tests -p 'test_returns.py' -v
cut-bound:
	python3 -B -m flagship.certificate
	python3 -B -m bridge.cut_bound
	python3 -B -m unittest discover -s tests -p 'test_cut_bound.py' -v
report-replay:
	python3 -B tools/replay_reports.py tmp/checked-$$(date +%s)-$$$$

.PHONY: windows windows-traces
windows:
	python3 -B -m journal.windows.decision
	python3 -B -m journal.windows.partial
	python3 -B -m journal.windows.box
	python3 -B -m journal.windows.pressure
	python3 -B -m journal.windows.joint
	python3 -B -m unittest discover -s tests -p 'test_joint.py' -v
	python3 -B -m unittest discover -s tests -p 'test_windows.py' -v
	python3 -B -m unittest discover -s tests -p 'test_partial.py' -v
	python3 -B -m unittest discover -s tests -p 'test_price_box.py' -v

windows-traces: windows
	python3 -B -m journal.windows.study

.PHONY: compound compound-audit compound-proof compound-paper
compound: compound-audit
compound-audit:
	python3 -B -m compound.evidence
	python3 -B -m compound.check_forecast
	python3 -B -m compound.prices
	python3 -B -m compound.others
	python3 -B -m unittest discover -s tests -p 'test_compound*.py' -v
compound-proof:
	python3 -B -m compound.proof
compound-paper:
	python3 -B -m compound.paper
