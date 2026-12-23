# When does a processor need a forecast?

Suppose the machine is already reading forms. We know how much work is
on the desk. Would knowing the size and timing of the next delivery
change whether we should build a circuit now?

For the four-round job, we can answer that question **without listing
every possible delivery**. At most three deliveries suffice to find the largest
and smallest possible advantage of building now. Each has a million
extra batches left to read. Put them all after the second decision,
all after the third, or split them evenly. These are mathematical witnesses. We did
not run either queue on a board.

| Temporary return to the programmable processor | First queue that makes building strictly best for every later queue in all 20 comparisons |
|---|---:|
| Never | 129,807 batches |
| Once for the whole job, any nonnegative surcharge | 129,807 batches |
| Available before each later build, transfer and RAM load charged | 24,562 batches |

These are inclusive cutoffs for the recorded costs. Each batch has 32
drawings. Below a cutoff at least one comparison fails to give a strict
guarantee. That need not mean a forecast would help. Sometimes waiting
wins whatever happens. The result rests on the cost of reading the same
inputs repeatedly, full overlap of reading with file production and an
unchanged sequence of choices. It does not establish a physical speed,
recognition quality, or compounding returns from hardware design.

## 1. Exactly what the machine can do

Use the [earlier program and billing rules](lookahead/README.md).
The programmable processor P has chosen the first rule. The first queue
x is known. Choose between keeping P or building the first circuit.
Then, for **both** decisions, let the scheduler know y and z, the next
two extra queues. No distribution is assumed. All counts are nonnegative
integers. We ask only whether knowing y and z earlier could change this
first decision. Later choices can still need that knowledge.

The four symbols in a plan name the machine for each ordinary round.
For example, P12P starts on P, builds the first circuit, builds the second
and returns to P. A digit means the wiring contains all rules through
that decision. A circuit that lacks a rule uses software. The 13 plans
starting on P form the comparison. The other 21 in the ready-start model
begin on the simple machine. Replacing its initial run by P improves the
fixed bill by at least 38,503,760 ns and can match or beat every service
split, as checked [independently](return_check.py). This extra check
does not apply when the first machine must be purchased.

At each break the current device can read extra batches while the Mac
builds the new device. Transfers and loads block reading. An optional
temporary return reloads cached P **before** the build for this service,
at an additional cost f = 172,164 × 100 + 8,193 × 40 = 17,544,120 ns.
We also allow an unknown nonnegative charge h for each such return.
A normal return at the end of a round stays in the ordinary bill.
Only the temporary action consumes the extra allowance. No two processors
run together. No changes to the chosen rules are allowed.

We price each of two search histories using five recorded blocks of
build times and two program versions. The 20 tables reuse observations.
They are not 20 independent experiments. In each table an ordinary
batch, every search, every ordinary transfer and launch, compilation and
proof are already priced. The original program ran at most three
batches per round in these measurements. The [longer program](longer/README.md)
also ran 103/59/17 and 13/47/101 extra batches. We extrapolate their
observed increments. Live data movement, sustained throughput and
temporary handoff costs have not been measured.

## 2. Two formulas for every possible future

All prices below are integer nanoseconds. For a build of duration B and
service times u on the old machine and v on the new one, u ≥ v > 0,
let R be the largest amount of new-machine time saved by serving extra
batches during construction. Write B = ku + r, 0 ≤ r < u. Then

    R(u,v,B) = kv + max(0, v + r − u)
    E(n,u,v,B) = max(0, nv − R(u,v,B)).

The extra time E beyond the bill already charging B is the minimum of
max(0, mu − B) + (n − m)v over integers 0 ≤ m ≤ n. Before the build
finishes, serving another old batch saves v. After the first batch that
overruns the build, further old batches cannot help. This proves the
formulas by checking k and k+1, clipped to n. With no build, use the
faster available device at the break under the original split rule.

Let D(x) be the difference between reading x on P and paying for build 1
plus its extra service. This includes the first build time B₁ only once.

    D(x) = x u₁ − B₁ − E(x,u₁,v₁,B₁).

Write a positive margin for **best wait time minus best build time**.
The fixed bill below means the zero-extra bill with production times
removed. It retains all ordinary transfers and launch costs.

* P111 and P11P lose to P1PP, and P113 loses to P1P3. PP22 and P122
  lose to PP2P and P12P. In each case the replacing plan has a strictly
  cheaper fixed bill and a device at least as fast for the service that
  changes. P can match a temporary P load without paying it.
* The eight remaining plans pair by their last two symbols. For PPPP
  versus P1PP and PPP3 versus P1P3 the fixed wait-minus-build difference
  is the same number a. For PP2P versus P12P and PP23 versus P123 it
  is a second constant c. These equalities are tested, not assumed of
  other chips.
* For a second build, let u be P's rate in time per batch, w the older
  circuit's, and v the new circuit's. Here w > u > v. Put
  Rₚ = R(u,v,B₂), R₁ = R(w,v,B₂), and Δ = Rₚ − R₁. Both plans use
  the same new circuit. The older one loses
  δ(y) = max(0,yv − R₁) − max(0,yv − Rₚ), between 0 and Δ.
  With a fresh optional return it loses at most f+h instead. The
  third break starts from the same device and has the same allowance
  in a matched pair. Thus its cost cancels.

**Theorem.** The two endpoints of the attainable margin, in either order,
are

    L(x) = D(x) + a
    J(x,h) = D(x) + c − min(Δ, f+h).

Without temporary returns replace the minimum by Δ. For every fixed
table and every x and h, the margin for any y,z lies between these
values. Both endpoints are attained. No assertion is made about every
value between them being attained by integer queues.

**Proof.** Let W₀ and W₂ be the cheapest waiting costs in the suffix
classes that skip or make the second build. In the corresponding build-now
classes the costs are W₀ − L and W₂ − Jᵧ, where
Jᵧ = D + c − min(δ(y), f+h). The same argument works with h infinite.
The difference of minima is at least min(L,J) since Jᵧ ≥ J.

For the upper bound, when δ(y) = Δ the paired differences are L and J
and the conclusion follows immediately. Otherwise y ≤ floor(B₂/u)
because δ(y) < Δ implies yv < Rₚ. Indeed Rₚ ≤ B₂v/u since
max(0, v+r−u) ≤ rv/u. The wait path that
skips build 2 can choose the same last device as the path that builds
it, has a cheaper fixed bill, and can serve at least as fast in the
third break. Hence W₂ − W₀ ≥ B₂ − yu ≥ 0. Also

    Δ − δ(y) ≤ Rₚ − yv ≤ (B₂/u − y)v ≤ B₂ − yu.

Thus Jᵧ − J ≤ W₂ − W₀. Even in the best case for building now, the
advantage from the second class is at most J after paying this difference.
The overall margin is at most max(L,J).

At y=0 and z=1,000,000 the best pair is PPP3 and P1P3. At y=1,000,000
and z=0 it is PP2P and P12P. Both programs and all prices passed direct
checks. The first pair has no useful temporary return and already wins within
each action at h=0. Making returns dearer cannot displace it. In the second
case P12P wins among first builders even when the extra return is
forbidden, and allowing it can only improve that class. The last queue
is empty so no other return can help. Changing x adds the same amount
within each first action. The two witnesses therefore hold for every
x and h. This proves the endpoints. For a **smaller fixed total** the
attainable range may be narrower.

## 3. Turning that bound into a decision

Both endpoints increase strictly with x since each added batch raises D
by at least u₁−v₁ > 0. For each table search for the first integer x at
which both are positive. The latest crossing among the 20 gives the
common threshold. The witnesses demonstrate necessity as well as sufficiency.

| Rule | Limiting table | Previous queue and worst margin | First winning queue and worst margin |
|---|---|---:|---:|
| No temporary return | Optical 2, longer | 129,806 at −31,700 ns | 129,807 at +15,420 ns |
| Return in each gap, h=0 | Optical 3, longer | 24,561 at −22,460 ns | 24,562 at +24,660 ns |

At x=50,000 and h=0 the smallest advantage is 1.198663220 s. The
first tie between actions as h increases occurs at **1.198690260 s** of additional cost
per temporary return, beyond the transfer and RAM load. Above that,
at least one table has opposite answers for two allocations.
J decreases as h rises to Δ−f and then stays flat. Beyond that
point, serving on the older circuit is at least as cheap as reloading P.

Without any temporary returns, suppose an adversary chooses y,z before
seeing a private coin flip. Within one known table write the two endpoints
as −b and a′, both b and a′ positive. Building with probability p incurs
worst expected loss max(pb,(1−p)a′) compared with knowing the deliveries.
The two witnesses prove equality. Balancing gives p=a′/(a′+b).
At x=50,000 even this optimal lottery loses between 0.899 and 1.087 s
across the tables. This prices missing information about the first
decision only. It does not assume random arrivals.

### A single return changes which deliveries matter

In PP23 a return is available when building circuit 3. In P123 the
controller might have spent it while building circuit 2. The cancellation
in the theorem now fails. Enumerate every subset of at most one temporary
return and all 13 schedules. With x=50,000 and h=0 the two jobs below
have equal current and total work. Each winner is unique in every table.

| y | z | Winner | Minimum loss for the opposite first action |
|---:|---:|---|---:|
| 200,000 | 0 | P12P, build now | 1.198690260 s |
| 100,000 | 100,000 | PP23, wait | 0.976777023 s |

**Exact result for a shared allowance.** Write J∞ = D + c − Δ.
With at most one temporary return the smallest possible margin is
min(L,J∞) and the largest is max(L,J). These are attainable even with
the later total fixed at one million. In particular the guaranteed
first queue is identical to the no-return case for every h ≥ 0.

For the upper bound, a plan that waits can use at most one temporary
return anyway. It still has P when the second build starts. Giving the
first builder two returns can only increase its advantage. The preceding
upper bound applies, and its two witnesses use at most one useful return
each. For the lower bound match the best waiting plan's last two devices.
The builder reserves its return for the last break and can therefore
copy any service choice there. It loses at most Δ in the second break.
The margin is at least L if the matched plan skips the second build,
and at least J∞ otherwise.

The all-late witness still attains L. To attain J∞ set y = z = 500,000.
PP23 and P123 win within their respective actions. Among the 13 plans
starting on P, even denying these two any temporary return and allowing
each rival one at h=0 leaves a gap of at least 1,846,127,740 ns in
all tables. As before, changing x shifts each class uniformly. The
21 other starts are dominated **at equal prices**, as proved above.
Both breaks have enough work to use the full overlap credit. Define
Δ₃ = R(u₃,v₃,B₃) − R(w₃,v₃,B₃), where w₃ is circuit 2's service time
and u₃ is P's. Both calculations check Δ₃ > Δ in every table.
Therefore the best saving from the single return for **both** plans
is max(0, Δ₃ − f − h). It cancels from the margin, leaving J∞.

Our first check incorrectly required the price disadvantage test to
hold even against a copy of the same plan that starts on device 0.
That stronger test failed. The proof only uses equal-price dominance
to reduce the 34 plans to 13, then uses the disadvantage test on those
13. The second calculator also checks the witnesses over all 34 at
equal prices. This extension followed the initial analysis.

### A narrow cancellation we would not design around

For fixed costs, there is a small interval of h where the two endpoints
give the same strict sign **at every integer x within each table**.
Tables can disagree with one another. Let k be the first integer with
L(k)>0. No table has a tie in L. The condition is J(k−1,h)<0<J(k,h).
Using the verified unsaturated price at both boundaries and intersecting
over tables gives **26,238 < h < 38,198 ns**. At either endpoint there
is a tie. Beyond the interval at least one table and queue admit
opposite signs. The reason is the granularity of whole batches.

An ordinary P launch reaches its first service marker at 9,028 ticks,
835 beyond the 8,193 ticks already charged. Pricing those 835 ticks at
40 ns gives 33,400 ns, inside the interval. The marker is a proxy.
We did not time a controller restoring live state. Even the baseline
h=0 can change its recommendation at x=24,561 under this proxy.

We tried to break the interval. At h=26,780 ns reduce the first build
price for Semeion block 1 by 412 ns in the original program at x=13,292.
The late and early margins become +130 and −130 ns. For the longer
program increase that same recorded price by 11,288 ns at x=13,293.
They become −130 and +130 ns. Because the early margin never increases
with h, the first example works for all larger h and the second for all
smaller h. **No single h eliminates the reversal throughout that price
neighborhood.** These perturbations were chosen after inspection. They
are not estimates of timing error.

### Which finding is less fragile?

For a sufficient guarantee, match a waiting schedule with the same
suffix and pay for a return whenever needed. This uses at most f+h in
gap two regardless of the later build prices. The first production plus
service cost, with usable fraction t, is the minimum over m of

    max(B₁, (1−t)B₁ + m u₁) + (x−m)v₁.

Each term, and hence the minimum, increases weakly with B₁ and 1−t.
At x=50,000, h=0, B₁=32 s and t=0.995, even the worst matched margin
is 105,404,500 ns. The guarantee holds for cheaper first builds and
greater overlap under the same fixed bills. This says nothing about
whether such overlap is physically achievable. A board test must time
the return, programming and transfer, state movement, first correct
prediction and any interference with the build.

## 4. How to challenge the calculation

From the repository root, run `make returns`. The [first implementation](returns.py)
uses the public billing supplement and an algebraic overlap formula.
The [second](return_check.py) uses the original launch, build and longer
program records. It reconstructs 34 schedules, optimizes integer splits
by binary search and checks every unsaturated second-gap queue.
The [tests](../tests/test_returns.py) also compare with brute force,
inject a one-nanosecond suffix error and break the rate ordering.
[Per-table results](returns.json) include the limits and rational mixed
strategies. The [analysis record](RETURN_PLAN.md) describes what was
already known. See the [literature notes](../research/prior_art.md)
for the older switching-cost and switching-budget problems.
