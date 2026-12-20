# Robustness to the two-cell margin

Exploratory study planned on 20 December 2026 **after** seeing the locked results and the service-delay sweep. The parallel bank fits by two combinational cells. Does its advantage rely on that knife-edge fit? Physically instantiate fixed, time-shared alternatives with widths 16, 8, 4, 2 and 1 output cells per cycle. Keep PicoRV32, program, 32 KiB RAM, package, caps, clock, seeds and all 256 opcode choices unchanged. Only the PCPI implementation changes. Each width should hold the CPU for 32/width minus one extra cycles. Require an independent bounded transaction proof over legal and illegal requests, the same architectural outputs and fixed-work transcripts, and include losses and non-fitting designs.

Use every available fixed-work search on the exact same images, including rejected continuations. Report the matched three-search total on all fully admitted chains, and separately total over all attempted searches, area, FF, RAM, DSP, minimum frequency, count of individual wins and forecast residuals. Compare to staged hardware at 25 MHz and test a hypothetical cap of 2,300 cells as a diagnostic only. A stricter cap could also disqualify staged cores. This test does not re-adjudicate any candidate or change the primary protocol. We select no winner in advance, and the fastest passing width chosen after inspecting these data is descriptive.

## Result

The 16-output implementation used 2,266 combinational cells, comfortably below the original cap, and reduced aggregate cycles by 22.64% over staging on the 264 searches in the complete-chain subset. Width four used 2,178 cells and won all 264 comparisons by 15.21% in aggregate. Width two increased cell count to 2,199 and won 171. Width one saved logic but lost every comparison. The 1,440 additional executions replayed all 288 searches across all five narrower variants. Their event timestamps and normalized transaction streams matched the additive timing model. This is a post hoc design curve, without a new independent sample.

Each stage of the iterative unit assumes stable request and operand inputs until acknowledgment. The symbolic check uses one reset, one legal or illegal request over the service interval, then idle. Every actual operation also checks operand stability and output at retirement. All designs were synthesized with the changed extension and its clock connected to the same PicoRV32. The 32-output reference reuses the original single-cycle data.

```sh
. tools/env.sh
python3 -B -m ring.folded.build runs/ring/fold01
python3 -B -m ring.folded.run ring/evidence/study.zip runs/ring/fold01
python3 -B -m ring.folded.run pack runs/ring/fold01 tmp/folded.zip
python3 -B -m ring.folded.analyze ring/evidence/study.zip tmp/folded.zip tmp/folded.csv
```

The recorded package is [folded.zip](../evidence/folded.zip). The hardware sources, proof reports, placements, event traces, transaction digests, and step receipts are included. Full binary transaction records stay in runs/. The published [table](../tables/folded.csv) has combined counts for all workloads and counts for the admitted chains.
