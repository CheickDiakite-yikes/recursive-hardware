# What would count as feedback?
Primary-source audit • 20 December 2026 UTC • interim

The most serious objection is compositional. Warp processing already profiles programs and turns hot regions into hardware. Evolution engines already accelerate circuit search. Instruction selection already trades estimated savings against clock degradation. Running such a selector on its target can yield a large, predictable speedup with a static winner. Even a perfectly reproduced fork cannot establish the value of *repeated* adaptation unless it beats a comparably funded one-shot solution. A profile can also be cheaper to predict than to measure. Our pilots exhibit both objections.

For each work below the tests are (a) whether the designed circuitry executed the design computation for a successor and (b) whether **disabling it** changed the next verified discovery at matched resources. Unless specified, neither comparison was located in the inspected sections. Absence here is limited evidence. No priority claim.

## Evidence and scope

* Cheng et al., [IJCAI 2024 proceedings, pp. 3843–3853](https://doi.org/10.24963/ijcai.2024/425), §§3, 4.1–4.2, figs. 5–6 and Appendix C, Algorithmic parameters. [Earlier preprint v2](https://arxiv.org/pdf/2306.12456v2), Fig. 3, Methods p. 24. The implementation ran on a Linux cluster with 68 dual-Xeon Gold 6230 servers. Boolean speculation diagrams learn output equations from examples. Physical design followed. The fabricated CPU ran Linux and benchmarks. The comparison with older processors concerns workload performance. We found no generation stage reported running on that chip and no measurement of a cheaper next chip. Proceedings PDF SHA-256 70cee7337a7195b18cef3195425a228c97f7bd556f31016e12b5fdc5c18f7103. The paper's parameter settings are distinct from the release and the archived patch.
* [Cheng et al., QiMeng-CPU-v2 v1](https://arxiv.org/pdf/2505.03195v1), §4, Tables 1–2 and text before §4.1. The learned dependencies support a four-ALU design. Design/evaluation host specified as CentOS with dual Xeon Gold 6230 and 512G memory. Commercial simulation and a ZCU104 FPGA are both used. Dhrystone and CoreMark exercise the target. The paper does not put the training program on v1. [System report](https://arxiv.org/pdf/2506.05007), pp. 3–4 and §V, cites the CPU work and outlines a future feedback loop. The [lab's Chinese announcement](https://sklp.ict.ac.cn/xwzx/202510/t20251021_785126.html), final 自演进 paragraph, also frames the integrated loop as a goal. No verified runnable v2 release used here.
* Vašíček and Sekanina, [EuroGP 2008 author PDF](https://www.vut.cz/www_base/vav_priloha.php?prilohaID=278735&vavID=30754), [publication record](https://www.fit.vut.cz/research/result/c30754/.en), §§3–4.1, Tables 1–2. Designers supplied genetic, fitness and virtual circuit logic on Virtex II Pro XC2VP50. Candidate circuits change inside that substrate. Compare the 12-vector configuration using 87.4% of function generators and the 32-bit parallel 3 GHz Xeon baseline. Reported digital-circuit evaluation speedup there is 27× at 100 MHz. No evidence the evolved circuit replaces the evolution engine. Code not inspected. We need a fixed accelerator comparator.
* Rezunov et al., [CIDRE, ICCAD 2025](https://doi.org/10.1109/ICCAD66269.2025.11240781), [author manuscript v2](https://arxiv.org/pdf/2509.15782v2), Fig. 5, Algorithm 1, §IV Table I and Fig. 9. Binary data-flow graphs, dynamic block counts, overlapping cover selection with two-candidate lookahead, nML integration. Three-stage trv64p3, GCC -O2, eight MiBench/Embench programs. Estimated cycles from profiling, clock and area from Synopsys synthesis with academic 32/28 nm library. A different CIDRE GitHub hit concerns serverless orchestration. We did not obtain that ASIP tool flow. Here we enumerate all covers in our tiny grammar, use actual guest cycles, compare routed frequencies and expose whole-system cost. This is a bounded analogue. No unrestricted binary graph mining or exact reproduction.
* Gupta et al., [ArchAgent v1](https://arxiv.org/pdf/2602.22425v1), §3, Tables 1–2, Policy12 discussion p. 10. Agent-generated replacement policies use ChampSim traces and comparisons including Mockingjay. A length penalty and manual checks address feasibility imperfectly. An optimized-out assertion allowed lost writes. IPC could increase with incorrect execution. No equivalent RTL closure in that example. We use explicit exceptions, negative witnesses, per-op retirement and independent answer checks. No independent execution of their agent stack.
* Architect Labs, [Redwood v2](https://arxiv.org/pdf/2608.26418v2), project report, §§IV–V, Figs. 11–14. Nano inference on AMD Versal VPK180 is separate from modeled larger configurations. Human specification, generated verification collateral, UVM, proprietary formal engine and FPGA checks. Reported coverage and deployment do not substitute for an independently replayable proof. The chip runs inference. We did not find an experiment timing the next design search on it. Proprietary flow unavailable for this audit.
* Lysecky and Vahid, [DATE 2005 author PDF](https://www.cs.ucr.edu/~vahid/pubs/date05_warp_microblaze.pdf), Fig. 3 and Figs. 6–7. A dynamic partitioner can run on another MicroBlaze or share the application core. The evaluation uses ROCPART and trace-based VHDL simulation of the configurable logic with UMC 0.18 µm synthesis. This is particularly close architecturally. It targets application regions. The experiment to seek is whether the partitioner accelerates *its own* partitioning. No source replayed.
* [Chinese custom instruction work, DOI 10.11772/j.issn.1001-9081.2018010062](https://www.joca.cn/EN/10.11772/j.issn.1001-9081.2018010062), abstract only. HLS subgraph enumeration and critical-path selection. Platform and code unresolved. Kept as a lead. [HardwareRSI v1](https://arxiv.org/pdf/2611.39816v1), Fig. 1, is a counterexample to broad rhetoric about hardware improvement. A robot actually uses newly designed gripper attachments for further interaction. Lift time and processor design cost answer different questions. No robotics baseline imported.

## Code provenance

Inspected [cluster_1 at the pinned commit](https://github.com/QiMeng-IPRC/QiMeng-cpu-v1/tree/7a90772dd18e1ddafa69423a6771ca4abb429d8f/code/demo/CPU/cluster_1), directory inventory in runs/start/cluster.json. BSD.cpp SHA-256 in runs/start/versions.txt. Lines 33, 48–52, 87–88, 729 allocate fixed-width arrays. Lines 1347 and 1449 index with next width minus one, 1788–1802 return early on existing names, 1901 seeds from time, 1936–1942 shorten rows beyond the first thousand. A width cap alone cannot bound the column index. We ran no upstream a.out, generation or unguarded patched variant. [Public equation](https://github.com/QiMeng-IPRC/QiMeng-cpu-v1/blob/7a90772dd18e1ddafa69423a6771ca4abb429d8f/code/result/CPU/cluster_1/rtl/module_output_bit_88.v) matches runs/start/public.v. Original CC BY-SA 4.0 attribution and changes in fixtures/qimeng-bit88/README.md. PicoRV32 permission notice retained in vendor/picorv32.v. Used [revision ef203c2](https://github.com/YosysHQ/picorv32/tree/ef203c2b0a3fb793280f5114941416c425c5b461) including its RVFI instrumentation.

## Search log and unresolved leads

Web, full-text arXiv search and targeted PDF inspection, 20 December 2026. Queries included “启蒙处理器 处理器自设计 自举 自演化硬件 指令集自动扩展”, “启蒙处理器 自己设计自己 运行 自举”, “指令集自动扩展 可重构处理器”, “self-hosted FPGA synthesis”, “recursive self-improvement hardware FPGA”, “warp processors dynamic hardware synthesis on-chip CAD”, “Hardware Accelerators for Cartesian Genetic Programming” with FPGA and citations, “logic synthesis FPGA acceleration boolean resubstitution GPU”, the supplied titles, and GitHub searches for v2, CIDRE and ArchAgent. Followed v2 back to v1 and forward to the broader system report, CIDRE back to its selection heuristic and warp work to its MicroBlaze evaluation. Search coverage remains partial. Follow up GPU logic resubstitution, online CGP, self-hosted place-and-route, accelerator/compiler co-design and code releases before any novelty statement. The arXiv status here refers to the versions inspected, without ruling out subsequent publication.

## Ring-rule study • additional search on 20 December 2026 UTC

Searches included “second-order reversible cellular automata local rule inference initial terminal states”, “identification of cellular automata missing steps”, “cellular automata rule inference full observation neighborhood”, “元胞自动机 规则辨识 二阶 可逆元胞自动机 状态 重构 观测 逆问题 规则反演” and “second-order CAM Margolus”. The Chinese search did not supply a primary method we could verify for this exact question. Related-work searches followed references from the Gdańsk survey and the second-order model. These are checks on the benchmark and comparator, separate from the hardware-feedback search above.

* [Toffoli and Margolus, Cellular Automata Machines, MIT Press 1987](https://people.csail.mit.edu/nhm/cam-book.pdf#page=154), ch. 14, Eq. 14.2. Established second-order construction. The printed equation in the indexed extract was accessible, full book fetch was inconsistent. The matching Boolean rule is explicit in [Formenti and Kamilya, GASCom 2026, EPTCS 445, pp. 95–103](https://doi.org/10.4204/EPTCS.445.12), Eq. 1. They study periodic dynamics, especially rule 115. No hardware feedback evaluation is required by that mathematical question. No code used.
* [Billings and Yang, 2003](https://eprints.whiterose.ac.uk/id/eprint/791/1/billingssa4.pdf), §§II.B–C and III.A–B. Local transition tables, Boolean and polynomial descriptions and orthogonal least squares for identification. This challenges treating expensive circuit search as intrinsic to fitting a table. A trajectory can permit direct recovery. Our input is restricted to a delayed endpoint, and the prefix is supplied only after it has been fitted. No implementation or CPU timing comparison imported.
* [Bołt, Baetens and De Baets, CEC 2015](https://biblio.ugent.be/publication/8510598), [manuscript v1](https://arxiv.org/pdf/1508.05752v1), §II, Proposition 3 and Fact 4. The compatible-rule set matters, and multiple partial observations can reduce it. Their time gaps can be unknown. Here the period is given and the observation is only one word of the second-order state. No software replay or shared timing baseline.
* [Nichele and Tufte, IEEE CEC 2010](https://www.nichele.eu/files/nichele_cec2010.pdf), Fig. 1 and §§III–IV. They vary target attractors and trajectories in an evolutionary CA experiment. This motivates reporting endpoint ambiguity separately. We have not replicated their optimizer. None of these rule studies supplied a comparison against executing the next instruction-selection step on newly fitted hardware.
* [NVIDIA PTX ISA 8.0, §9.7.7.6](https://docs.nvidia.com/cuda/archive/12.0.1/parallel-thread-execution/index.html#logic-and-shift-instructions-lop3) documents immediate-indexed arbitrary ternary Boolean computation. Our fixed unit wires neighbors and adds an XOR with the previous state on PicoRV32. It runs the entire family with the same PCPI latency as any specialized member. This is the strongest objection to claiming a hardware-redesign benefit from this grammar. We use no CUDA code or GPU measurements.

The finite identification check is in [theory/RESULTS.md](../ring/theory/RESULTS.md). Neither a new CA update construction nor priority for the observation criterion is claimed.

### New evidence on software optimization for unfamiliar hardware

20 December 2026. Searched "site:openai.com Etched Kimi-K3 MLA 97% 28 hours" and the corresponding Etched domain. [OpenAI and Etched, December 18 project report](https://openai.com/index/faster-inference-with-etched/), sections on near-roofline performance and unfamiliar hardware. The authors supplied target documentation. Models generated and optimized inference software for Etched's architecture. They report a Kimi-K3 attention kernel reaching 97% of an estimated compute/bandwidth bound in 28 hours with cosine similarity above 0.999. Separately, throughput per chip on an already optimized Kimi-K3 prefill implementation rose 14.2% in 30 hours. One is utilization of a modeled limit, the other a relative improvement against a prior implementation. The report does not provide enough public inputs here to reproduce the denominator, audit training-data exclusion, establish independent replication or identify the machine that executed optimization. It does not report disabling the improved kernel during a new round of kernel development.

The relevant challenge is to pair a strong comparator with an explicit model and out-of-sample error. A constrained serial CPU need not have a meaningful floating-point roofline. We instead predict every event time under added PCPI service delay, then compare predictions with new RTL executions at those delays. We count host redesign cost, fixed-work speed and deadline effects separately. Our workload is integer rule fitting and no throughput comparison to Etched is meaningful.

### Correction on feedback in Redwood · 21 December 2026 UTC

Our earlier entry missed §V.D, p. 7, Fig. 15 of the [Redwood report](https://arxiv.org/pdf/2608.26418) and the accompanying [Architect Labs description](https://architectlabs.com/blog/redwood). The team specifically reports sampling Qwen3 running on Redwood via an endpoint in its design system, finding timing and kernel improvements for its own operations and contributing to a future generation. That **is** a reported feedback path. Treating the work as inference alone understates the precedent. We did not locate a shared-state disabled comparison with identical work and resources, a complete cost ledger or a public reproduction of that intervention. The authors' accounting of inference cost is not a measurement of total redesign cost.

Searches included “self-hosting processor accelerates its own instruction set extension identification”, “accelerate itself synthesis hardware on-chip FPGA warp processor”, “recursive self-improvement hardware processor” and the Architect Labs site for Redwood feedback. Rechecked CIDRE Algorithm 1. For the new pilot the scientific question is whether the miner's own rewritten binary changes what it can discover or merely speeds up a predictable list. Ordinary binary extraction, dynamic weighting and the broad idea of hardware contributing to its successor all have strong precedents.

### Rebuilding a CPU and rewriting binaries

21 December 2026 UTC. Searched “self-hosting logic synthesis FPGA PnR on its own FPGA RISC-V”, “custom instructions equivalent trace projection instruction counts” and “自动 指令扩展 二进制 运行时 可重构 自举 处理器 自我优化”. [Somlo, FOSDEM 2023, final abstract paragraph](https://archive.fosdem.org/2023/schedule/event/rv_selfhosting_all_the_way_down/) describes Rocket plus LiteX on a physical Lattice ECP5 running Fedora and the Yosys/Trellis/nextpnr tools needed to rebuild its own bitstream. This talk is a particularly strong precedent for putting more of the toolchain on the target than we do. Its stated objective is a reproducible trusted stack. We did not independently rebuild the system or find a comparison of successor searches with an inherited circuit enabled and disabled in the abstract.

[Institute of Software, Chinese Academy of Sciences, Chimera announcement, 16 October 2025](https://is.cas.cn/xwdt2016/kyjz2016/202510/t20251016_7991031.html), system and evaluation paragraphs. The researchers describe RISC-V binary rewriting to migrate applications across heterogeneous cores and comparisons to MELF, Safer and FAM. The institute reports acceptance at EuroSys 2026. We inspected the institute's summary only. Platform details, code and full methodology remain to check. Our relocator accepts a much narrower direct-branch subset. The study cannot claim binary rewriting, building one's own bitstream or generating useful extensions as new methods. The combination of a self-targeting miner and a constructive software replay is the narrower object worth evaluating against further literature.

### When can overlapping fusions be planned exactly?

21 December 2026 UTC. Follow-up queries included “greedy optimal instruction fusion superinstructions dynamic programming”, “instruction set extensions greedy optimal selection two inputs Atasu”, “colored interval matching adjacent contractions approximation”, “optimal tokenization byte pair encoding compression utility” and “最优 指令选择 动态规划 贪心算法 指令融合 自定义指令 扩展 RISC-V”. Results in Chinese did not resolve the theorem's provenance. Primary sections below were inspected. No external implementation or benchmark was executed for this comparison.

* [Ertl and Gregg, EuroForth 2003, p. 4, static superinstruction selection](https://www.complang.tuwien.ac.at/anton/euroforth/ef03/ertl-gregg03.pdf). Gforth's earlier process extended the previous primitive and needed prefixes. Their counterexample prefers a longer match beginning one word later. Their dynamic programming alternative is a direct antecedent of our static control. They optimize over a supplied vocabulary. We permit contracting every syntactically legal interval of two or three current words and charge each site.
* [Casey et al., Optimizations for a Java Interpreter Using Instruction Set Enhancement, §4.1 and Fig. 14](https://mural.maynoothuniversity.ie/id/eprint/10189/1/KC-Optimizations-2005.pdf). The Tiger interpreter generator can choose greedy or optimal parsing. A shorter parse and faster execution need not agree. Their operator set and parsing objective differ from our action budget.
* [Atasu et al., CHIPS, §VI, equations 13–15](https://www.doc.ic.ac.uk/~wl/papers/08/tcad08ka.pdf). A shared template can cover many isomorphic occurrences. Frequency aggregation and synthesis-based delay and area estimates enter selection. This is a compelling counterpoint to a one-site score. It motivates testing shared definitions and routing the complete controller. No speed comparison is justified.
* [Kozma and Voderholzer, Theoretical Analysis of Byte-Pair Encoding, §§1–3](https://arxiv.org/pdf/2411.08671). The preprint studies utility and compression length with a dictionary of pair definitions that may be applied at many occurrences. Their first-occurrence tie convention makes the analogy close. Their approximation ratios do not apply to our local two-input constraint or a cost per site. Our guarantee also cannot be applied to language model tokenizers.

A sharp 3/4 bound for our particular grammar would be a narrow mathematical result. Its origin may lie in an equivalent constrained segmentation or matching problem. The search has not established priority. The stronger objection to a systems claim is that a single-site contraction model removes precisely the shared-function economics that motivate real instruction extensions. The earlier [tie census](../bootstrap/reviewer.md) already shows how the hardware cap breaks an inference from score to deployability.

## Shared definitions, token dictionaries and collision laws

Additional searches on 21 December 2026 UTC included “recurrence-aware instruction selection”, “weighted maximum coverage dominance”, “GreedTok partition cover”, “true marginal greedy DIRECT”, “BPE replacement counts”, “random strings Poisson triple coincidences”, and “自定义指令集 扩展 重复 子图 覆盖 选择 分支 定界”. The Chinese search produced no stronger causal comparison in the material reviewed. This was a targeted check, not an exhaustive bilingual systematic review. No third-party result below was rerun. The implementations in shared/ were written for the experiment. Code availability for unrelated papers has not been verified.

* Bonzini and Pozzi's [Recurrence-Aware Instruction Set Selection for Extensible Embedded Processors](https://www.inf.usi.ch/faculty/pozzi/papers/tvlsi08.pdf), §IV and Table I, Fig. 12 and discussion, is a direct objection to claiming novelty for reusable instructions or their covering problem. Their setting already includes nonoverlapping recurrent instances. They compare exact and heuristic procedures on applications and distinguish predicted gains from simulation. Their graphs have a broader compiler scope. We have no evidence there that a selected unit ran its own next selection under a controlled disable intervention.
* The [RISC-V bit manipulation specification](https://docs.riscv.org/reference/isa/unpriv/b-st-ext.html) describes the three Zba address-generation shifts. Our G2 computes the function of sh3add. Our comparison uses custom PCPI encodings and a fourth shift in one fixed control. Standard encodings, silicon energy, memory stalls beyond our model and a native compiler targeting Zba have not been evaluated. Rediscovery of a common address operation is a credible and unsurprising explanation.
* Lim, Tan, Choo and Lauw's [A Partition Cover Approach to Tokenization](https://arxiv.org/abs/2501.06246), NeurIPS 2025, weighted maximum coverage comparison and §5.3, makes the connection between nonoverlapping replacements and vocabulary selection explicit. For maximum length three the reduction to coupons is exact. The greedy approximation proof is classical [Nemhauser, Wolsey and Fisher, 1978](https://doi.org/10.1007/BF01588971). What requires checking here is attainability under our grammar, with competing whole-word definitions.
* Ion, Mateiu, Miclaus and Popa's [How Hard Is Tokenisation?](https://arxiv.org/pdf/2611.12348), v1, §5.3 Lemma 5.3 and Theorem 5.4, treats greedy with optimal re-segmentation. Their general exchange coefficient is three, giving (1-exp(-3))/3. The length-restricted arguments in [DEDUCTIONS](../shared/DEDUCTIONS.md) use their proof technique. A short-word constant has no claim to settle their unrestricted problem. No hardware measurements are involved in these theoretical comparisons.
* Baliga, Xie and Byju's [Greedy BPE with Replacement Counts](https://arxiv.org/pdf/2611.08671v3), v3, Theorems 13-14 and Appendix A, is the closest extremal precedent. Its constant is the same as ours at length four. Its hard string already has four-symbol blocks with a progressively attractive central pair, shared sides, cyclic index offsets and multiplicities that decay geometrically up to rounding. The paper credits [Kozma and Voderholzer, extended version](https://arxiv.org/abs/2411.08671v2), Appendix B, and [Yang, preprint](https://doi.org/10.5281/zenodo.24301507) for earlier limiting examples. We checked the v3 construction directly and have not independently verified Yang's full proof. Our blocked construction does not need guards and uses distinct outer alphabets. The question here is whether the obstruction survives free optimal placement, triples competing in every round, paid nested definitions and bounded lookahead. It would be misleading to claim the constant or the middle-pair idea as new. [GreedTok analysis](https://arxiv.org/abs/2611.07346) concerns another scoring rule. We have not equated it with true marginal gain.
* The Poisson scaling is a birthday calculation. [Arratia, Goldstein and Gordon, Poisson Approximation and the Chen-Stein Method](https://dornsife.usc.edu/larry-goldstein/wp-content/uploads/sites/221/2023/06/pacs-1.pdf), birthday example including triple coincidences on PDF p. 6, is directly relevant. The local dependence calculation in [ONSET](../shared/ONSET.md) accounts for the two overlapping pair positions and sampling distinct rows. The more specific conjectured contribution is the link to the *whole* optimal surplus curve, with a deterministic criterion for arbitrary weights, a price certificate and a marked limit with two different extrema. A further priority review should include weighted maximum vertex coverage, presolve of set systems and marked occupancy processes. We make no claim of first discovery.

The hardware objection and the mathematical objection are different. The compiler can reuse a shift-add by assigning one register to both operands. The mathematical model identifies types by syntax, charges equal slot costs and suppresses inter-block transformations. A lower bound in that model need not be a lower bound on a compiler's achievable cost. A selector that actually runs faster also need not discover anything that was unavailable in advance.

## Swap distance and temporary loss, 21 December 2026 UTC

Searched for “swap local search worst-case maximum coverage”, “local search tokenization vocabulary partition cover”, “maximum coverage bounded degree k-exchange”, “分词 词表 最大覆盖 优化 词元 合并 局部搜索 交换” and “tilted cutwidth Ising dynamics barrier”. These checks supplement the compression literature above. English and Chinese queries do not exhaust it.

* [Kerkkamp and Aardal, Operations Research Letters 44 (2016), pp. 329–335](https://ir.cwi.nl/pub/25094/1-s2.0-S0167637716000419-main.pdf), sections 1.1 and 1.2, examine ratios for coverage optima under swaps of bounded size. A cap on how much a worse plan can lose at a local optimum differs from the smallest exchange beating a specified private optimum.
* [Montanari and Saberi, PNAS (2010)](https://web.stanford.edu/~montanar/RESEARCH/FILEPAP/pnas_games.pdf), equation 9 and [supplementary discussion of tilted cutwidth](https://stanford.edu/~saberi/SI.pdf), relate the cost of transitions in coordination games to cuts. The strongest objection is that a costly intermediate state in the four-letter construction is a familiar cut phenomenon in different notation. The candidate contribution is realizing it with bounded repetition, a fixed dictionary budget, every substring available and free reparsing, together with the short-word bound and the measured exact square. No priority assertion.
* These are analytical precedents. Neither comparison involves a processor designing its successor. We used no upstream hardware or code from them and did not verify code availability. See [the argument](../turning/PROOF.md) for the distinctions between a dictionary swap, a vertex change and a sequence of hardware builds.

## Should the designer deliberately make the next job harder? · 21 December 2026 UTC

Searches included "reinforcement learning acceptance criteria worse move", "only worsening acceptance operator", "reconfiguration problems on submodular functions", "ski rental predictions", "metrical task systems switching costs", "finite horizon partially observable piecewise linear", "FPGA runtime reconfiguration custom instructions", "non-monotone independent set reconfiguration", "tokenization local search swap vocabulary bounded occurrences", "动态重构 强化学习 FPGA 指令集 学习 重构 开销 决策" and "词表 优化 分词 长度 替换 局部搜索 词元 词典 构建". We followed the acceptance-operator bibliography and rechecked the direct tokenization formulation. The Chinese vocabulary queries returned little that was useful. No code or performance numbers from the sources below were used to generate our results. The review is selective. Abstract-only checks are identified.

### Learning to accept a loss is already studied

* [Arık, Toğa and Atalay, International Journal of Computational Intelligence Systems 18, 207 (2025)](https://doi.org/10.1007/s44196-025-00924-2), sections 3 and 4 and code availability. Online and offline Q-learning and deep Q-learning decide acceptance inside simulated annealing and artificial bee colony search. The authors used an i9-13900K workstation with 32 GB RAM and offer examples on request. We did not retrieve code. This directly defeats a broad originality claim about learning move acceptance.
* [Bendahi et al., IJCAI 2025, paper 984](https://www.ijcai.org/proceedings/2025/984), abstract and references. Analytical runtime results on CLIFF and JUMP functions include an operator that accepts only deteriorations. The switching mechanism differs from learning the persistence of an external workload. Compare [Correia et al., Neural Simulated Annealing](https://arxiv.org/abs/2203.02201), Fig. 1. They adapt a proposal distribution. Neither lead is evidence of a self-hosted hardware design. We did not assess implementation speed or obtain code.
* [Smallwood and Sondik, Operations Research 21 (1973), 1071–1088](https://doi.org/10.1287/opre.21.5.1071), abstract-level check. A finite-horizon optimal value made from linear pieces in belief is classical. Our lower envelope of twenty cost pairs is an elementary instance. [Purohit, Svitkina and Kumar, NeurIPS 2018](https://proceedings.neurips.cc/paper_files/paper/2018/file/73a427badebe0e32caa2e1fc7530b7f3-Paper.pdf), ski rental section, and [Antoniadis et al., ICML 2020](https://proceedings.mlr.press/v119/antoniadis20a.html), abstract, make prediction quality and bad advice central. These are algorithmic comparisons, without a hardware cost claim. A printer constrained to one adjacent move before service cannot jump immediately to an arbitrary configuration by paying a metric distance.

### A changing circuit also has precedents

* [Huynh and Mitra, DATE 2009](https://www.comp.nus.edu.sg/~tulika/date09.pdf), section III and Fig. 2. Their model schedules custom instruction configurations with resource, timing and reconfiguration costs. This is a strong prior challenge to any advantage measured only against permanent individual instructions. We checked the formulation and did not reproduce the embedded benchmark or verify code availability. [Run-time management of custom instructions on a partially reconfigurable architecture, IJICT 2009](https://www.inderscience.com/info/e_inarticle.php?artid=26429), publisher abstract, describes profile-driven replacements on configurable multibit logic blocks. We have not audited its reported speed comparison.
* [Papaphilippou, LUTstructions, arXiv:2602.20802](https://arxiv.org/pdf/2602.20802), version accessed today, Table I and Fig. 10. The manuscript identifies itself as accepted at SBAC-PAD 2026. It studies quickly loaded instructions in a RISC-V softcore and uses the AMD Alveo V80 as the main exploration target. A Vivado resource estimate and physical task throughput differ. No claim here depends on their speed figures. Our tiny table writes have none of the costs of FPGA partial-bitstream loading. We did not inspect a release of their code.
* [周炫锦、蔡刚、黄志洪, 计算机工程 51(5), 2025](https://www.ecice06.com/CN/10.19678/j.issn.1000-3428.0069267), abstract via the [issue contents](https://www.ecice06.com/CN/Y2025/V51/I5). RV32IMC extensions control dynamic partial reconfiguration through the configuration interface. The comparison concerns control logic and timing. We could not verify the full experiment, implementation target or code release from the abstract.

### What might be specific

[Lim et al.](https://arxiv.org/abs/2501.06246), section 2 and Appendix A, and [Ion et al.](https://arxiv.org/abs/2611.12348), direct model definition, place the printer squarely in dictionary selection with optimal parsing. [Ohsaka and Matsuoka](https://arxiv.org/abs/2111.14030), introduction and problem definitions, examine reconfiguration under submodular objectives. The direct printing saving need not be submodular. [Montanari and Saberi](https://web.stanford.edu/~montanar/RESEARCH/FILEPAP/pnas_games.pdf), equation 9, supply a precedent for barriers governed by cuts. All are reasons to resist presenting recurrence, barriers, reconfiguration or dynamic dictionary selection as new.

The two narrower questions are the [sharp change at three distinct words](../crossing/BOUNDARY.md) and an [interval forcing every optimal path to reverse and immediately worsen service before learning the duration](../crossing/REVERSAL.md). No exact prior example was identified in these checks. Different terminology in operations research, changeover scheduling, motion planning or compression could hide a direct precedent. This is a lead for independent review. Neither proposition implies recursive compounding.

## What the clocks missed · 21 December 2026 UTC

The new study asks if a timing interaction between two stored operations identifies recursive descent. The stronger alternative is a compiler that can eliminate ordinary instructions when two packed inputs are nearby. The tests in [unseen](../unseen/README.md) deliberately permit whole-table evaluation and persistent data. We did not reproduce a corporate benchmark or use a restricted-access model.

* [Introducing OpenAI Voyager](https://openai.com/index/voyager/), first-party announcement, sections 01 Chip design and 02 Kernel optimization, checked 21 December. The [shared X link](https://x.com/OpenAI/status/2135014448427565210) was inaccessible directly. We used the launch article for the substantive claims. OpenAI identifies GPT-Ada as the first model in Voyager. It describes asking for an RV64GC CPU under an area cap, letting the model choose its microarchitecture and write RTL, checking simulation against Spike and estimating throughput with simulated IPC and an estimated clock. At maximum reasoning effort it reports 90% passing, with a mean estimated 5.0 times reference throughput **among passing designs**. Separate software experiments include Kimi K3.1-Pro on NVIDIA GB300 NVL72 and AMD MI355X. These are two kinds of optimization. Neither section reports withholding the first new CPU from its own successor search at a shared checkpoint. We have no reproducible RTL, test set, model or attempt-level trace from that article. There is no quantitative comparison to this project's four writable tables.
* [Mytkowicz, Musuvathi and Schulte, ASPLOS 2014](https://www.microsoft.com/en-us/research/publication/data-parallel-finite-state-machines/), [paper](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/asplos302-mytkowicz.pdf#page=1). The parallel prefix discussion, gather operation and platform paragraph describe composing state transitions, including vector shuffles, and experiments on an Intel Xeon X5650. See also the byte-oriented Huffman control. Composing all destinations at once is well established. We read the algorithm and platform sections. We did not obtain their code. The present search composes alternative rules at the same symbol and verifies a new function. It borrows a familiar technique for a different measurement.
* [Jantz and Kulkarni, Analyzing and addressing false interactions during compiler optimization phase ordering](https://web.eecs.utk.edu/~mrjantz/papers/spe13.pdf), journal article, abstract and experimental setup on pp. 6-7. VPO and SimpleScalar on ARM code provide a precedent for looking beyond apparently interacting optimizations. Their question concerns phase ordering. Here a time interaction exists even on rejected guesses with no descent of the winning function. No reliance on their speed figures, and their implementation was not audited.
* [LUTstructions](https://arxiv.org/pdf/2602.20802), Fig. 8, as above. Its configuration cache makes the case for a comparator that retains learned information. Our permanently available functions on packed rows avoid any FPGA bitstream transfer between trials. Costs of one architecture do not estimate costs of the other.

Additional search terms included “Mytkowicz data parallel finite state machines SIMD shuffling composition”, “performance interactions optimization pairwise compiler speedup”, “non-additive optimizations” and “自动机 并行 状态转移 函数组合 指令 SIMD 加速 状态机”. The Chinese query did not yield a closer verified example. This search cannot establish priority for timing ambiguity, fault injection, caching or the mathematical technique. The auditable object here is a specific matched pair of programs and verified executions.

## Programmable graphs and a stopping rule · 21 December 2026 UTC

Searched “dynamic circuit specialization RTL Virtex time overhead”, “GraphLily OR AND Boolean FPGA”, “Boolean matrices semigroup sandwich product”, “boolean-width symmetric unions of neighborhoods Boolean row space”, “布尔宽度 邻域 并集 图 形式概念分析 闭包 概念格 二元关系”. The [circuit experiment](../rewire/PROTOCOL.md) and [capacity proof](../rewire/CONTRACTION.md) make a much narrower contribution than a new theory of specialization.

* Davidson et al., [ACM TRETS 8(1), article 4, 2015](https://biblio.ugent.be/publication/5939326), [author text §3.2.2](https://backoffice.biblio.ugent.be/download/5939326/5939648#page=10). Time to specialize and reconfigure is an established consideration. The authors examine RTL opportunities with hardware-specific reconfiguration mechanisms and Virtex examples. A parameterized circuit can change more cheaply than a full route. We only tested the latter build schedule. No replay of their tool chain or transfer of their device measurements.
* [GraphLily, ICCAD 2021](https://www.csl.cornell.edu/~zhiruz/pdfs/graphlily-iccad2021.pdf#page=6), Table II, BFS and Table IV, [code](https://github.com/cornell-zhang/GraphLily). Its high-bandwidth-memory FPGA overlay handles graph operators including Boolean operations. Reusing graph data on an unchanged machine is a serious baseline. Their implementation targets large sparse problems. We independently implemented a small programmable relation on a different chip family. We found no test here of a graph operator producing and paying for its own new circuit. No GraphLily timing used.
* Bui-Xuan, Telle and Vatshelle, [Boolean-width of graphs, Theoretical Computer Science 2011](https://www.sciencedirect.com/science/article/pii/S030439751100418X), [author PDF, Definition 2 and next paragraph](https://www-npa.lip6.fr/~buixuan/files/BTV_boolw.pdf#page=5). The number of distinct unions of neighborhoods across a cut is symmetric. They refer to earlier Boolean matrix work, their reference 28, Theorem 1.2.3. Take relays on one side and ordered endpoint pairs on the other. This yields exactly the counting identity used in [the small guest program](../rewire/DUAL.md) for unrestricted live settings. We checked their statement, not the book. The weight constraint needs its own padding argument. The [Chinese network study 复杂网络下的概念认知学习](https://jns.nju.edu.cn/article/2019/0469-5097/0469-5097-2019-55-4-609.shtml), Definitions 1 onward, also gives a binary-relation framework for networks. These mathematical precedents do not depend on a processor or software release.
* The nonincrease argument for the update A to ASA follows from associativity. A graph-specific consequence is that a certified shortage of full successors persists under the allowed updates. It says nothing about the number observed on partial inputs. The empirical results concern detecting this condition before rebuilding and separating it from deficient observations. We make no priority claim for the algebra or for greedy experiment selection.

A second search followed “dynamic program slicing execution statements relevant to a computation”. Agrawal and Horgan, [Dynamic Program Slicing, PLDI 1990, introduction](https://www.cs.purdue.edu/homes/xyzhang/spring07/Papers/p246-agrawal.pdf#page=1), concerns dependencies of a particular computation. Our [one-bit witness](../rewire/ATTACK.md) distinguishes an executed dependency from the existence of a different solution in the allowed grammar. We did not reproduce a slicing algorithm. This is an earlier distinction relevant to the motivation, without a claim to have established a new general theory of attribution.

## One empty slot · 21 December 2026 UTC

The [initial freeze](../bridge/PROTOCOL.md) asks about a local path in an existing mathematical model. The [spare-slot question](../bridge/STAGING.md) emerged after opening the data. The following sources narrow the claim. No inference of priority, peer review or an absence of earlier examples follows from these searches.

* Amarú, Gaillardon and De Micheli, [IWLS 2015, pp. 1–2](https://si2.epfl.ch/~demichel/publications/archive/2015/IWLS15.pdf). The [EPFL suite description](https://www.epfl.ch/labs/lsi/page-102566-en-html/benchmarks/) separates ten arithmetic and ten random/control circuits from three very large ones. We used [AIGER files at 82d8cc6](https://github.com/lsils/benchmarks/tree/82d8cc6910419298e713a46644ed59fd3df53038), first two groups only. Our five-input mapping provides four-byte data. The published LUT-6 size and depth contest measures different endpoints. No contest submission or claim of better mapped logic. The binary section of [Biere's AIGER format, 20071012](https://fmv.jku.at/aiger/FORMAT) underlies our separate reader for signed combinational graphs.
* Dandalis and Prasanna, [FPGA 2001, abstract and §1](https://www.cecs.uci.edu/~papers/compendium94-03/papers/2001/fpga01/pdffiles/p173_dandalis.pdf), already treat decoder cost and rate as part of configuration compression, processing complete configuration data as a raw stream. Abdelhadi and Lemieux, [ReConFig 2011, pp. 1–2](https://people.ece.ubc.ca/~lemieux/publications/abdelhadi-reconfig2011.pdf), explicitly exploit permutations of LUT inputs and the wiring choice. We only reorder addresses for serialization and undo that change in a reader. Routing these readers to ECP5 says nothing about changing LUT wiring across the source design. Neither historical device measurements nor code are reused. Neither method is reconstructed as a competitor, so we make no competitive FPGA compression claim.
* Lim, Tan, Choo and Lauw, [A Partition Cover Approach to Tokenization, v3, §2 and Appendix A](https://arxiv.org/abs/2501.06246v3), and Baliga, Xie and Byju, [GreedTok analysis, v3, abstract](https://arxiv.org/abs/2611.07346v3), address selecting tokens and the quality of greedy rules. Their objectives motivate the empty-box competitor. We implemented true marginal gain with optimal reparsing, without adopting the GreedTok name or its guarantees. See the earlier tokenization search above. Our alphabet grows in the infinite families, a material restriction in light of the latter preprint.
* Ohsaka and Matsuoka, [Reconfiguration Problems on Submodular Functions, §1](https://arxiv.org/pdf/2111.14030), and Mouawad et al., [Vertex Cover Reconfiguration and Beyond, §1](https://arxiv.org/pdf/1402.4926), place a threshold on intermediate solutions. Gottschau et al., [Budget Minimization with Precedence Constraints, v2, pp. 1–2](https://arxiv.org/pdf/1905.13740), minimize the largest running bill for an ordering of jobs with fixed signed costs. In our sufficient condition, each old word’s cost depends on which incoming pieces are present. A reduction to those formulations would be a serious challenge to novelty. We did not find or rule out such a reduction. No device or empirical benchmark is needed for these mathematical comparisons.
* Marcus, Spielman and Srivastava, [Interlacing Families I, Theorem 5.5, p. 9](https://arxiv.org/pdf/1304.4132#page=9), supply the existence of infinitely many cubic bipartite graphs needed in [the greedy construction](../bridge/HARD.md). The finite 320-vertex graph instead has an independently recomputable integer trace bound. Montanari and Saberi's tilted cutwidth argument cited earlier is a strong precedent for an energy barrier from expansion. Neither graph expansion nor the general barrier mechanism originates here.

Queries included “FPGA bitstream LUT compression dictionary”, “LUT input permutations”, “dictionary tokenization swap local minima segmentation theory”, “vertex cover reconfiguration bipartite buffer capacity”, “budget minimization bipartite graph precedence scheduling”, “graph bisection random cycle perfect matching cubic expander”, “FPGA 位流压缩 查找表 输入 置换 重排 字典 编码 配置 存储器” and “字典 分词 最优化 k 交换 局部最优 子串 词表 组合优化”. No closer Chinese-language precedent was verified in this pass. We did not audit every citation, solver implementation or release of the compared algorithms. Except for EPFL, this was literature comparison. The defensible candidate contribution is the combination of a support and length classification, a small-change installation theorem, an explicit worst-case tradeoff and an externally checkable census. It remains open whether another formulation already gives these same bounds.

## 22 December 2026 UTC · The first need for a second spare

Searched for “tokenization reconfiguration dictionary buffer swaps optimal parsing partition cover optimization”, “maximum coverage reconfiguration”, “Minmax Set Cover Reconfiguration bounded frequency token jumping extra set” and “Reconfiguration Problems on Submodular Functions swap tokens cardinality”. Rechecked two primary texts directly.

* [Lim et al., A Partition Cover Approach to Tokenization, Problem 1 and Appendix A, Table 5](https://arxiv.org/pdf/2501.06246#page=22) explains why optimizing segmentation over a selected dictionary need not give a submodular or supermodular function. It is possible to see complementarity even on one four-letter word, as in [our example](../seven/COVERAGE.md). The measurement here concerns how to move between two dictionaries with a bounded bill.
* [Ohsaka and Matsuoka, Reconfiguration Problems on Submodular Functions, §3, pp. 3–4](https://arxiv.org/pdf/2111.14030#page=3) provide the strongest direct objection. Maintaining a value threshold through small changes to selected sets is an established problem. Our independent weighted coverage examples are monotone submodular, and the no-spare version permits replacement at fixed size. With spare space we ask for the smallest additive capacity guaranteeing **no** loss over the source in a restricted intersection model. The row-overlap constraints, multiplicity bound, and exact first failures matter. The general problem statement cannot be claimed as new.

These are comparisons of definitions and results from the papers. No external implementation, benchmark speed or processor claim enters this mathematical argument. This focused search does not establish priority.

## 22 December 2026 UTC · One old row per distinct pair

The [eight-change result](../eighth/README.md) concerns the amount of live
capacity sufficient for every weighting, conditional on a multiplicity and
a private-weight bound. I searched “vertex cover reconfiguration additive
bipartite monotone schedule cycles graphs”, “Reconfiguration Problems on
Submodular Functions coverage new results reconfiguration approximation”,
“顶点覆盖 重构 问题 二部图 组合重构 集合覆盖 子模函数 交换” and
“组合重构 顶点覆盖 独立集 可重构 二部图 算法 令牌”. The Chinese searches
did not yield a closer primary theorem. This check does not establish priority.

The strongest comparison is still [Ohsaka and Matsuoka, §3, problems
3.2–3.4](https://arxiv.org/pdf/2111.14030#page=3). A threshold on covered
weight along a sequence of exchanges is an established problem. For another
direct challenge see Censor-Hillel, Maus, Romem-Peled and Tonoyan,
[Distributed Vertex Cover Reconfiguration, ITCS 2022, Theorem 8 and
§3.1](https://drops.dagstuhl.de/storage/00lipics/lipics-vol215-itcs2022/LIPIcs.ITCS.2022.36/LIPIcs.ITCS.2022.36.pdf).
They give monotone schedules with an additive allowance of two on cactus
graphs. Their intermediate sets must cover every edge. We allow losses of
particular items provided the starting total weight is maintained. Also,
a single move here can replace a stamp atomically. A simple overlap graph
can have many intersecting cycles. The additive constants cannot be
identified without a reduction between the two models.

These are mathematical comparisons. Neither used a hardware speed result
or a borrowed code implementation. The [EPFL source and mapping](../bridge/README.md)
are the same as in the study above. Alphabetical tie breaking and the
press objective are our choices. We found no justification for treating
a case count or a count of optimal dictionaries as independent evidence
about processors.

## Candidate outside workloads · 22 December 2026 UTC

Query `VTR Koios deep learning benchmark FPGA Verilog RTL circuits`.
[Verilog-to-Routing 9.0.0-dev documentation, Koios 2.0, table 3](https://docs.verilogtorouting.org/en/latest/vtr/benchmarks/#koios-2-0-benchmarks)
lists reduction, matrix multiplication and attention designs and identifies
the Verilog source directory. This is a possible input source for a
compiler comparison. Only the catalogue was consulted. No Koios circuit
was tested in the [frame comparison](../analysis/FRAMES.md). Freeze a
revision, modules, splits, equivalence assumptions, resource limits and
timeout accounting before using it as outside evidence.

## Pulse · 22 December 2026 UTC

Searches included `nearest neighbor binary Hamming prototypes essential
coordinates irrelevant features minimum subset nearest prototype classifier
Boolean cube` and `汉明距离 最近邻 分类器 二值 原型 特征选择 冗余 像素 FPGA 二值 神经网络`.
This is a targeted check. We make no priority claim. The public input
sources, access dates, transformations and licensing are recorded with
[Optical Digits](../pulse/data/README.md) and [Semeion](../pulse/data/SEMEION.md).

* Hajnal, Liu and Turán, [Nearest neighbor representations of Boolean
  functions, arXiv:2004.01741, definition 1 on page 3](https://arxiv.org/pdf/2004.01741#page=3).
  That model groups prototypes into positive and negative sets and
  studies representation size. Here each winning index has a distinct
  label and we hold all templates fixed, minimizing the number of input
  positions read. Merging labels defeats our necessity argument in
  general. See the [four-template example](../pulse/SUPPORT.md). This
  is a mathematical comparison. We did not use external code.
* Umuroglu et al., [FINN, arXiv:1612.07119, pages 4-6 and 10](https://arxiv.org/pdf/1612.07119#page=4).
  The authors already use bit comparisons and population counts for
  FPGA inference, including measurements on ZC706. FINN uses a streaming
  accelerator for binarized neural networks. Our ten-template distance
  classifier is much narrower. We do not claim a new binary primitive
  or compare speed across their board and our simulations. No FINN code
  was imported or benchmarked.

The strongest objection is internal to the study. A host can find constant
columns directly. A writable operator can express every row decision the
guest makes. An unchanged loop schedule recovers almost the same saving
on random words as on handwriting. [Responses and scope](../pulse/REVIEW.md).

## Pulse II · 22 December 2026 UTC

The follow-up asks whether a programmable mapping can replace repeated
specialization, and which verification questions its port can express.
Search terms included FPGA XNOR population count, dynamic circuit
specialization, error-tolerant coin weighing and searching games with
lies. This is a targeted extension of the earlier search. We did not
reproduce the implementations below or establish priority.

* Umuroglu et al., [FINN, preprint 1612.07119](https://arxiv.org/pdf/1612.07119),
  §§4.2.1 and 4.3. The authors map binary inner products to comparison
  and population counting and implement FPGA inference on a ZC706.
  This is strong precedent for packing binary comparisons. The operator
  in Pulse II can also be written as Hamming distance on a longer
  feature vector. The distinctive test here is whether using a selected
  operator to choose a new one justifies the next hardware build.
* Davidson, Bruneel and Stroobandt, [Identifying Opportunities for
  Dynamic Circuit Specialization](https://fp7-faster.eu/_docs/UGENT-SRCS-FPL2012.pdf),
  FPL 2012, pp. 2–3. Functional density and configuration overhead are
  already concerns in parameterized Xilinx LUT specialization. Such
  a mechanism could remove much of our build charge. We have priced
  whole ECP5 configuration builds. We measured no online parameterized
  LUT updates. The transferable objection is that a deployment should
  choose when to specialize and compare with retaining a general design.
* Pelc, [Searching games with errors](https://www.sciencedirect.com/science/article/pii/S0304397501003036),
  journal survey, abstract. Bshouty and Mazzawi, [Algorithms for the
  Coin Weighing Problems with the Presence of Noise](https://eccc.weizmann.ac.il/report/2011/124/download/),
  ECCC TR11-124, abstract and introduction. Both provide mathematical
  context for identifying hidden states with unreliable answers. There
  is no target FPGA in this comparison. Our [specific result](../edgepulse/PROBES.md)
  uses a byte returned by the existing datapath. The legal query
  coefficients come from eight coupled permutations. The four operands
  and collision argument can be checked without a hardware build.
  General error correction and adversarial search have long histories.

The strongest objection came from constructing a third schedule with
our own tools. The fixed processor can make all the same decisions, and
its final choice produces exactly the same bitstreams. Delaying the
hardware build until then preserves later service at a lower entry
cost on the two histories. [Design, boundaries and evidence](../edgepulse/TERMINAL.md).
The claim concerns a particular machine and schedule. A design space
that cannot be covered under the same cap requires another experiment.

### The case for waiting to build

On 22 December 2026 UTC we looked for earlier work on programmable
development and final specialization, including searches for “FPGA
overlay final design” and “Seiba David T. Wilson FPGA incremental
final design”. The closest precedent we checked for that strategy was
David T. Wilson, [*Overlay Strategies and Optimizations for Rapid FPGA
Application Development*](https://ufdcimages.uflib.ufl.edu/UF/E0/05/59/87/00001/Wilson_D.pdf#page=67),
University of Florida doctoral dissertation, 2019, chapter 5.

Seiba allows a developer to try changes using programmable logic and
remove that extra logic for the finished design (§5.1, Fig. 5-1).
In the experimental implementation the user specified the changes
manually (§5.3). Section 5.4 used a subset of the 1995 HLS workshop
benchmarks and Quartus Prime Pro 17.0 targeting an Arria 10 GX1150
on a Xeon E5-2643. We checked the dissertation, not a source release.
We have no code replication of Seiba and make no priority claim for
postponing specialization.

This is a direct challenge to the interpretation of Pulse II. The
value of a programmable alternative was already clear in prior work.
Our evidence concerns what happens when a program on the processor
itself selects successive changes. We can check which parts of the
search sped up, whether any choices changed, the time of every result
and the exact final files under two build schedules. Our fixed
alternative holds the entire menu. That limits what this test tells us
about new operations that a single design cannot accommodate.

## What the integrated comparison contributes

22 December 2026 UTC. For the synthesis we revisited the primary
sources on self-hosting, custom instruction scheduling, specialization,
overlays and reconfiguration using their author PDFs, proceedings
entries and project records. The links on page 26 identify nine
particularly relevant sources. Their existence rules out treating
the broad design strategy as a discovery here.

[Huynh and Mitra, DATE 2009, §III and Fig. 2](https://www.comp.nus.edu.sg/~tulika/date09.pdf)
consider real-time task timing, utilization and custom instruction
reconfiguration on the Stretch platform. [Wilson, 2019, chapter 5,
§5.1](https://ufdcimages.uflib.ufl.edu/UF/E0/05/59/87/00001/Wilson_D.pdf#page=67)
already motivates using programmable hardware to develop a design
and removing the extra logic for deployment. Both are strong
objections to novelty based on the idea of scheduling changes
or specializing once. We did not reproduce those implementations.

Our [price comparison](../flagship/README.md) asks how much hardware
feedback changes the time to exactly the same final circuit when
choices, outputs, startup, intermediate workloads and audit work
can be checked. The additional result is a set of trace-specific
inequalities for three independently variable intervals and the
sensitivity to a second set of host charges. Linear comparison itself
is elementary. The arithmetic supplies a checkable instrument for this
experiment. We make no priority claim.

## 22 December 2026 UTC · When is a faster circuit worth the wait?

This pass tested the closest alternative explanation for the timing
result. An ordinary scheduling effect can explain why it pays to wait
even if the hardware has no influence on what comes next. The main
experiment fixes the choices in advance. Only the separate deadline
experiment lets elapsed time change the available choice.

Searches included “optimal placement-aware trace-based scheduling
hardware reconfigurations”, “dynamic circuit specialization break-even
cost reconfiguration caching accelerator scheduling online” and
“自设计 芯片 自举 运行 搜索 处理器 自动设计 自我进化 专用 协同设计 处理器 加速器”.
The following papers inform the interpretation. We did not use their
software or reproduce their performance claims. No priority claim
depends on this search.

* [Cheng et al., IJCAI 2024](https://www.ijcai.org/proceedings/2024/425),
  pp. 3843–3853. The QiMeng work motivated our question. The earlier
  [one-bit check](../fixtures/qimeng-bit88/README.md) is separate from
  the PicoRV32 handwriting study. Cite the team for processor design
  from examples. Our new scheduling results use none of those timings.
* [Huynh and Mitra, DATE 2009](https://www.comp.nus.edu.sg/~tulika/date09.pdf),
  abstract and §I. Their real-time embedded system already has to
  choose where custom instructions are worth reconfiguring under
  deadlines. The fact that an instruction speeds an individual task
  cannot establish an improvement to the schedule.
* [Sim, Wong and Teich, FCCM 2009](https://www.comp.nus.edu.sg/~wongwf/papers/FCCM09.pdf),
  abstract and introduction. Known execution traces and placement
  already support optimizing when to configure FPGA accelerators.
  Our enumeration of 34 schedules is a small offline comparison.
  The two examples on page 10 ask what the machine can decide with
  the same information about the present and total work.
* [Valente et al., Journal of Systems Architecture 168 (2025), 103570](https://doi.org/10.1016/j.sysarc.2025.103570),
  abstract. Contention can change reconfiguration delay on a Zynq
  UltraScale+ platform. We have no measurement of simultaneous reading
  and construction on a board. Transfer times and overlap in the paper
  are assumptions, with a separate charge for the temporary reload.
* [Borodin, Linial and Saks, JACM 39 (1992)](https://www.cs.huji.ac.il/~nati/PAPERS/bls_online.pdf),
  introduction and task-system definition. A switching cost makes
  information about future requests valuable in many settings. Our
  example quantifies one mechanism in the measured program. It supplies
  neither a general lower bound for online scheduling nor a new online
  algorithm.

The [review](../journal/REVIEW.md) explains which results change with
the starting circuit, price, program, overlap and number of switches.

## 23 December 2026 UTC · What is already known about switching?

We searched for “limited switching switching budget”, “multislope ski
rental switching cost” and “non-backtracking walk adjacency polynomial
recurrence”. We consulted the following primary texts for definitions
and methods. These are mathematical comparisons. We used no external
code or performance estimates.

* [Altschuler and Talwar, COLT 2018, tables 1 and 2](https://proceedings.mlr.press/v75/altschuler18a/altschuler18a.pdf#page=3)
  already separate the cost per change from a hard cap on changes.
  Their reference action is fixed in hindsight in an online learning
  problem. Here we compare schedules with the same first choice, then
  let them know the remaining deliveries. Our narrow claim is an exact
  pair of extreme delivery schedules for this four-round cost model.
* [Lotker, Patt-Shamir and Rawitz, arXiv 0802.2832, section 2](https://arxiv.org/pdf/0802.2832#page=3)
  allow several choices of initial payment and cost per unit in the
  multislope ski rental problem. In our case the old machine can process
  work while the new one is built. The resulting integer cost has an
  initial flat segment and then rises as the queue grows.
* [Alon, Benjamini, Lubetzky and Sodin, arXiv math/0610550v1, section 2](https://arxiv.org/pdf/math/0610550#page=6)
  give the recurrence for counts of walks without immediate reversal.
  The [new check](../bridge/CUT_BOUND.md) uses it on one pinned cubic
  graph. Its contribution here is the finite bound after separately
  accounting for the cycle, matching and asymmetry of printing costs.

The strongest alternative explanation remains scheduling under switching
costs. No design has to invent anything to exhibit that effect. The
[fixed-input comparison](../journal/RETURN.md) deliberately prices it
separately from the saved-state test of successor discovery.

## 23 December 2026 UTC · What changes when a second return is allowed?

We searched for “configuration prefetch FPGA scheduling reconfiguration
overlap switching costs reuse”, “FPGA ski rental online reconfiguration
scheduling” and “可重构 动态重构 预取 调度 重构开销”. We checked the following
primary texts for scope. No comparison uses their reported speeds.

* [Configuration Prefetch for Single Context Reconfigurable Coprocessors,
  sections 2–3](https://www.cecs.uci.edu/~papers/compendium94-03/papers/1998/fpga98/pdffiles/03_3.pdf)
  already considers the cost of displacing a configuration the machine
  may need again. It overlaps configuration with other computation using
  a host and reconfigurable coprocessor. Here file production can overlap
  reading, while loading a file blocks it.
* [Lifa, Eles and Peng, Execution Time Minimization Based on
  Hardware/Software Partitioning and Speculative Prefetch, abstract and
  introduction](https://www.ida.liu.se/labs/eslab/publications/pap/db/adrli_TR_CIS12.pdf#page=3)
  design speculative prefetch and software placement together for
  expected time. Our comparisons give both sides full future information
  after fixing the first action. Their objective is different.
* [Chen Zhi, 可重构计算的任务在线调度与放置策略研究,
  Hunan University, Chinese abstract](https://esnl.hnu.edu.cn/info/1052/1151.htm)
  studies scheduling and placement with limited concurrency. The available
  abstract discusses balancing overhead against total work time. We did
  not evaluate its implementation or obtain code from this record.

The strongest objection is that an optimizer can change its first choice
when a resource cap changes. That is ordinary constrained optimization.
Our [additional result](../journal/windows/README.md) identifies exactly
which lost service time determines a decision under three allowances in
one four-round model, supplies a test on previously untimed handwriting,
and exhibits a failure when the budget counts all changes. Its proof
uses the specific ordering of service and fixed costs in these tables.
We make no claim to have discovered switching costs, prefetch, or the
first instance of a nonmonotone optimal action.

## 24 December 2026 UTC · Does a measured speedup show an interaction?

Search terms included `Coz causal profiling Curtsinger speedup effect
optimization performance` and `optimizing compilers benchmarking bias
layout producing wrong data doing nothing`. The most useful methodological
comparison here was Curtsinger and Berger, [Coz, arXiv:1608.03676,
August 2016](https://arxiv.org/abs/1608.03676), especially
[sections 2–4.1](https://arxiv.org/pdf/1608.03676). Their profiler
varied the relative speed of selected code through delays in other threads
and measured progress. Their experiments used a four-socket 64-core
AMD Opteron system, Linux 3.14 and GCC 4.9.1. The researchers supplied
the profiler. Its software targets did not design a successor circuit.
[Source](https://github.com/plasma-umass/coz) is available. We did not
use it or replicate those measurements.

The pertinent objection is that an apparent benefit from optimizing a
part of a program can have a different cause than the one attributed to it.
Our [paired test](../compound/README.md) changed calls to two instructions
independently and checked an alternative compilation. The integer identity
is elementary. The contribution we claim here is a reproducible diagnostic
for one specific design experiment, with its failures and a conditional
circuit comparison. This lookup cannot establish priority.
