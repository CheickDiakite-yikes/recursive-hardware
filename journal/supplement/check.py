"""Independent integer checks on the companion tables. Python 3.10+."""
import csv
from fractions import Fraction
from itertools import permutations, product
from pathlib import Path


def require(ok, *detail):
    if not ok:
        raise ValueError(detail)


def read(filename, fields, key_length):
    rows = {}
    with Path(__file__).with_name(filename).open(encoding="ascii", newline="") as stream:
        lines = csv.reader(stream)
        header = fields.split()
        require(next(lines) == header, filename, "header")
        for row in lines:
            require(len(row) == len(header), filename, "row length")
            values = tuple(v if h in ("reader", "device", "path", "segment") else int(v)
                           for h, v in zip(header, row))
            key = values[:key_length]
            require(key not in rows and min(values[key_length:]) > 0, filename, key)
            rows[key] = values[key_length:]
    return rows


# At round g a newly launched device can only be P or g.
def permitted(path):
    return all(h in ("P", str(g)) or (g > 0 and path[g-1] == h)
               for g, h in enumerate(path))


PATHS = {"".join(p) for p in product("P0123", repeat=4) if permitted(p)}
WAIT = {p for p in PATHS if set(p) <= set("P0")}
EARLY = PATHS - WAIT
P = "PPPP"
TABLES = list(product("AB", range(1, 6)))


def rebuild():
    prices = read("prices.csv", "reader block device build_ns bytes", 3)
    timings = read("ticks.csv", "reader start span device one two three", 4)
    bills = read("bills.csv", "reader block path firmware_ns build_ns bytes ticks "
                 "base_ns gap1_ns gap2_ns gap3_ns", 3)
    require((len(PATHS), len(WAIT)) == (34, 5), "schedule count")
    require((len(prices), len(timings), len(bills)) == (50, 52, 340), "coverage")
    require({b[0] for b in bills.values()} == {392916750}, "different firmware")
    used = set()
    tables = {}
    for r, block in TABLES:
        for h in "P0":
            require(prices[r, block, h] == prices["A", block, h], "shared design")
        table = {}
        for p in sorted(PATHS):
            start = 0
            ticks = volume = 0
            rates = []
            while start < 4:
                device = p[start]
                stop = start + 1
                while stop < 4 and p[stop] == device:
                    stop += 1
                key = (r, start, stop - start, device)
                used.add(key)
                one, two, three = timings[key]
                ticks += one
                volume += prices[r, block, device][1]
                increase = 0
                for gap in range(max(1, start), stop):
                    slot = (r, gap, 1, device)
                    used.add(slot)
                    x, y, z = timings[slot]
                    require(0 < y-x == z-y, "single-round increment", slot)
                    increase += y-x
                    rates.append(40*(y-x))
                require(two-one == three-two == increase, "joint increment", key)
                start = stop
            construction = sum(prices[r, block, h][0] for h in set(p))
            bill = bills[r, block, p]
            base = bill[0] + construction + 100*volume + 40*ticks
            require(bill[1:] == (construction, volume, ticks, base, *rates), r, block, p)
            table[p] = (base, *rates)
        tables[r, block] = table
    require(used == set(timings), "unused launch")
    return tables


def amount(row, q):
    a, b, c, d = row
    x, y, z = q
    return a+b*x+c*y+d*z


def clearance(tables, path, q):
    require(all(type(x) is int and x >= 0 for x in q), "invalid workload")
    return min(amount(t[k], q)-amount(t[path], q)
               for t in tables for k in PATHS if k != path)


def earliest(table):
    """Eliminate every early option over the simplex of total at most n."""
    def excluded(n):
        corners = [(0, 0, 0), (n, 0, 0), (0, n, 0), (0, 0, n)]
        def dominates(w, e):
            return all(amount(table[w], q) < amount(table[e], q) for q in corners)
        return all(any(dominates(w, e) for w in WAIT) for e in EARLY)

    left, right = 0, 1
    require(excluded(left), "initial exclusion")
    while excluded(right):
        right *= 2
        require(right < 2**60, "no finite boundary")
    while right-left > 1:
        mid = (left+right)//2
        if excluded(mid):
            left = mid
        else:
            right = mid
    # Failure to exclude is insufficient. Verify a strict winner at the bound.
    for p in sorted(EARLY):
        for g in range(3):
            q = [0, 0, 0]
            q[g] = right
            if clearance([table], p, q) > 0:
                return right, p, g
    raise ValueError("lower bound without a witness")


def constraints(tables):
    """If P wins, gains dot q cannot exceed the rival's starting premium."""
    for key, table in tables.items():
        a, *rates = table[P]
        for p in sorted(PATHS - {P}):
            b, *other = table[p]
            yield tuple(x-y for x, y in zip(rates, other)), b-a, key, p


def one_upper(table):
    # Sort the largest savings per batch, then find the tightest available
    # cap for each successive prefix. See README for the weighted sum.
    rows = list(constraints({0: table}))
    best = [max(w[j] for w, *_ in rows) for j in range(3)]
    require(min(best) > 0, "missing gain")
    prefix = [0, 0, 0]
    q = [0, 0, 0]
    limit = previous = 0
    for j in sorted(range(3), key=best.__getitem__):
        prefix[j] = best[j]
        cap = min(b for w, b, *_ in rows if w == tuple(prefix))
        limit += Fraction(cap-previous, best[j])
        q[j] = (cap-sum(x*y for x, y in zip(q, prefix)))//best[j]
        previous = cap
    require(sum(q) == limit//1, "integer slack")
    return q


def joint_upper(tables):
    # Any one-coordinate cap holds for a common workload. Use the tightest
    # cap for each axis to bound the total in every remaining inequality.
    rows = list(constraints(tables))
    caps = []
    for j in range(3):
        n, key, p = min((b//w[j], key, p) for w, b, key, p in rows
                        if w[j] > 0 and w.count(0) == 2)
        print("Axis", j+1, "<=", n, "from", *key, p)
        caps.append(n)
    cuts = []
    for w, b, key, p in rows:
        m = max(w)
        if m > 0:
            bonus = sum((m-x)*u for x, u in zip(w, caps))
            cuts.append(((b+bonus)//m, key, p, w, b))
    bound, key, p, w, b = min(cuts)
    print("Tight sum cut", *key, p, w, "<=", b)
    return (caps[0], caps[1], bound-caps[0]-caps[1])


def interval(tables, lo, early, axis, end):
    hi = sum(end)
    # Every other waiting option loses to P for all totals >= hi+1.
    for w, b, key, path in constraints(tables):
        if path in WAIT:
            require(max(w) <= 0 and b > (hi+1)*max(w), key, path, "waiting alternative")
    # Each pairwise difference is affine. Checking both ends certifies a segment.
    require(end[2] >= lo, "staircase order")
    ray = [tuple(n if j == axis else 0 for j in range(3)) for n in (lo, hi)]
    leads = [clearance(tables.values(), early, q) for q in ray]
    require(min(leads) > 0, "nonstrict early witness")
    for order in permutations(range(3)):
        step = [0, 0, lo]
        margins = [clearance(tables.values(), P, step)]
        for j in order:
            step[j] = end[j]
            margins.append(clearance(tables.values(), P, step))
        if min(margins) > 0:
            if len(tables) > 1:
                print("Raise gaps in order", *(j+1 for j in order), "to", tuple(step))
            return hi, leads[0], margins[-1]
    raise ValueError("no common waiting witnesses")


def reversals(tables):
    starts = []
    for key, t in tables.items():
        lo, path, axis = earliest(t)
        hi, *_ = interval({key:t}, lo, path, axis, one_upper(t))
        starts.append(lo)
        print(*key, "individual", lo, hi)
    first = max(starts)
    last, a, b = interval(tables, first, "0022", 1, joint_upper(tables))
    print("Common inclusive interval", first, last, "count", last-first+1)
    print("Endpoint leads (ns)", a, b)
    require((first, last) == (84832, 603744), "different endpoints")
    return first, last


def starting_device(tables, first):
    """Certify the exact union for opposite *initial* devices.

    For an interval of totals [s,t], all workload vectors lie in the convex
    hull of the three single-gap vectors at s and the three at t. For a
    ray, it suffices to check the starting difference and its slope.
    """
    def axis(n, g):
        return tuple(n if i == g else 0 for i in range(3))

    # These two tables each forbid one starting device for a range of totals.
    for key, path, limits in [(("B", 2), "0000", (0, 4272)),
                              (("A", 5), P, (5613, first-1))]:
        for n in limits:
            for g in range(3):
                require(clearance([tables[key]], path, axis(n, g)) > 0,
                        "failed exclusion", key, n, g)
    for n in (4273, 5612):
        for path, g in [("0000", 0), (P, 2)]:
            require(clearance(tables.values(), path, axis(n, g)) > 0,
                    "low interval", path, n)

    # The all-gap-two winner has a minimum gap-two rate. Moving 10,000
    # batches instead rules out every schedule whose first device is 0.
    shift = 10000
    start = (0, first-shift, shift)
    require(clearance(tables.values(), "0022", axis(first, 1)) > 0, "start of ray")
    leads = []
    for table in tables.values():
        for path, row in table.items():
            require(row[2] >= table["0022"][2], "unexpected gap-two rate")
            if path[0] == "0":
                rival = table["PP2P" if path[2] == "2" else P]
                require(row[2] >= rival[2], "wrong direction", path)
                leads.append(amount(row, start)-amount(rival, start))
    require(min(leads) > 0, "a simple start survives")
    print("Opposite starts for 4273 through 5612 and all totals >=", first)
    print("Shift to gap three", shift, "minimum pairwise lead (ns)", min(leads))

    # When does the particular continuation PP2P become strictly cheapest
    # everywhere on the shifted ray? Cross each of its rivals separately.
    floors = [0]
    for table in tables.values():
        target = table["PP2P"]
        for p, row in table.items():
            if p != "PP2P":
                saving = row[2]-target[2]
                debt = target[0]-row[0]+shift*(target[3]-row[3])
                require(saving > 0 or (saving == 0 and debt < 0), "cannot stay ahead")
                if saving > 0:
                    floors.append(debt//saving+1)
    y = max(floors)
    lead = clearance(tables.values(), "PP2P", (0, y, shift))
    require(lead > 0 and clearance(tables.values(), "PP2P", (0, y-1, shift)) <= 0,
            "continuation boundary")
    print("PP2P uniquely optimal on shifted ray from", y+shift, "lead (ns)", lead)
    # With either start fixed, a minimum-slope continuation wins at
    # both endpoints. Its price difference from the other continuation
    # is therefore independent of N for all larger totals.
    regrets = []
    for key, t in tables.items():
        losses = []
        for q in ((0,y+shift,0),(0,y,shift)):
            opt = []
            for choice in ("0022","PP2P"):
                rivals = [row for p,row in t.items() if p[0]==choice[0] and p!=choice]
                target = t[choice]
                require(all(amount(target,q)<amount(row,q) and target[2]<=row[2]
                            for row in rivals),"within-start alternative",key)
                opt.append(amount(target,q))
            losses.append(opt[1]-opt[0])
        x,z = losses[0],-losses[1]
        require(x>0 and z>0 and t["0022"][2]==t["PP2P"][2],"fixed loss")
        regrets.append(Fraction(x*z,x+z))
    print("Smallest worst expected loss for that shift (ns)", min(regrets))


def remove_work(tables):
    """Exploratory deletion of the full baseline execution bill."""
    bills = read("bills.csv", "reader block path firmware_ns build_ns bytes ticks "
                 "base_ns gap1_ns gap2_ns gap3_ns", 3)
    leads = []
    for key, t in tables.items():
        reduced = {p:(a-40*bills[(*key, p)][3], *rates) for p, (a, *rates) in t.items()}
        leads.append((clearance([reduced], "0022", (0, 100000, 0)),
                      clearance([reduced], P, (0, 0, 100000))))
    minima = tuple(map(min, zip(*leads)))
    require(min(minima) > 0, "reversal lost after removing baseline ticks")
    print("Without any baseline guest ticks, minimum leads (ns)", *minima)


def reversal_100k(table, load):
    gaps, losses = [], []
    for g, expected in ((2, "0022"), (3, P)):
        rank = sorted((row[0]+100000*load(g, p, row), p) for p, row in table.items())
        cost, winner = rank[0]
        require(winner == expected and rank[1][0] > cost, "wrong or tied winner")
        gaps.append(rank[1][0]-cost)
        losses.append(min(v-cost for v, p in rank if p[0] != winner[0]))
    x, y = losses
    return (*gaps, Fraction(x*y, x+y))


def decisions(tables):
    paired = read("paired.csv", "reader batch gap device ticks", 4)
    require(len(paired) == 216, "paired data coverage")
    original, changed = [], []
    for (r, _), table in tables.items():
        original.append(reversal_100k(table, lambda g, p, row: row[g]))
        for i in range(1, 13):
            def replace(g, p, row):
                return 40*paired[r, i, g, p[g]][0]
            changed.append(reversal_100k(table, replace))
    for panels in (original, changed):
        u, v, risk = map(min, zip(*panels))
        print(len(panels), "pairs, minimum leads (ns)", u, v, "minimum minimax regret (ns)", risk)
    return original, changed


def flexible(tables):
    """Check a different firmware and reconstruct warm prices without the study code."""
    prices = read("prices.csv", "reader block device build_ns bytes", 3)
    flex = read("flex.csv", "reader segment base one two earlier later", 2)
    paired = read("paired.csv", "reader batch gap device ticks", 4)
    require(len(flex)==52, "incomplete new firmware")
    changed = {}
    for (r,i), table in tables.items():
        old = read("bills.csv", "reader block path firmware_ns build_ns bytes ticks "
                   "base_ns gap1_ns gap2_ns gap3_ns", 3)
        warm, revised, ready = {}, {}, {}
        for p, bill in table.items():
            path = []
            for g, h in enumerate(p):
                if g and p[g-1]==h:
                    continue
                span = len(p[g:])-len(p[g:].lstrip(h))
                path.append("s-%d-%d"%(g,span) if h=="P" else "w-%d-%s-%d"%(g,h,span))
            totals = [sum(flex[r,k][j] for k in path) for j in range(5)]
            for n,q in enumerate(((1,1,1),(2,2,2),(103,59,17),(13,47,101)),1):
                require(40*(totals[n]-totals[0]) == sum(x*y for x,y in zip(q,bill[1:])),
                        "flexible launch mismatch",p,q)
            shift = 40*(totals[0]-old[r,i,p][3]) + 470459708 - 392916750
            revised[p] = (bill[0]+shift, *bill[1:])
            # Both possible initial files are free. The first installation
            # is free too. A later loading of a cached file still costs time.
            remove = sum(prices[r,i,h][0] for h in set(p)&set("P0"))+100*prices[r,i,p[0]][1]
            warm[p] = bill[0]-remove
            ready[p] = revised[p][0]-remove
            for g in (2,3):
                for j in range(13):
                    def rate(h):
                        if j:
                            return 40*paired[r,j,g,h][0]
                        return table[{"P":P,"0":"0000","1":"0111","2":"0022","3":"0003"}[h]][g]
                    u = rate("P")
                    require(740000<=u and u+100000<=850000, "batch price")
                    require(46000<=u-rate(str(g))<=50000, "saving")
                    if p[g] != str(g):
                        require(rate(p[g])>=u, "cheaper fallback")
        changed[r,i] = revised
        b,c = (prices[r,i,h][0] for h in "23")
        require(b<=10000000000 and c>=15500000000, "build time")
        for t in [warm, ready]:
            require(t["PP2P"]-t[P]-b<=80000000, "return")
            for p in PATHS-{P}:
                require(t[p]-t[P]>30000000 and (p[3]!="3" or t[p]-t[P]>=c), "premium")
    lo = max(earliest(t)[0] for t in changed.values())
    hi, *_ = interval(changed,lo,"0022",1,joint_upper(changed))
    print("Flexible endpoints",lo,hi)
    # Worst cases of the two linear sufficient inequalities (microseconds).
    for a,x,y in [(0,230000,300000),(1,16500,17500)]:
        m = Fraction(a*10000000,740)+1
        crossing = Fraction(a*15500000,850)
        require(x>=m and y-x>=1000, "empty range")
        require(46*(x-m)-(1-a)*10000000-80000>30000, "early")
        require((1-a)*15500000-50*(y-crossing)>30000, "late")
    print("Both warm-device inequalities clear 30 ms for all fractions.")


if __name__ == "__main__":
    data = rebuild()
    print("Reconstructed", sum(map(len, data.values())), "bills")
    first, _ = reversals(data)
    starting_device(data, first)
    remove_work(data)
    decisions(data)
    flexible(data)
