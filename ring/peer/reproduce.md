# Replaying the unrelated-instruction check

Prerequisites are in [the main manifest](../README.md). Complete the original batch or regenerate its cores. Each peer must have a matching RTL digest. Run from the repository root with an unused archive name.

```sh
. tools/env.sh
python3 -B -m ring.peer.run ring/evidence/study.zip runs/ring/confirm01/cores runs/ring/peer01
python3 -B -m ring.peer.run pack runs/ring/peer01 tmp/peer.zip
python3 -B -m ring.peer.analyze ring/evidence/study.zip tmp/peer.zip tmp
```

The stored replay package is [peer.zip](../evidence/peer.zip). The [per-task table](../tables/peer.csv) and [summary](../tables/peer.json) show 96 nonzero usage counts. The sampled operators saved 11,936 cycles in total. All 96 original guest cycle counts matched in both the software and inherited mappings. The 69 distinct alternative rules occurred only in single-candidate suffixes. Their low use rate explains why this control is informative about exposure, without giving a new estimate of the impact of redesign.
