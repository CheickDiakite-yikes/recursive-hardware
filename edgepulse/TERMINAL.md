# Does a long life at G4 change who wins?

Exploratory follow-up, 22 December 2026 UTC. The original outcomes and
choices are known. We will keep them and their original stopping rule.
In particular, the quality failures stay failures.

## Two separate experiments

1. Compare the wired G4 and the two-phase programmable processor on the
   same 128 service drawings from the original four windows in order,
   reclassified at G4. Include the blank input. Measure an unrolled loop
   on each processor in the same firmware. Check the input words, returned
   values, waits and predictions. Price repeated batches separately with
   resident inputs and no marginal loading charge. Report a crossover
   against staying programmable if there is one. No new accuracy test.
2. Run the programmable design through its four choices with the three
   verification reads, then use its own final output to build exactly
   one new processor. Charge a full compile of the wired program even
   after startup, a full final circuit build and a new memory load. Build
   in a fresh directory. Test whether we reach the same last configuration
   and can reproduce the same terminal service checkpoint and trace. The
   two routes to G4 must produce identical ordered design and service
   outputs up to the time of the last rebuild.

Compare the schedules using the original tariff for identical tasks and
also the newly observed times. Use seed 7 at 25 MHz, report sensitivity
across placements, cold start, estimated routed clocks and transfer. No
model of paid engineering effort, physical faults, energy or price per
unit. One programmable device can be replaced by the final design. Only
one device needs to fit at a time.

## Prediction before the new builds

The dedicated port may save enough time per drawing to beat keeping a
programmable processor forever. Even in that case, it should be cheaper
to learn on the programmable processor and specialize once. The second
test concerns any *common work after reaching G4*, with serial additive
costs and complete reinitialization. More work at G1 through G3 would
be a different experiment. No claim about universal fixed designs or
a live customer queue follows.

## Results

We ran both experiments. The [RISC-V service program](service.c) unrolls
the ten template comparisons. Each processor sees the same binary, memory
image and request order within a method. Each has its own checkpoint and
a duplicate path. Each returns all 128 answers expected by the independent
oracle. All 1,280 reads were checked in order, including the programmable
processor's 1,280 waits. An installation and three verification reads took
146 cycles outside its service interval. This binary differs from the
search program. Its installation time cannot price a read in that program.

| How the program records the winner | Optical wired | Optical programmable | Semeion wired | Semeion programmable |
|---|---:|---:|---:|---:|
| Low four bits for label | 74,599 | 86,123 | 74,636 | 86,160 |
| Low 24 bits for label | 80,999 | 74,603 | 81,036 | 74,640 |
| Track digit separately | 69,961 | 76,365 | 69,862 | 76,266 |

Values are simulated cycles between markers 3 and 8, including result
stores. Initially the 24-bit shift made the one-phase wired port slower.
The programmable score is already in the top byte. Its code can mask
off the low bits. The wired score arrives at the bottom. The generated
instructions include an iterative shift by 24 on the wired path. Giving
the wired program the four-bit shift and the programmable program the
24-bit layout leaves just **four cycles** between them on each input.
They still differ in waits and executed instructions. Trying the separate
winner produced a larger wired lead. We retained all three comparisons.
The fastest of these three methods on each side gives 4,642 cycles per
128 Optical drawings, 4,778 on Semeion and 4,868 on blanks. This
post-hoc selection gives no guarantee against better programs.

### Where the projected crossover falls

The [calculation](horizon.py) charges the shared service binary once
on both sides. Both reload the service image. The start and end of the
harness, including installation on the programmable side, are paid once
using the measured cycles outside markers 3 through 8. The wired harness
uses 159 fewer such cycles. Assume each further batch costs just its
measured service interval at 25 MHz. Round the extra setup cost divided
by the saving per batch up to a whole batch. We measured the interval
once per method with duplicate controls, then extrapolated. The same
fixed inputs are deliberately reused. [Full results](horizon.json).

| First batch count at or below the cost of staying programmable | Optical | Semeion |
|---|---:|---:|
| Rebuild after every choice | 469,412 | 270,967 |
| Build only the last design | 273,700 | 53,942 |

There is no measured stream this long. Arrival times, batch boundaries,
I/O, temperatures and service quality could change the comparison.
We used the more reliable three-read fixed program throughout. The native
Mac comparison in the [main study](README.md) is a separate platform.

### Learning first and building once

The [fresh run](terminal.py) built the programmable core from scratch
and ran its RV32I program. We read the final choice from its simulated
output. Only that last choice went through the hardware builder. Then
we ran the wired processor. The [archive](terminal.zip) has 58 recorded
commands, 152.13 summed child seconds and a 241,008,640 byte largest child.
The costs in the next table follow the deployment schedule, which excludes
simulator time, duplicate controls and alternative placement trials.

Within each case the programmable processor returned the same 128
predictions, 26 candidate scores and four choices, in order. Starting
both ready at 25 MHz, those outputs **all** arrived earlier even when
we omitted intermediate build costs. Count the tick of each store and
all earlier boots and loads. The smallest margin was 3,803 cycles. On
Optical the first prediction took 9,214 versus 13,017 cycles. These
158 outputs are repeated observations along one run. A cold startup
can reverse the order of early arrivals.

| Model in seconds, seed 7 | Optical | Semeion |
|---|---:|---:|
| Four builds, after startup | 87.20475 | 51.83078 |
| One build, after startup | 50.86495 | 10.35293 |
| One build at fresh observed prices | 50.23424 | 14.92273 |
| Four builds, including startup | 92.20915 | 56.83519 |
| One build, including startup | 62.56980 | 22.05779 |
| One build, fresh prices including startup | 62.58377 | 27.27226 |

Use the original measured prices for identical actions unless the row
says fresh. Both pay the final configuration build and load. The
one-build policy pays all four writes and checks and compiles the
wired firmware after learning. Cold costs add the initial core and
program for each policy. The baseline uses zero physical transfer time.
At a common positive full-bitstream price per byte the one-build route
saves 509,119 bytes on Optical and 509,339 on Semeion after startup at
seed 7. These figures exclude firmware and other transport. Nothing
in this calculation needs both processors resident at once.

Across the two datasets and three placement seeds, using common prices,
the smallest warm lead was 35.385 s, the smallest cold lead 28.690 s.
With newly timed one-build jobs against original four-build jobs the
smallest cold lead was 21.889 s. At the per-route clock estimates the
smallest warm lead at common prices was 35.300 s. Tool time varies.
A more extreme sensitivity gives away all intermediate builds while
still charging the extra firmware compilation. Its small original warm
advantage disappears if that compiler cost exceeds about 129 ms, as it
did on the clean repeat. Do not rely on this extreme case.
[All event times, prices and matching hashes](terminal.json).

### Why later G4 work cannot erase the lead here

The terminal Verilog and all three final bitstreams matched byte for byte
on each case. The same full 32 KiB image, simulated checkpoint and entire
service trace matched too. The first two items establish a common circuit
and inputs. The checkpoint and trace test full initialization under this
simulator's convention. A warm reset in isolation need not restore all
state. This experiment makes no claim about that reset.

Let R and H be the two prices to reach the same initialized G4. Let F be
the price of **any finite identical continuation** from that point. If
the schedule charges time additively, then

```text
(R + F) − (H + F) = R − H.
```

The useful observation is that the recorded policies actually reach
this common point and H is smaller. The identity itself is elementary.
A longer shared service life cannot make the earlier three rewires pay
relative to building the last design once. The absolute gap persists.
The percentage gap shrinks. Extra one-build-only costs can consume the
gap. The result depends on the fixed device fitting, the short service
windows before G4, the common initialization and no overlap in the price
model. It need not hold for different work between changes, deadlines,
a queue that forces both processors to wait, a future client of saved
G1–G3 designs or persistent state that affects later costs. The hybrid
is a separate comparator from a permanently fixed processor.

### Replay

```sh
make edgepulse
make edgepulse-rebuild TAG=mine
make edgepulse-terminal TAG=mine
```

The second command regenerates the fixed and repeated runs, fault and
service checks. The third builds the programmable search and its actual
last outputs in another directory and compares with the original archive.
Use a fresh tag to retime the jobs. The service measurement can also
run independently after the second command.

```sh
. tools/env.sh
python3 -B -m edgepulse.service --run runs/new-service \
    --wired-root runs/edge-rebuild-mine/boards \
    --serial-root runs/edge-rebuild-mine/serial \
    --primary runs/edge-rebuild-mine/edge-out/evidence.zip \
    --serial runs/edge-rebuild-mine/serial/serial.zip
```
