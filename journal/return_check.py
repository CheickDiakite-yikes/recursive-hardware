"""Independent finite checks for the optional return to programmable service.

Read only the original three tables. All calculations after decimal parsing use
integer nanoseconds. A path includes every ordinary round and launch. We drop
only the common firmware compilation charge within each panel. Earlier build
times can overlap extra reads, but transfers and launches never overlap.
"""
from itertools import groupby, product
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
TICK, BYTE, RAM = 40, 100, 8193
FIRST, TAIL = 50_000, 1_000_000


def check(ok, *reason):
    if not ok:
        raise ValueError(reason)


def table(study):
    return json.loads((HERE / study / 'results.json').read_bytes(), parse_float=str)


def ns(seconds):
    """Round the printed decimal once, avoiding machine floating point."""
    units, fraction = seconds.split('.')
    den = 10**len(fraction)
    q, r = divmod(int(fraction)*10**9, den)
    check(2*r != den, 'ambiguous half nanosecond')
    return int(units)*10**9 + q + int(2*r > den)


def paths():
    for state in product('0P', '0P1', '0P12', '0P123'):
        if all(state[g] in (state[g-1], 'P', str(g)) for g in range(1, 4)):
            yield ''.join(state)


def replay(device, longer, counts):
    """Recover rates from differences and reconstruct the ordinary job."""
    runs, rows = device['runs'], longer['paths']
    check(not device['mismatches'] and set(paths()) == set(rows), 'wrong job set')
    rates, programs = {}, [{}, {}]
    for gap in range(1, 4):
        for h in 'P0123'[:gap+2]:
            tag = f's-{gap}-1' if h == 'P' else f'w-{gap}-{h}-1'
            a, b, c = [v['ticks'] for v in runs[tag]]
            check(c-b == b-a > 0, tag)
            rates[gap, h] = TICK*(b-a)
        r = lambda h: rates[gap, str(h)]
        check(all(r(k) > r('P') > r(gap) for k in range(gap)), 'rate order')
    for p, row in rows.items():
        start, launches = 0, []
        for h, group in groupby(p):
            span = len(list(group))
            tag = f's-{start}-{span}' if h == 'P' else f'w-{start}-{h}-{span}'
            launches.append(tag)
            start += span
        check(launches == row['segments'], p)
        work = sum(runs[key][0]['ticks'] for key in launches)
        revised = row['measured'][0]
        check(revised-work == row['base_change'], p)
        slope = [rates[g, p[g]]//TICK for g in range(1, 4)]
        check(slope == row['rates'], p)
        for extra, observed in zip(counts, row['measured'], strict=True):
            check(revised + sum(x*y for x, y in zip(extra, slope, strict=True)) == observed, p)
        programs[0][p], programs[1][p] = TICK*work, TICK*revised
    return rates, programs


def elapsed(n, u, v, build, available=None):
    """Find the minimum by binary search on forward differences of a convex cost."""
    a = build if available is None else available
    check(0 <= a <= build and n >= 0 and min(u, v) > 0, 'invalid gap')
    def cost(m):
        return build + max(0, m*u-a) + (n-m)*v
    lo, hi = 0, n
    while lo < hi:
        m = (lo+hi)//2
        if cost(m) <= cost(m+1):
            hi = m
        else:
            lo = m+1
    return cost(lo)


class Panel:
    def __init__(self, history, times, rates, work):
        names = {'P': 'serial', **{str(i): f'wired-{h:02x}' for i, h in enumerate(history[:4])}}
        self.r = rates
        self.b = {h: ns(times['seconds'][names[h]]) for h in '123'}
        trans = {h: BYTE*times['boards'][tag]['bytes'] for h, tag in names.items()}
        self.fee = trans['P'] + RAM*TICK
        self.fixed = {p: w + sum(trans[t] for s, t in zip(p, p[1:]) if s != t)
                      for p, w in work.items()}

    def price(self, p, q, budget, surcharge=0):
        """For each path take the largest positive temporary-return savings.

        Each use ends on the same planned circuit, so one cannot change
        another's cost. Budget 0 forbids these returns. Budget 1 allows
        one per job. Budget 3 leaves every gap free to make its own choice.
        """
        total = self.fixed[p]
        gains = []
        for g, n in enumerate(q, 1):
            old, new = p[g-1:g+1]
            build = self.b[new] if new == str(g) else 0
            v = self.r[g, new]
            best = elapsed(n, self.r[g, old], v, build)
            total += best
            if build and old != 'P':
                other = elapsed(n, self.r[g, 'P'], v, build) + self.fee + surcharge
                gains.append(max(0, best-other))
        return total-sum(sorted(gains, reverse=True)[:budget])

    def lead(self, q, budget, surcharge=0, pair=None):
        values = [(self.price(p, q, budget, surcharge), p) for p in self.fixed]
        wait = min(item for item in values if item[1][1] != '1')
        buy = min(item for item in values if item[1][1] == '1')
        if pair:
            check((wait[1], buy[1]) == pair, 'extremal paths', q, wait, buy)
            check(sum(v == min(wait[0], buy[0]) for v, _ in values) == 1,
                  'nonunique witness', q)
        return wait[0]-buy[0]

    def first(self, x, price, available):
        u, v = self.r[1, 'P'], self.r[1, '1']
        return x*u-elapsed(x, u, v, price, available)

    def window(self, proxy):
        """Which temporary surcharges agree on every integer first demand?

        Both tail leads increase strictly with x. One more batch costs u
        when waiting, and at most v < u when building. Locate the sign
        change on the late tail independently of the early tail. A unique
        common action for every x needs the same sign change on both.
        """
        def late(x):
            return self.lead((x, 0, TAIL), 3)
        def early(x, h):
            return self.lead((x, TAIL, 0), 3, h)
        left, right = 0, FIRST
        check(late(left) < 0 < late(right), 'late crossing')
        while right-left > 1:
            x = (left+right)//2
            if late(x) < 0:
                left = x
            else:
                right = x
        check(late(left) < 0 < late(right), 'late tie')
        # Early lead is the larger of the no-return lead (constant)
        # and the paid-return lead (slope -1 in the temporary fee).
        # The former is negative even at the first positive late x.
        check(self.lead((right, TAIL, 0), 0) < 0, 'return optional')
        lower, upper = early(left, 0), early(right, 0)
        check(lower < proxy < upper and early(left, proxy) < 0 < early(right, proxy),
              'launch proxy')
        for x, h in [(left, lower), (right, upper)]:
            if h > 0:
                check([early(x, h+step) for step in (-1, 0, 1)] == [1, 0, -1],
                      'fee endpoint', x, h)
        return lower, upper, right

    def shared(self, delta):
        q = FIRST, TAIL//2, TAIL//2
        # The 21 starts on device 0 are already dominated at equal prices.
        # Among P starts test the winner even at a price disadvantage.
        slack = min(self.price(p,q,1)-self.price(w,q,0)
                    for w in ('PP23','P123') for p in self.fixed
                    if p[0]=='P' and p[1]==w[1] and p!=w)
        check(slack > 0, 'split slack')
        gain = []
        for g in (2,3):
            v, t = self.r[g, str(g)], self.b[str(g)]
            def cost(h):
                u = self.r[g, h]
                check(q[g-1]*u>t, 'unsaturated', h)
                return elapsed(q[g-1],u,v,t)
            gain.append(cost(str(g-1))-cost('P'))
        check(gain[1]>gain[0]==delta, 'wrong choice of return')
        return slack

    def certificate(self):
        """Reduce each action to two pairs of matched suffixes.

        Replacing all initial 0s by P never increases extra service time:
        P can follow the same splits, even those using a temporary P.
        The other eliminations use the same or faster service throughout.
        """
        f, r = self.fixed, self.r
        zero = [f[p]-f[p.replace('0', 'P')] for p in f if p[0] == '0']
        check(len(zero) == 21 and min(zero) > 0, 'ready state')
        for a, b in [('P111','P1PP'), ('P11P','P1PP'), ('P113','P1P3'),
                     ('PP22','PP2P'), ('P122','P12P')]:
            check(f[a] > f[b], 'stale route', a, b)
        a, a3 = (f[p]-f[p[0]+'1'+p[2:]] for p in ('PPPP','PPP3'))
        b, b3 = (f[p]-f[p[0]+'1'+p[2:]] for p in ('PP2P','PP23'))
        check(a == a3 and b == b3, 'suffix interaction')
        check(f['PP2P'] > f['PPPP'] and f['PP23'] > f['PPP3'], 'skip build 2')

        # Independently grow each overlap credit one old batch at a time.
        # For y >= stop both credits are constant since their next terms
        # decrease strictly. Check the entire finite prefix, including y=0.
        cost, v = self.b['2'], r[2, '2']
        u, w = r[2, 'P'], r[2, '1']
        stop = cost//u + 1
        check(w > u > v and stop < TAIL, 'tail bound')
        delta = elapsed(stop, w, v, cost)-elapsed(stop, u, v, cost)
        hp = hw = 0
        for y in range(stop+1):
            hp = max(hp, y*v-max(0, y*u-cost))
            hw = max(hw, y*v-max(0, y*w-cost))
            loss = hp-hw
            check(0 <= loss <= delta, 'loss at intermediate demand', y)
            if loss < delta:
                # The cheaper wait path may skip build 2. Even before
                # crediting its smaller fixed bill or its faster third
                # gap this saves at least the missing part of the loss.
                check(cost + y*v-hp-y*u >= delta-loss, 'gap two', y)
        check(hp-hw == delta > self.fee, 'saturation')
        return a, b, delta, min(zero)


def verify():
    devices = table('device')['cases']
    bills = table('prices')['passes']
    longer = table('longer')
    check([row['pass'] for row in bills] == [1, 2, 3, 4, 5], 'price blocks')
    check(len(set(paths())) == 34, 'path count')
    cutoffs = {0: [], 1: [], 3: []}
    shared_slack = []
    immediate, temporary, split, burst, ready, stress = [], [], [], [], [], []
    lower, upper = [], []
    # Original one-round P launches have a measured first-service marker.
    # Count only the time after RAM loading as an illustrative extra charge.
    # This is neither a measured temporary reload nor a new longer-binary trace.
    markers = [row['rounds'][0]['begin']
               for name in ('pen_optical', 'pen_semeion')
               for gap in (1, 2, 3)
               for row in devices[name]['runs'][f's-{gap}-1']]
    check(markers == [9028]*18, 'original P preamble')
    proxy = (markers[0]-RAM)*TICK
    for name in ('pen_optical', 'pen_semeion'):
        rates, programs = replay(devices[name], longer['cases'][name], longer['extra'])
        for variant, work in enumerate(programs):
            for times in bills:
                d = Panel(devices[name]['history'], times, rates, work)
                a, b, delta, zero = d.certificate()
                shared_slack.append(d.shared(delta))
                lo, hi, crossing = d.window(proxy)
                panel = (name, variant, times['pass'])
                lower.append((lo, panel, crossing-1))
                upper.append((hi, panel, crossing))
                ready.append(zero)
                first = d.first(FIRST, d.b['1'], d.b['1'])
                immediate.append(first+a)
                temporary.append(first+b-d.fee)
                e = d.first(FIRST, 32_000_000_000, 31_840_000_000)
                stress.append(e+min(a, b-d.fee))
                # Tail witnesses for the two extremal suffix classes.
                for budget, loss in [(0, delta), (3, d.fee)]:
                    late = d.lead((FIRST, 0, TAIL), budget, pair=('PPP3','P1P3'))
                    early = d.lead((FIRST, TAIL, 0), budget, pair=('PP2P','P12P'))
                    check((late, early) == (first+a, first+b-loss), 'endpoints')
                    # Once the first build has saturated, both leads rise
                    # by the same positive amount per extra first batch.
                    u, v = rates[1, 'P'], rates[1, '1']
                    x = FIRST + (-min(early, late))//(u-v) + 1
                    check(x-1 > d.b['1']//u, 'before saturation')
                    cutoffs[budget].append(x)
                    for n in (x-1, x):
                        low = min(d.lead((n, 0, TAIL), budget), d.lead((n, TAIL, 0), budget))
                        check((low > 0) == (n == x), 'boundary', n)
                k = cutoffs[0][-1]
                for x in (FIRST,k-1,k):
                    target = d.lead((x,TAIL,0),0)
                    for h in (0,proxy,10**12):
                        mixed = d.lead((x,TAIL//2,TAIL//2),1,h,pair=('PP23','P123'))
                        check(mixed==target, 'equal-total split', x, h)
                        if x!=FIRST:
                            check((min(mixed,d.lead((x,0,TAIL),1,h))>0)==(x==k), 'shared cutoff')
                cutoffs[1].append(k)
                # Extra surcharge applies only to the temporary reloads.
                fee_limit = temporary[-1]
                for h in (fee_limit-1, fee_limit, fee_limit+1):
                    check(d.lead((FIRST, TAIL, 0), 3, h) == fee_limit-h, 'temporary charge')
                split.append(-d.lead((FIRST,100_000,100_000), 1, pair=('PP23','P12P')))
                burst.append(d.lead((FIRST,200_000,0), 1, pair=('PP2P','P12P')))
                if name == 'pen_optical' and variant == 1 and times['pass'] == 3:
                    check(d.lead((24_561, 100_000, 0), 3) == 4_580 and
                          d.lead((24_561, 0, 100_000), 3) == -22_460, 'one batch below')
                    price = 36_018_298_660
                    check(d.first(FIRST, price, price)+a == 0 and
                          d.first(FIRST, price-1, price-1)+a == 1, 'production boundary')
    # At each endpoint one panel admits a tie. Strictly outside this
    # interval that panel admits opposite actions at two equal totals.
    check(max(lower)[1:] == (('pen_semeion', 0, 1), 13_292) and
          min(upper)[1:] == (('pen_semeion', 1, 1), 13_293), 'limiting panels')
    # Deliberate post-hoc price perturbations. For h at least 26,780 ns,
    # the original example favors waiting on the early tail. For h at
    # most 26,780 ns, the longer example favors building on that tail.
    # The late-tail decision is unchanged by h and opposite in each case.
    name = 'pen_semeion'
    rates, programs = replay(devices[name], longer['cases'][name], longer['extra'])
    for work, change, x, margin in zip(programs, (-412, 11_288), (13_292, 13_293),
                                       (130, -130), strict=True):
        d = Panel(devices[name]['history'], bills[0], rates, work)
        check(d.b['1'] == 8_831_804_502, 'sensitivity baseline')
        d.b['1'] += change
        check(d.lead((x, 0, TAIL), 3, 26_780) == margin and
              d.lead((x, TAIL, 0), 3, 26_780) == -margin, 'sensitivity witness')
    result = dict(panels=len(ready), ready_advantage_ns=min(ready),
                  window_lower_ns=max(lower)[0], window_upper_ns=min(upper)[0],
                  launch_proxy_ns=proxy,
                  shared_batches=max(cutoffs[1]), shared_slack_ns=min(shared_slack),
                  no_return_batches=max(cutoffs[0]), repeated_return_batches=max(cutoffs[3]),
                  ordinary_return_ns=min(immediate), temporary_surcharge_ns=min(temporary),
                  one_return_split_ns=min(split), one_return_burst_ns=min(burst),
                  price_stress_ns=min(stress))
    check(result == dict(panels=20, ready_advantage_ns=38_503_760,
                         window_lower_ns=26_238, window_upper_ns=38_198,
                         launch_proxy_ns=33_400,
                         shared_batches=129_807, shared_slack_ns=1_846_127_740,
                         no_return_batches=129_807, repeated_return_batches=24_562,
                         ordinary_return_ns=1_198_663_220, temporary_surcharge_ns=1_198_690_260,
                         one_return_split_ns=976_777_023, one_return_burst_ns=1_198_690_260,
                         price_stress_ns=105_404_500), 'certificate drift', result)
    return result


if __name__ == '__main__':
    print(json.dumps(verify(), indent=2, sort_keys=True))
