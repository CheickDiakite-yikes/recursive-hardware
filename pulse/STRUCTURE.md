# Did the circuit keep the promise?

For each of the two fitted models, the direct and reduced classifiers
return **the same class on every one of the 2⁶⁴ binary images**. This is a
structural result for the four elaborated designs before technology
mapping. Each design has a register at the input and another at the
output. An image sampled at one rising edge supplies the answer just after
the next rising edge. The very first output has no promised value.

The [pixel proof](SUPPORT.md) establishes which input positions the
classifier may omit. A compiler could still omit the wrong pixel, wire
a sum twice or reverse a comparison. The [checker](structure.py) reads
the actual connections in the Yosys netlists and independently derives the
required positions from the fitted templates. It does not call the RTL
generator to decide which gates should be present.

| Templates | Version | Pixels per distance | Seven-bit additions | Single-bit inversions |
|---|---|---:|---:|---:|
| Optical digits | Direct | 64 | 630 | 211 |
| Optical digits | Reduced | 35 | 340 | 201 |
| Semeion | Direct | 64 | 630 | 238 |
| Semeion | Reduced | 60 | 590 | 238 |

Each design also has nine comparisons, nine selectors and 68 registered
bits. These are operations before mapping. Hardware area and clock speed
require separate measurements.

## Why every image is covered

1. **Registers.** The top level contains only the rank module and two
   positive-edge register groups on the input clock. The checker follows
   each ordered bus from the 64 external pixels through the first group
   to rank, and from rank through the four output bits. No enable or
   reset can change that relation.
2. **Distance.** A leaf contributes a single zero-extended bit. For a
   template zero the bit must come straight from that pixel. For a
   template one it must come through a one-bit inverter. Both give one
   exactly when the input and template disagree. Each adder joins trees
   with disjoint pixel sets. Its seven unsigned bits can hold the entire
   sum, which never exceeds 64. By induction each class receives the
   exact number of disagreements on the required positions, once each.
3. **Selection.** A contender's eleven bits encode 16 times its distance
   plus its four-bit class number. The checker traces every selector's
   control back to an unsigned less-than on precisely its two contenders,
   with the smaller routed through. Reducing this tree takes the minimum
   over exactly the ten distinct indices 0 through 9. The lower index
   wins a distance tie. The output uses the low four bits of the winner.
4. **Agreement.** The direct trees use all 64 pixels. The reduced trees
   use exactly those positions where templates differ. Every omitted
   position charges all classes equally on any given input. Thus both
   designs return the same class under the stated clock convention,
   even on an arbitrary stream with a new image every cycle.

Each module has one driver per used wire. The checker rejects unexpected
cells, unreachable logic, incompatible widths or port directions, unknown
constants, repeated subtrees and cycles. It accepts only this narrow
family of circuits. A correct design in another form may fail this check.

## Replay and trust boundary

[The proof archive](structure.zip) holds four JSON netlists and a manifest
with RTL and JSON hashes, templates, cell counts and the Yosys command.
The checker reads `direct/classifier.v` and `reduced/classifier.v` from
[the original run](receipts.zip) and [the transfer run](transfer.zip).
It checks those byte hashes and recomputes the templates using
[the optical model](data_model.py) and [the Semeion split](transfer.py).
The offline replay trusts the recorded association between RTL and JSON.
From the repository root, Python 3.10 or newer suffices.

```sh
python3 -B -m pulse.structure
python3 -B -m unittest discover -s tests -p test_pulse_structure.py -v
```

To regenerate that association, use a new directory and the local Yosys
0.72+34 at revision `f91aacab1`.

```sh
. tools/env.sh
python3 -B -m pulse.structure --rebuild runs/pulse-structure/fresh
```

Each design runs from a separate working directory on its own archived
source bytes. The command is
`yosys -q -p 'read_verilog classifier.v; hierarchy -top classifier; proc; opt_clean; write_json proof.json'`.
The rebuild requires successful, quiet output, removes the compiler build
path from the creator field, normalizes JSON whitespace and key order,
checks the circuit again and compares the manifests including the netlist
hashes. A different Yosys release can change names or formatting and
require a new review. The first two local builds gave identical archives.

[Adversarial tests](../tests/test_pulse_structure.py) edit the parsed
circuits before verification. They swap class numbers consistently on
both a comparator and its selector, bypass an inverter, repeat a pixel,
wire an inactive pixel, change signedness, reverse buses and alter clock
connections, among other faults. The tests exercise the graph checks
directly, so a file hash alone cannot catch these edits for them.

The result trusts the model extraction, Yosys frontend and lowering passes,
the checker and the ordinary two-state semantics of these primitives.
It establishes functional agreement before mapping. It does not certify
post-mapping behavior, placement, routing, bitstreams, clock timing,
physical boards, the guest processor or accuracy against human labels.
