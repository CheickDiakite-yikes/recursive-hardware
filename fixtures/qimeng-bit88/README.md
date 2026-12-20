# QiMeng CPU v1 · one regenerated output bit

This experiment regenerates cluster 1, output 88, which corresponds to bit 7 of RISC-V register x2. It tests a reduced allocation on a Linux host. It does not benchmark Apple Silicon, synthesize FPGA hardware, or demonstrate a speedup from self-design.

## Verify the included results offline

From this unzipped directory, run `python3 check.py` with Python 3.10 or later. No third-party packages are required. The checker parses the combinational assignments emitted by this generator in two-state Boolean logic. It does not cover timing, four-state semantics or a full CPU.

- `regenerated.v` is the fresh generator output. `published.v` is the upstream reference module.
- `check.py` checks x2 bit 7 on 163,840 no-fault loads using a separate RISC-V load model, repeats with a deliberately wrong wire, and enumerates all relevant free inputs for five load types. Load data are already supplied to the module. The test omits memory access, alignment and traps.
- The final check enumerates every assignment of the union of input bits referenced by both circuits. Unreferenced bits cannot affect the result. Agreement proves equivalence to this published equation under those assumptions. An upstream bug shared by both would survive that check.
- `verify_qimeng.py` provides the parser and independent load patterns. Its separate 27-output mode requires additional upstream modules. Run `check.py` for this single-output package.

## Regeneration recipe

The source is [QiMeng-IPRC/QiMeng-cpu-v1](https://github.com/QiMeng-IPRC/QiMeng-cpu-v1/tree/7a90772dd18e1ddafa69423a6771ca4abb429d8f/code/demo/CPU/cluster_1), by Shuyao Cheng and coauthors. The reference is [module_output_bit_88.v](https://github.com/QiMeng-IPRC/QiMeng-cpu-v1/blob/7a90772dd18e1ddafa69423a6771ca4abb429d8f/code/result/CPU/cluster_1/rtl/module_output_bit_88.v). Credit to the authors for the method, generator and reference. The project lists [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) on its home page. This package is shared on the same terms. The upstream reference is unchanged. The newly generated module may have a different network and training metadata.

On Linux x86-64, I copied the demo C++ source and headers to an isolated directory preserving the demo/CPU/cluster_1 layout. I created an empty result/CPU/cluster_1/rtl directory in parallel with demo. The upstream program skips generation if a matching output already exists. I changed only the constant parameter_max_BDD_width in BSD.cpp from 1000000 to 1024. From demo/CPU/cluster_1 I compiled and ran the generator with these commands.

```sh
g++ -O3 -std=gnu++17 BSD.cpp -o bsd
prlimit --as=3758096384 --cpu=140 --fsize=10000000 ./bsd 88
```

This is a record of the Linux run with GCC 14.2.0. The generator uses time-based randomness. Another run could produce a different design. The original uses GNU headers and the limits above are Linux-specific. Only the Python checker is intended to be portable to macOS as-is. Do not apply this capacity cap to arbitrary outputs. The generator assumes its arrays are large enough. A general port should grow rows on demand with bounds checks. The original scratch allocation requests approximately 40.36 GB of logical storage for simplify_list alone, assuming one-byte bool. The operating system may leave much of that uncommitted.

## Measurement

The isolated generator and its built-in test completed in 92.159 s of wall time, excluding compilation and the independent Python checks. Python's resource.getrusage(RUSAGE_CHILDREN).ru_maxrss reported 1,879,588 KiB (about 1.79 GiB) for this Linux run. The largest logged layer width was five. These are single-run observations for output 88 only. The reference header reports 81 nodes, the fresh output 85. No inference about silicon area or speed follows from node counts alone. See results.txt for the independent tests and run.log for the generator's progress.
