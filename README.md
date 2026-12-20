# Can a processor help design its own successor?

An exploratory study of bounded processor specialization. A simulated PicoRV32 guest searches Boolean circuits, counts the operations it uses, and proposes one of three instruction forms. A host builds and checks the hardware. Both arms of a replay start from the same saved machine state.

**Interim finding.** An inherited instruction shortened the search in a narrow simulated experiment. A fixed pair of fused instructions beat the staged implementation on every adaptive workload comparison so far. There is no evidence here of compounding or an end-to-end win.

## Offline replication

Python 3.10+ suffices for the archived example. The fixture is one QiMeng output bit. All assignment counts overlap. A shared design error can survive equivalence.

```sh
python3 -B fixtures/qimeng-bit88/check.py
python3 -B tools/check_pilot.py
python3 -B -m unittest discover -s tests -v
```

The two Python paths use bit-parallel enumeration and ordered decision diagrams. To run the Verilog miter with Yosys and Icarus installed, use `python3 -B tools/miter.py runs/local-miter`. Supply an unused directory. The checker proves agreement and then requires a counterexample for a wiring fault and replays it in simulation.

See [fixture provenance](fixtures/qimeng-bit88/README.md) for the earlier generator run and its limitations. Retain attribution and CC BY-SA 4.0 terms for the supplied fixture and derivatives. The symbolic check follows [Bryant (1986)](https://doi.org/10.1109/TC.1986.1676819).
