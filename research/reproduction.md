# Independent-directory replay • 20 December 2026

On the original Apple Silicon host, a shallow public clone at bd2f95b was used with the same installed tools. This checks checkout completeness and reproducibility on one host. It does not provide independent laboratory confirmation. No raw run directories were copied into the clone. The portable evidence is part of the checkout.

1. `make minimal`, `make miter`, `make live`, `make audit`, and `make paper` each exited zero. All 14 tests passed. The HDL miter produced a fault witness. Seed 693's four restored traces agreed byte for byte. Comparing CSVs, generated TeX tables and extracted text gave identical results.
2. The initial PDF differed in metadata. Rebuilding both directories with `SOURCE_DATE_EPOCH=1797799680 make paper` gave identical SHA-256 52360fcdf55609e42add58736eef5b60300dff3640bad9c3d1725c0724575ecd. The current Makefile sets this epoch for Tectonic. The TeX source is unchanged.
3. `make adaptive TAG=second` in the clone built from scratch. From the original directory, `python3 -B analysis/compare.py .local/clean-01/runs second` matched images, 235 boot and execution logs, both studies' pairs and admission decisions, the control comparisons and the utilization and frequency metrics of all 24 routes. Run `python3 -B analysis/compare.py runs second` within a fresh current checkout after the Make command to repeat. The comparison excludes process wall times and native batch durations. The second host median was 1.3545 microseconds per suite versus 1.4232 in the paper.
4. The original workspace separately reran the bounded proof, all three hardware fault controls and adverse seed 441. Output files under runs/clean02, runs/fault02, runs/formal02 and runs/start/adverse.log are local. Negative controls and the initial formal evidence are included in the public subset.

| File | SHA-256 |
|---|---|
| analysis/hardware.csv | c490aa66341cadd0e7aa2f8bfd17c15970fa7424aa94160e055afac169cba9da |
| analysis/pairs.csv | a416954dd4f97cd8e02bfdaa7e06f68aad14e49513cf69a4152cfabb86f7d449 |
| analysis/fixed.csv | e450367da77270c6d425c00951c1abb5bceef9aabf827347add7722eab6198b5 |
| paper/forks.tex | 50fcf2e30bb2b4f4ec0b263bf6b31a6115a7fa13aa7d47a7cefe96636c9f6dbf |
