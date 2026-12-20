# Ring rule recovery • session notes

The new phase started 2026-12-20 21:38:25 UTC. The archived pilot remains unchanged. Development is in ring/. User authorized a public GitHub repo and frequent pushes. Only curated evidence belongs in Git.

- Byte-major prototype commit dd2c948. Verified the new independent bit-level contract and 256-function grammar. The programmable bank's single-seed screen used 2,332 cells.
- First sizing run at c79e811, command `python3 -B -m ring.lineage runs/ring/size01 ring/protocol/size.json`. Eight development lineages including seed 615. Seventeen rules give the same full table at depth four for that teacher. Keep both software and hardware losses.
- Interleaving the four states by cell saves masks. Compare block screening versus serial and SWAR versus a byte table before confirmation. Tool setup is `. tools/env.sh` and strategy is one heavy process at a time.
- No confirmatory runs have occurred yet. All numerical results here are development measurements. The draft protocol for the new study must keep holdout families away from optimizer decisions and censor failed candidates.

22:00 UTC. Transposed backend is ae83868. The tuning command was `python3 -B -m ring.packed.tune runs/ring/size01 runs/ring/tune01`. The eight-stream dry run is `python3 -B -m ring.packed.study runs/ring/dry01 ring/protocol/dry.json`. Both are development only. A new 96-stream test has been locked by `python3 -B -m ring.freeze` at SHA-256 `6968e1f355b309782c2978821e5e85aa14fce21b7e59c546e3ccc6f68c816b71`. Four packed tests passed. Once the dry run finishes, start the independent batch with `. tools/env.sh && python3 -B -m ring.packed.study runs/ring/confirm01 ring/protocol/confirm.json`. Use exactly the same command for verified resumption. The frozen analysis command is `python3 -B -m ring.infer runs/ring/confirm01`. No observations from confirmation yet.

22:03 UTC. The dry run completed all eight streams in 364.42 s. Archived by `python3 -B -m ring.development runs/ring ring/evidence/development.json`. The frozen run started at 22:01:45 after pushing 4811cbc. Only operational progress will be monitored during the batch. The independent [finite identification study](theory/RESULTS.md) passed both implementations. It does not change the locked analysis.
