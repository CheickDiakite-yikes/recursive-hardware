# Two delays that pass separately can fail together

A machine can lose reading time while a new circuit is being made. It
can also lose time whenever it switches circuits. How much room is there
for both? We asked this after automated review. We chose these costs
after looking at the data to expose a failure.

Start with 50,000 extra batches and a temporary return available at
each later build. The next two deliveries are unknown. Add a delay of
200 milliseconds to **each** circuit change, ordinary or temporary,
on top of the existing file and memory charges. Independently limit
reading to 95% of the first build. We have measured neither delay on a
board. Read each cell as the *smallest* advantage of building now across
the indicated tables, later windows and deliveries. Units are milliseconds.

| Time available in first build | Extra per change | Earlier 20 tables | New 120 combinations |
|---|---:|---:|---:|
| 100% | 0 | 1,198.663220 | 1,172.887580 |
| 100% | 200 | 798.663220 | 772.887580 |
| 95% | 0 | 395.840810 | 368.955410 |
| 95% | 200 | −4.159190 | −31.044590 |

Positive means building wins for every later delivery. A negative number
means there exists a delivery where waiting wins. Take no extra work
after lesson two, then 850,000 extra batches after lesson three. Let
reading continue throughout the third build. For Optical, timing block 3,
new drawing set 10, waiting wins by 31.044590 ms. Each delay alone still
leaves a strict win for building, including on this same example.

## Joint guarantee

Use the [notation and integer service formula](PARTIAL.md). The machine
starts on P. Give both sides the same build times, the same windows and
full information about later work once the first choice is fixed. Set q
to the extra delay per change and A to the first usable window in ns.
This model adds q outside the window. It assumes paused reading changes
only available time and does not add a restart, lost state or buffer cost.

For each table, any initial queue x of whole batches and any A from
zero to the first construction time, the exact minimum over later queues
and later windows of waiting time minus building time is

    xu₁ − B₁ − E(x,u₁,v₁,A) + a − 2q.

We checked the entire range from 0 through 599,331,611 ns per change
for the earlier tables and 0 through 586,443,791 ns for the new ones.
These limits include one ns above the respective first ties at full
availability and x = 50,000. They are proof ranges, not claims that the
formula fails immediately outside them. Window fractions round down to
whole ns. Long queues are mathematical inputs to the model.

**Lower bound.** There are five waiting plans. Copy the last two
symbols after building first. If the waiting plan stays on P for
lesson two, return to P at that point. The offset in fixed bills
apart from the first construction price is a. Otherwise borrow P
while building circuit 2 and match any later borrowing. This pays the
extra transfer and load F. The resulting offset is c−F, at least a.
Both companions make exactly two additional changes. Each can match
all later service, even if a later window is empty. Subtracting 2q
therefore bounds the difference for every choice of future work.
The [checker](joint.py) verifies the pairing including PP22.

**Attainment.** Use the delivery above and set the second window to zero.
The cheapest plans are PPP3 and P1P3. The first waits on P and builds
circuit 3. The second builds 1, reinstalls P and then builds 3. Their
later service is identical. Neither needs temporary use. Check both
ends of the stated q interval by enumerating every legal plan and
subset of temporary uses with the separate integer split solver.
Each such bill is affine in q. Subtract the appropriate winning bill.
If the result is nonnegative at both ends it stays nonnegative between
them. Varying x or A adds the same amount within each first choice.
The witness therefore works throughout the interval and attains the
lower bound. It need not work at different construction prices.

This proof concerns a worst case over possible futures. Its conclusion
does not transfer to a requirement that all three usable fractions be
identical, or to the fixed deliveries of the prediction on page 25.
Neither a probability of a bad delivery nor a controller capable of
sustaining these rates follows from it.

Run `python3 -B -m journal.windows.joint` and compare with
[joint.json](joint.json). The tests additionally use random legal
windows, deliberately break a paired price, check both signs and
verify an exact tie where the loss of reading time and the two
changes consume all of the advantage.
