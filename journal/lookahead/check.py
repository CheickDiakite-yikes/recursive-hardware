"""Exploratory comparison with a programmable image already available.

Only read the anonymous arithmetic inputs. No prices for freshly acquired
devices are shared between jobs. Each path gets one processor at a time.
"""
from csv import DictReader
from fractions import Fraction
from hashlib import sha256
from io import StringIO
from itertools import product
import json
from pathlib import Path
import sys
from zipfile import ZipFile

ROOT = Path("journal/lookahead")
SOURCE = Path("output/journal/evidence.zip")
CASES = tuple(a+str(i) for a in "AB" for i in range(1,6))


def need(value, *why):
    if not value:
        raise ValueError(why)


def inputs():
    digests = {}
    with ZipFile(SOURCE) as z:
        def read(name):
            raw = z.read(name+".csv")
            digests[name] = sha256(raw).hexdigest()
            return list(DictReader(StringIO(raw.decode("ascii"))))
        costs, prices, times = map(read, ("bills","prices","ticks"))
    build, size, rates = {}, {}, {}
    for row in prices:
        ident = row["reader"]+row["block"], row["device"]
        build[ident], size[ident] = int(row["build_ns"]), int(row["bytes"])
    for row in times:
        if row["span"] == "1" and row["start"] != "0":
            k = row["reader"], int(row["start"]), row["device"]
            one, two, three = [int(row[n]) for n in ("one","two","three")]
            need(two-one == three-two > 0, "service rate", k)
            rates[k] = 40*(two-one)
    initial = {k:{} for k in CASES}
    ticks = {}
    for row in costs:
        k, path = row["reader"]+row["block"], row["path"]
        start = path[0]
        need(ticks.setdefault((k[0],path),int(row["ticks"]))==int(row["ticks"]), "work drift")
        need(path not in initial[k] and start in "0P", "duplicate or invalid path")
        need(all(int(row[f"gap{g}_ns"]) == rates[k[0],g,path[g]] for g in (1,2,3)),
             "rate differs from bill")
        # If starting on 0, a cached P has no production charge on its first use.
        # Every change of device still includes a transfer and a fresh launch.
        free = {"P", start} & set(path)
        base = int(row["base_ns"])-sum(build[k,h] for h in free)-100*size[k,start]
        need(base == int(row["firmware_ns"])+40*int(row["ticks"])+
             sum(build[k,h] for h in set(path)-free)+
             100*sum(size[k,b] for a,b in zip(path,path[1:]) if a != b), "charge")
        initial[k][path] = base
    need((len(build), len(rates), len(costs)) == (50,24,340), "input coverage")
    need(all(len(d)==34 and sum(p[0]=="P" for p in d)==13 for d in initial.values()),
         "schedule count")
    return digests, initial, build, size, rates, ticks


DIGESTS, BASE, BUILD, SIZE, RATE, TICKS = inputs()


def extra(n, before, after, construction, mode):
    """Best incremental time over the zero-extra bill and old-device count."""
    if mode == "serial":
        return n*after, 0
    # At most two candidates. Below the elbow, taking more old-device
    # batches is free. Above it, it never pays to take more unless the
    # old machine is faster, in which case taking all also suffices.
    if before < after:
        return max(0,n*before-construction), n
    last = min(n,construction//before)
    a = (n-last)*after
    if last < n and (last+1)*before-construction < after:
        return a-after+(last+1)*before-construction, last+1
    return a, last


def score(k, path, q, mode="overlap", shift=None, prices=None, byte_ns=100, rates=RATE):
    nsec = BASE[k][path]+(0 if shift is None else 40*shift[k[0],path])
    counts = []
    for g, count in enumerate(q, 1):
        old, new = path[g-1:g+1]
        price = BUILD[k,new] if new == str(g) else 0
        if price and prices:
            nsec += prices[g-1]-price
            price = prices[g-1]
        if old != new:
            nsec += (byte_ns-100)*SIZE[k,new]
        v = rates[k[0],g,new]
        inc, used = extra(count, rates[k[0],g,old], v, price, mode)
        if mode in ("staging","reload") and price and old!="P":
            fee = 0 if mode=="staging" else byte_ns*SIZE[k,"P"]+40*8193
            staged,m = extra(count, rates[k[0],g,"P"], v, price, mode)
            inc,used = min((inc,used),(staged+fee,m))
        nsec += inc
        counts.append(used)
    return nsec, counts


def rank(k,q,mode="overlap",starts="P0",**kw):
    return sorted((score(k,p,q,mode,**kw)[0],p) for p in BASE[k] if p[0] in starts)


def changes():
    stable = Path("journal/longer/results.json")
    data = json.loads(stable.read_bytes())
    DIGESTS["longer"] = sha256(stable.read_bytes()).hexdigest()
    delta = {}
    for (r,p), old in TICKS.items():
        name = {"A":"pen_optical", "B":"pen_semeion"}[r]
        item = data["cases"][name]["paths"][p]
        need(item["rates"] == [RATE[r,g,p[g]]//40 for g in range(1,4)],"rate change")
        need(item["measured"][0]-old==item["base_change"],"base change")
        delta[r,p] = item["base_change"]
    return delta


X = 50000
TESTS = [((X,100000,0),"PP2P"), ((X,0,100000),"P1P3")]


def knots(k,p,g):
    if p[g] != str(g):
        return []
    b = BUILD[k,p[g]] // RATE[k[0],g,p[g-1]]
    return [b,b+1]


def saturate(g):
    return max(i for k in CASES for p in BASE[k] for i in knots(k,p,g))


def price(k,p,y,z):
    return score(k,p,(X,y,z))[0]


def rays():
    """Solve both one-dimensional problems once all build overlaps saturate."""
    result = {}
    for g, target in [(2,"PP2P"),(3,"P1P3")]:
        cutoff = saturate(g)
        def time(k,p,n):
            return price(k,p,n,0) if g==2 else price(k,p,0,n)
        lower = [cutoff]
        for k in CASES:
            for p in BASE[k]:
                if p == target:
                    continue
                lead = time(k,p,cutoff)-time(k,target,cutoff)
                slope = RATE[k[0],g,p[g]] - RATE[k[0],g,target[g]]
                need(slope>0 or (slope==0 and lead>0), "loses on tail", k,p)
                if slope:
                    lower.append(cutoff+(-lead)//slope+1)
        start = max(lower)
        def closest(n):
            return min((time(k,p,n)-time(k,target,n),k,p)
                       for k in CASES for p in BASE[k] if p!=target)
        need(closest(start)[0]>0 and closest(start-1)[0]<=0, "ray", target)
        result[target] = dict(first=start, saturated_by=cutoff, lead=closest(start),
                              predecessor=closest(start-1))
    return result


def exclude_smaller(n):
    """One table precludes common opposite actions on an entire square."""
    k = "B5"
    cert = {}
    for p in BASE[k]:
        if p[1]=="1":
            continue
        options = []
        for t in ("P1PP","P1P3"):
            corners = [[0,n]+[u for path in (p,t) for u in knots(k,path,g) if u<=n]
                       for g in (2,3)]
            gap = min(price(k,p,y,z)-price(k,t,y,z) for y,z in product(*corners))
            options.append((gap,t))
        gap,t = max(options)
        need(gap>0, "competing action survives",p)
        cert[p] = dict(beaten_by=t, margin_ns=gap)
    return cert


def far_tail():
    """For every y and every z >= z0, find the complete list of winners."""
    left, right = "P1P3","PP23"
    # Choose z large enough for each path's gap-three slope to reach its
    # ordinary value. Check a lower bound on z that works for all y.
    z0 = 368430
    need(z0>=saturate(3),"gap 3 unsaturated")
    data = {}
    for k in CASES:
        y0 = saturate(2)
        gain = RATE[k[0],2,"P"]-RATE[k[0],2,"2"]
        debt = price(k,right,y0,z0)-price(k,left,y0,z0)
        cut = y0+debt//gain+1
        need(cut>y0,"transition before saturation")
        margins = []
        for p in BASE[k]:
            for t in (left,right):
                if p==t:
                    continue
                # Once z reaches z0, the winner's third-gap rate is minimal.
                need(RATE[k[0],3,p[3]]>=RATE[k[0],3,t[3]], "gap 3 slope")
                if t==left:
                    ys = [0,cut-1,*knots(k,p,2),*knots(k,t,2)]
                else:
                    need(RATE[k[0],2,p[2]]>=RATE[k[0],2,t[2]], "gap 2 slope")
                    ys = [cut]
                margins.extend(price(k,p,y,z0)-price(k,t,y,z0) for y in ys)
        need(min(margins)>0,"nonunique winner",k)
        data[k] = dict(first_PP23=cut, least_margin_ns=min(margins))
    cuts = [v["first_PP23"] for v in data.values()]
    return dict(gap3_at_least=z0, tables=data, last_common_P1P3=min(cuts)-1,
                first_common_PP23=max(cuts), minimum_shift=max(cuts)-min(cuts)+1)


def summarize(q, mode="overlap", shift=None, starts="P0", mixes=(100,)):
    winners, action, margins, count = set(), [], [], 0
    for k in CASES:
        if mixes==(100,):
            variants = [None]
        elif k[1] != "1":
            continue
        else:
            variants = product(*[[BUILD[k[0]+str(i),h]*u//100 for i in range(1,6) for u in mixes]
                                 for h in "123"])
        for costs in variants:
            rows = rank(k,q,mode,starts,shift=shift,prices=costs)
            value,path = rows[0]
            winners.add(path)
            margins.append(rows[1][0]-value)
            action.append(min(v-value for v,p in rows if p[1]!=path[1]))
            count += 1
    return dict(winners=sorted(winners), margin_ns=min(margins),
                different_action_ns=min(action), count=count)


def price_box(q,target,shift):
    """A continuous independent build-price stress test with integer old reads.

    When the gap has enough batches, the cost of a new build plus service
    is n*v + B*(1-v/u) + e, where 0 <= e <= v*(1-v/u). This bounds all
    rounding errors, including those between observed prices.
    """
    def line(k,p):
        a = BASE[k][p]+40*shift[k[0],p]
        slack = 0
        coefficients = []
        for g,n in enumerate(q,1):
            h = p[g]
            v = RATE[k[0],g,h]
            a += n*v
            coeff = 0
            if h==str(g):
                a -= BUILD[k,h]
                if n:
                    u = RATE[k[0],g,p[g-1]]
                    need(n*u >= bounds[g-1][1] and u>=v, "insufficient demand")
                    coeff = Fraction(u-v,u)
                    slack += coeff*v
                else:
                    coeff = 1
            coefficients.append(coeff)
        return a,coefficients,slack
    leads = []
    for r in "AB":
        k = r+"1"
        bounds = []
        for h in "123":
            sample = [BUILD[r+str(i),h] for i in range(1,6)]
            bounds.append((min(sample)*95//100,(max(sample)*105+99)//100))
        a,b,slack = line(k,target)
        for p in BASE[k]:
            need(len({BASE[j][p]-sum(BUILD[j,h] for h in set(p)&set("123"))
                      for j in CASES if j[0]==r})==1,"base depends on block")
            if p==target:
                continue
            c,d,_ = line(k,p)
            gap = c-a-slack+sum(min((y-x)*lo,(y-x)*hi)
                                for x,y,(lo,hi) in zip(b,d,bounds))
            leads.append((gap//1,p))
    need(min(leads)[0]>0,"price box lost",target)
    return dict(margin_at_least_ns=min(leads)[0],
                action_at_least_ns=min(g for g,p in leads if p[1]!=target[1]))


def paired(q,target):
    with ZipFile(SOURCE) as archive:
        raw = archive.read("paired.csv")
    DIGESTS["paired"] = sha256(raw).hexdigest()
    samples = list(DictReader(StringIO(raw.decode("ascii"))))
    leads = []
    for i in range(1,13):
        rates = {k:v for k,v in RATE.items() if k[1]==1}
        for row in samples:
            if int(row["batch"])==i:
                key = (row["reader"],int(row["gap"]),row["device"])
                rates[key] = 40*int(row["ticks"])
        need(set(rates)==set(RATE),"paired data")
        for k in CASES:
            rows = rank(k,q,rates=rates)
            best,path = rows[0]
            need(path==target and best<rows[1][0],"pair",k,i)
            leads.append(min(v-best for v,p in rows if p[1]!=path[1]))
    return dict(panels=len(leads),min_action_ns=min(leads))


def collect():
    # Compare the elbow shortcut against an exhaustive integer split.
    for n,u,v in product(range(8),range(1,8),range(1,8)):
        for b in range(40):
            amount,m = extra(n,u,v,b,"overlap")
            f = lambda x: max(0,x*u-b)+(n-x)*v
            need(0<=m<=n and f(m)==amount==min(map(f,range(n+1))),"split error")
    tail = rays()
    first = max(item["first"] for item in tail.values())
    lower = exclude_smaller(first-1)
    need(first==51199 and len(lower)==18, "threshold")
    panels = {}
    changed = changes()
    for q,target in TESTS:
        # A paid optional reload can never increase the bill. Without
        # extra batches there is no reason to use it, even on older wiring.
        for k in CASES:
            for p in BASE[k]:
                choices = [score(k,p,q,m)[0] for m in ("staging","reload","overlap")]
                need(choices == sorted(choices), "reload is optional", k,p)
                need(score(k,p,(0,0,0),"reload")[0] == BASE[k][p], "unused reload",k,p)
        control = {}
        for mode in ("overlap","serial","staging","reload"):
            control[mode] = summarize(q,mode)
            control[mode+"_new"] = summarize(q,mode,changed)
        control["P_only"] = summarize(q,starts="P")
        control["new_price_grid"] = summarize(q,shift=changed,mixes=(95,105))
        control["box"] = price_box(q,target,{k:0 for k in changed})
        control["box_new"] = price_box(q,target,changed)
        control["paired"] = paired(q,target)
        for field in ("overlap","overlap_new","P_only","new_price_grid"):
            need(control[field]["winners"]==[target] and control[field]["margin_ns"]>0,field)
        for field in ("serial","serial_new","staging","staging_new","reload","reload_new"):
            predicted = "PPPP" if field.startswith("serial") else ("P12P" if q[1] else "P1P3")
            need(control[field]["winners"]==[predicted], field)
        panels[target] = dict(q=q, tests=control)
    return dict(input_hashes=DIGESTS, gap1=X, first_tail_total=first, rays=tail,
                B5_rectangle=lower, late=far_tail(), tests=panels)


if __name__=="__main__":
    result = collect()
    report = json.dumps(result,sort_keys=True,indent=2)+"\n"
    path = ROOT/"results.json"
    if sys.argv[1:]==["--write"]:
        path.write_text(report)
    else:
        need(len(sys.argv)==1 and path.read_text()==report,"results changed")
    print("Remaining demand threshold",result["first_tail_total"])
    for label,panel in result["tests"].items():
        t = panel["tests"]
        print(label,panel["q"],t["overlap"],t["box_new"])
    print("Minimum shift with at least 368430 in gap three",result["late"]["minimum_shift"])
