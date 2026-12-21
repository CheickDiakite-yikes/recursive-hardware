# External anchors · 21 December 2026 UTC

Queried primary literature for FPGA area and time multiplexing with binary operations, run-time specialization of FIR filters and coefficient replacement overhead, and online temporal controls. The following directly change the design.

* Bruneel, Heirman and Stroobandt, [ACM TODAES 16(4), 2011](https://heirman.net/papers/todaes2011.pdf), §7.1, Tables VII–X. Parameterized reconfiguration on Virtex-II Pro makes an adaptive filter look much better than a full synthesis charge. Their Table X includes both parameter evaluation and reconfiguration. Neither latency transfers to ECP5. Report zero switch cost first and solve for the tolerable delay, separately from a conventional rebuild. The work starts with designers providing a parameterized circuit. It does not test the learned circuit running its next design search.
* Umuroglu et al., [FINN](https://arxiv.org/pdf/1612.07119), §4.4.1, Fig. 8. The number of physical lanes and processing elements trades off throughput and space in a binary inference engine. Here we instead share a pair of shifts inside one processor instruction. A slow full bank is a meaningful comparator even if every direct parallel implementation attempted is too large. Neither work was rerun and no external code was imported.

## Data and license

E. Alpaydin and C. Kaynak, 1998, [Optical Recognition of Handwritten Digits](https://doi.org/10.24432/C50P49), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [original description](https://archive.ics.uci.edu/dataset/80/optical+recognition+of+handwritten+digits) gives 30 training and 13 distinct test writers. The release comes from UCI's download endpoint. Local SHA-256 0d7b054fea010270e9b3f06411c654c5e59547732ad626381980baffe0a23fb0. We derive binary signals and inject noise for a secondary evaluation of denoising. Digit labels are discarded. This is not a classification benchmark. Derived signals retain the stated attribution and license. No other UCI material is needed.

## Explaining the image failure

A subsequent search for binary median filters and discrete denoising under Hamming loss led to Weissman et al., [Universal Discrete Denoising, Known Channel](https://web.stanford.edu/~tsachy/pdf_files/Universal%20Discrete%20Denoising%20Known%20Channel.pdf), subsection D on special cases (binary symmetric channel) and §VII-B on context size. Their algorithm estimates context statistics using noisy observations. We have labeled calibration data and a fully specified corruption process, so the independent check uses elementary finite conditional risk with supervised frequencies. We do not claim a new general-purpose denoiser or priority for the risk identity.
