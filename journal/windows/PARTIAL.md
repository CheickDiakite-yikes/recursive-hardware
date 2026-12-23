# What if reading has to pause during construction?

A processor reads handwriting. Its programmable circuit can use a new
rule right away. A circuit made for the previous rule must do some work
in software until the next circuit is ready. If we can briefly switch
back to the programmable processor, when should we use that chance?

With 50,000 extra batches waiting now, we found two different effects.

* With a return available at each later build, the first build needs
  about **92.535%** of its time available for reading to guarantee a win
  across the original cost tables. Even losing **all** the reading time
  during both later builds cannot undo that guarantee.
* With one return for the job, giving the processor more time to read
  during the **last** build can make **waiting today** the better choice.
  Both plans can get faster. The one that waited can gain more.
  Here the first two builds allow uninterrupted reading. The 11.51%
  crossing varies the last window alone. It gives no common percentage
  across all three builds. Optimizing the later windows separately
  generally gives only a sufficient condition for a shared percentage.

These statements concern a cost model. They do not give a board speed or
a measured overlap. The 20 tables reuse two handwriting histories, five
price blocks and two program versions. This exploratory derivation uses
the [original costs](../RETURN.md) throughout. It is separate from the
[new input test](PLAN.md). It makes no claim about recognition quality.

## What changes in the calculation

Start with the programmable machine P installed. Choose whether to build
circuit 1 for the first rule or wait. After either choice, allow the best
continuation with full knowledge of later demand. Let x, y and z count
extra batches of 32 resident drawings after lessons 1, 2 and 3.
The quantities are nonnegative integers with no probability model.
The ordinary batch and the next search still run on the scheduled device.

Build g still costs its full recorded B_g nanoseconds. Give it a window
of A_g nanoseconds for reading, from zero through B_g. The three windows
can differ. For the same build, **every plan gets the same window**.
Any old-device service beyond that window delays the change. File transfers
and memory loads still block reading. Each temporary return takes
F = 17,544,120 + h nanoseconds, where h is any nonnegative extra charge.
The first term is the programmable file transfer and memory load.
An ordinary return between lessons retains its original bill and uses no
temporary allowance. A temporary return occurs before construction and
ends on the circuit just built.

All arithmetic below uses integer nanoseconds. The assumed windows do
not model interference that changes build duration, handoff costs that
depend on the route, or a processor running two tasks concurrently.
The [original binary](../device/kernel.c) caps repetitions at three.
The [later one](../unequal.py) accepts at most a million including the
ordinary batch in a round. The large queues here are projections from
measured increments. Both programs preloaded their inputs. Neither ran
a controller that could transfer live work between machines.

## The exact worst case for building now

Call **margin** the cheapest cost of waiting minus the cheapest cost of
building now. A positive margin favors building. We ask for its minimum
over all later queues y and z, holding x, prices and windows fixed.

For an old device taking u nanoseconds per batch and a fresh one taking
v, let u ≥ v > 0 and A = ku + r with 0 ≤ r < u. The most fresh-device
time a window can save is

    R(u,v,A) = kv + max(0, v+r−u).

To serve n extra batches, add E(n,u,v,A) = max(0, nv−R) to the bill
**already containing B**. To see this, put m batches on the old device.
The extra time is max(0, mu−A) + (n−m)v. It decreases up to k, then the
first overrun may help. Further overruns cannot help. Testing k and k+1,
clipped at n, gives E. With no build the faster available device can
serve the extras, under the [original split rule](../lookahead/README.md).

Write u_g for P's time, v_g for the new circuit's and w_g for the previous
circuit's, all in gap g. The tables give w_g > u_g > v_g at gaps 2 and
3. Set

    D = xu₁ − B₁ − E(x,u₁,v₁,A₁)
    Δ_g = R(u_g,v_g,A_g) − R(w_g,v_g,A_g)       for g = 2, 3.

A plan such as P123 begins on P, then builds circuits 1, 2 and 3.
Let C(p) be its fixed bill after removing build times and all extra
batches, retaining ordinary transfers, initializations and searches.
The [cost checks](../returns.py) verify that

    a = C(PPPP) − C(P1PP) = C(PPP3) − C(P1P3)
    c = C(PP2P) − C(P12P) = C(PP23) − C(P123).

**Theorem.** In each of the 20 tables the minimum margin is

    D + min(a, c−K).

| Allowed temporary returns | K |
|---|---|
| None | Δ₂ |
| One for the whole job | min(Δ₂, max(F, Δ₃)) |
| One during each later build | min(Δ₂, F) |

Two workloads suffice to attain the minimum. Try no later work at all,
then 850,000 extra batches in each later gap. Their totals differ.
This result asks about unrestricted future demand.

**Lower bound.** The same five of the 13 P-start plans as in the
[earlier proof](../RETURN.md) are dominated. Replace P111 and P11P by
P1PP, P113 by P1P3, PP22 by PP2P and P122 by P12P. The replacement
reduces the fixed bill, keeps the same builds and can match or improve
service at each changed position. Shortening a common window cannot
invalidate that comparison. The replacement can forgo a temporary
return if P is already present.

Take the cheapest waiting plan and match it to a build-now plan with the
same last two devices. If the plan skips build 2, P can serve the second
gap in either plan and their last gaps agree. The difference is D+a.

If it makes build 2, using circuit 1 instead of P during this build costs
an extra

    δ = max(0, yv₂−R(w₂,v₂,A₂)) − max(0, yv₂−R(u₂,v₂,A₂)).

Thus 0 ≤ δ ≤ Δ₂. Define ε similarly for the last build, using z,
or set ε = 0 if that build is skipped. Then 0 ≤ ε ≤ Δ₃. Both plans
reach the last gap on circuit 2.

Without temporary returns the difference is D+c−δ. With a return at
each build the last gap cancels and the penalty falls to min(δ,F).
With one return the waiting plan can save max(0, ε−F) in the last gap.
The first builder can save max(0, δ−F, ε−F), since it must choose between
the two. Its remaining penalty is exactly

    δ + max(0, ε−F) − max(0, δ−F, ε−F) = min(δ, max(F, ε)).

Every penalty is at most its K. The first builder can only improve on
this matched plan by choosing another continuation. This proves the bound.

**Attainment.** Within either first action, changing x or A₁ adds a
common amount to every plan. At y=z=0 the cheapest waiting and building
paths are PPPP and P1PP, by direct comparison of the zero-extra bills.
This gives D+a.

At y=z=N=850,000 compare PP23 and P123 to every other path within
their respective first actions. Charge the intended winner for all
extra service on the new devices, with no overlap and no temporary
return. Give each rival the faster endpoint of every gap, charge no
temporary fee and even subtract the full duration of each later build
it makes. This generous lower bound on rival cost follows because
reading during a build can hide at most the build duration. The
[checker](partial.py) verifies that the rival still costs at least
1,069,385,748 ns more in every comparison. The windows saturate since
N u_g > B_g for g = 2, 3. Therefore δ = Δ₂ and ε = Δ₃. Both plans
are optimal within their actions and the margin is D+c−K. This proves
attainment in all three rows for every h.

## How much of the first build must be available?

For unknown later windows maximize each Δ_g separately. K is
nondecreasing in each lost credit and the two windows vary independently.
This gives the exact minimum over both windows and both future queues.
The largest loss need not occur at the full window. In 8 of 20 tables
the second gap's loss can increase when its window shrinks. The largest
change is 48,400 ns because of whole batches.

A short exact search suffices. For u < w, increasing A by u raises
R(u,v,A) by v and R(w,v,A) by at most v. The latter is nondecreasing
and rises by exactly v over a full interval of length w. Thus a maximum
of Δ lies within the last u nanoseconds of the possible window range.
Between endpoints of the form j·t−v or j·t, for t equal to u or w,
both credits are affine. Test those points and both ends of that range.

Let q = min(a, c−K) at these worst windows. A strictly positive margin
needs at least m = B₁−x(u₁−v₁)−q+1 nanoseconds of credit. If m ≤ 0,
no window is needed. Otherwise the first window that achieves it is

    A₁ = m + ceil(m/v₁) · (u₁−v₁).

Indeed each complete interval of u₁ contributes v₁, and only its last
v₁ nanoseconds earn credit. The guarantee is impossible if m > xv₁
or this window exceeds B₁. The function first_window in the checker
returns the exact result for arbitrary x, allowance and h.

For a return available at each build, c−a exceeds the base fee by
26,520 or 27,040 ns. With h ≤ 26,520 ns we have c−K ≥ a, so the
guarantee depends only on A₁. At x=50,000 the limiting table is the
longer Optical program, timing block 3. Its first build lasts
17,145,862,586 ns. The required window is **15,865,917,367 ns**.
One nanosecond less ties. For a common available fraction t, rounded
down to whole nanoseconds in each table, the exact condition is
t ≥ 15,865,917,367 / 17,145,862,586.

## Why a longer last window can favor waiting

Keep x=50,000, h=0, a single return, and full windows during the first
two builds. Vary just the last window A₃ = floor(t B₃). When that window
is short the first builder can spend the return during build 2. As it
gets longer the waiting plan can gain more from saving its return for
build 3. Neither plan becomes slower at fixed demand.

| Last window as a fraction of construction | Smallest margin over all tables and later deliveries |
|---|---:|
| 10% | +238,275,819 ns |
| 12% | −78,198,430 ns |

The first tie occurs in the longer Semeion program, block 3, at
**3,575,781,900 ns** out of 31,077,260,417 ns. Thus the all-table
strict guarantee holds exactly for t < 3,575,781,900 / 31,077,260,417.
This is a threshold on the model. It is not a proposed controller
accuracy.

To verify the boundary, each table has D+a > 0 and F < D+c < Δ₂.
Consequently the first tie occurs when Δ₃ reaches D+c. One cannot
assume Δ₃ is monotone. For u, w and v in gap 3, put s = v/u−v/w.
The [split rounding bound](../MECHANISM.md) places R(b,v,A) between
Av/b−v(b−v)/b and Av/b for an old batch time b. Subtract the two
intervals to obtain

    sA − v(u−v)/u ≤ Δ₃(A) ≤ sA + v(w−v)/w.

The checker uses this envelope to bound the interval containing
all ties. It scans the same affine event points within that interval.
It checks the first tie and the preceding nanosecond for every table
and verifies that the limiting table stays strictly negative thereafter.
Thus the guarantee cannot reappear at a larger fraction.

## Reproduce or challenge

From the repository root with Python 3.10 or later, run

```sh
python3 -B -m journal.windows.partial
python3 -B -m unittest discover -s tests -p test_partial.py -v
```

The [tests](../../tests/test_partial.py) independently price the 13 plans
by enumerating return subsets and using a convex search over whole-batch
splits. They test the limits, zero availability, large charges, tiny
windows by exhaustion and a deliberately corrupted bill. No network,
simulator or original run folders are needed.
