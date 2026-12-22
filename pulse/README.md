# Pulse · The eight that became a one

[Read the illustrated report](../output/pdf/pulse.pdf) · [Download the offline workbench](https://github.com/CheickDiakite-yikes/recursive-hardware/raw/refs/heads/main/pulse/studio.html) · [Circuit kit](pulse-kit.zip) · [Reproduction notes](reproduction/README.md)

Open `studio.html` in a browser. The first eight is real handwriting.
At G0 the processor reads an 8. At G4 it reads a 1. Choose **Exact** and
the 8 comes back. Draw a new digit. Try the one-pixel test. Then use
**Recalculate all four choices** to reproduce every candidate score
from 512 images on your own device. The displayed times come from the
recorded experiments. The browser runs its own classifier and search.

**We found a way to make a specific classifier smaller while preserving
every answer. Rebuilding the processor failed our cost and quality tests.**
The two findings use different mechanisms. The compiler can inspect the
templates once. The processor experiments ask whether an instruction helps
choose the next instruction and whether building it pays.

## Compile a model

From the repository root, Python 3.10+ is enough for these commands.
Choose a fresh output folder. The default model uses UCI Optical Digits.

```sh
python3 -B -m pulse.compiler compile runs/my-model
python3 -B -m pulse.compiler check runs/my-model/certificate.json
python3 -B -m pulse.compiler predict 3c643c18382c3c1c
python3 -B -m pulse.compiler --templates runs/my-model/templates.json predict 1c3020383c343c18
```

Supply your own JSON list of ten 16-digit hexadecimal strings with
`--templates FILE` before the command. String order sets class priority.
You can also supply an input as eight rows of eight zeroes or ones separated
by slashes. Bit 0 is the top left. The export includes reference and reduced
Verilog, two alternatives for a PicoRV32 extension, the templates and a
machine-checkable certificate. The [kit instructions](KIT.txt) cover the
standalone testbench. Arbitrary new templates need their own hardware tests.

## What we can prove

A digit wins by having the fewest disagreements with the drawing.
If all ten templates agree at one position, its contribution is the same
for everyone. If they differ, we can construct two drawings that differ
only there and get different answers. Each such pair rules out skipping
that position in any fixed subset that preserves every answer.

[Proof and counterexamples](SUPPORT.md) · [Independent circuit check](STRUCTURE.md) · [Adversarial tests](../tests/test_pulse_structure.py)

| Fitted model | Smallest set of original pixels | Direct logic cells | Exact logic cells | Change | Accuracy unchanged |
|---|---:|---:|---:|---:|---:|
| [Optical Digits](data/README.md) | 35 of 64 | 1,128 | 768 | −31.9% | 1,395 / 1,797 |
| [Semeion](data/SEMEION.md) | 60 of 64 | 1,312 | 1,274 | −2.9% | 230 / 312 |

The guarantee covers all binary inputs to these four elaborated classifiers
before technology mapping. The counts are routed ECP5 TRELLIS_COMB cells.
Three placements of each design gave the same count. The full processor
keeps the generic instruction. There, adding the exact masked count grew
the design from 1,831 to 1,917 cells and left the measured service region
at 833,749 cycles across 1,797 images. Smaller input support gives no
general speed or area guarantee.

## Four choices made by the processor

The [locked pilot](PROTOCOL.md) used a ten-template model fitted on a Mac.
The guest ran [RV32I firmware](guest.c) on a simulated PicoRV32 with a
32 KiB memory. In each round, the guest classified 32 examples, tested
each available row deletion on 128 different labeled examples and chose
a winner. The host translated each emitted mask into RTL, proved the
operator contract and built a new whole processor. A programmable rival
changed its mask with one instruction and read back eight probes.
It changed between requests. We measured no uninterrupted concurrent
service, live physical programming or change to an existing chip.

| Current processor | Cells | Lowest estimated MHz | Test correct | Rebuilt search | Writable search | Software reuse | Fixed count |
|---|---:|---:|---:|---:|---:|---:|---:|
| G0 | 1,831 | 72.69 | 1,395 | 591,707 | 591,707 | 717,133 | 605,506 |
| G1 | 1,887 | 67.87 | 1,401 | 591,567 | 591,567 | 716,996 | 605,366 |
| G2 | 1,879 | 70.87 | 1,364 | 591,521 | 591,521 | 716,962 | 605,320 |
| G3 | 1,883 | 67.75 | 1,309 | 592,112 | 592,112 | 717,466 | 605,914 |
| G4 | 1,884 | 63.72 | 1,271 | - | - | - | - |
| Writable | 1,895 | 67.23 | Depends on mask | - | - | - | - |

Search counts are guest cycles between the end of service and emission.
Every branch within one processor starts from the same saved state.
Across processors we matched inputs and checked all emitted decisions.
The four removed rows are 1, 2, 5 and 7 counting from the top. The
final mask matches the unique best of 70 choices on the pooled design
set. The one-shot search saw all four windows and spent more proposals.
It is a quality ceiling within that grammar on those 512 examples.

The [held-out record for every image](predictions.csv) shows 488 changed
decisions. Of the original correct answers, 250 became wrong. Another 126
became correct. Among the 1,709 images with binary patterns absent from
training, the full model scored 1,319 and the last scored 1,184. An 8
suffered particularly often, falling from 93 to 40 correct out of 174.
On Semeion the final design scored 211, the one-shot choice 213 and the
full classifier 230 of 312. Neither history clears the quality gate.

## What did it cost?

| Initial Optical history | After startup | Cold start |
|---|---:|---:|
| Keep the original count and apply the mask in software | 101.12 ms | 5.56 s |
| Write a mask to the programmable processor | 97.45 ms | 8.44 s |
| Rebuild the processor four times | 21.21 s | 26.67 s |

At a common 25 MHz, rebuilding spends 2,468,910 target cycles including
restarts. Writing takes 2,436,206. Even granting free physical transfer
and free builds, the rebuilding schedule loses to the writable design.
Including observed setup, it costs about 218 times as much after startup.
With cold starts the original design wins. A warmed Mac completed the
same decisions in a median 4.09 microseconds using NEON.
[Accounting and assumptions](reproduction/README.md) · [Per-stage data](results.json)

## What the skeptical tests changed

1. [Better software](SPARSE.md) reversed the search result in one build.
   The instruction saved 301,288 cycles overall while **costing** 1,815
   cycles in design. Inference accounted for the difference.
2. [Identical service](ISOLATE.md) held classification and installation
   fixed. We compared the best switch schedule to the best single method
   among the measured builds. Switching after two searches saved 13,624
   cycles on Optical and [13,622 on Semeion](transfer.json). Within the
   smaller program, switching instead **lost** 39,692 cycles on Semeion.
3. [Remove all signal](noise.json). The saving was 13,624 cycles in all
   three random controls and again when every input and template was zero.
   A fixed schedule can realize that saving without learning anything about
   handwriting. Both programs ran on a single prebuilt processor.
4. [All 1,680 deletion orders](TRAPS.md) show that getting to the best
   four-row endpoint required no extra temporary loss on the pooled sample.
   [The earlier compressor](PACKING.md) also saved zero additional bits
   over aligned formats on these circuits' truth tables.

These measurements do not show recursive compounding. The [review](REVIEW.md)
explains why. Reproduce the results with `make pulse`, run the product tests
with `make pulse-test`, or rebuild locally with `make pulse-rebuild TAG=mine`.
