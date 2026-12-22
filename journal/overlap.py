"""Post-hoc sensitivity. Keep reading while a new circuit is being made.

The host can make the next file while the old target serves extra requests
at its measured rate for the newly chosen rules. File production begins
at the gap. Only extra batches may move to the old device. The target
must still switch and perform its basic batch and next search on the new
circuit. No prefetch across gaps. No extra fee for coordinating or starting
the old reader in this optimistic alternative. Transfer and load still
block the target. We count startup as before. The two jobs have one burst.
"""
from tools.record import require,sha,save
from .compare import NEW,OUT,HERE,DATA,PRICES
from .volume import charges
import json
import sys

DEST = HERE/'overlap.json'
COUNT = 100000


def hide(build,old,new,n):
    require(build>=0 and min(old,new)>0 and n>=0,'negative charge')
    # On either side of m*old=build elapsed time is affine in the split.
    cuts = {0,n,min(n,build//old),min(n,build//old+1)}
    elapsed,m = min((max(build,m*old)+(n-m)*new,m) for m in cuts)
    return build+n*new-elapsed,m


def evaluate(case,row,rates,prices,g,n):
    bills = charges(row)
    name = lambda j:'serial' if j=='P' else f'wired-{case[int(j)]:02x}'
    values = {}
    for p,(a,b) in bills.items():
        old,new = p[g-1],p[g]
        price = 0 if new in p[:g] else round(1e9*prices[name(new)])
        rate = 40*rates[f's-{g}-1' if old=='P' else f'w-{g}-{old}-1']
        saved,m = hide(price,rate,b[g-1],n)
        require((not saved and not m) or (price>0 and old!=new),'bad overlap')
        values[p] = dict(cost_ns=a+n*b[g-1]-saved,saving_ns=saved,before=m)
    ranked = sorted(values,key=lambda p:values[p]['cost_ns'])
    w,r = ranked[:2]
    gap = values[r]['cost_ns']-values[w]['cost_ns']
    require(gap>0,'tie needs reporting')
    return dict(winner=w,runner=r,margin_ns=gap,paths=values)


def collect():
    docs = [OUT,DATA,PRICES]
    prev,device,measure = [json.loads(f.read_bytes()) for f in docs]
    out = {}
    for case in NEW:
        base = device['cases'][case]
        rows = prev['cases'][case]['scenarios']['cold']
        out[case] = {str(g):[evaluate(base['history'],r,base['slopes'],b['seconds'],g,COUNT)
                             for r,b in zip(rows,measure['passes'],strict=True)]
                     for g in (2,3)}
    return dict(hashes={str(f):sha(f) for f in docs},cases=out)


if __name__=='__main__':
    s = collect()
    if sys.argv[1:]==['--write']:
        save(DEST,s)
    else:
        require(len(sys.argv)==1 and json.loads(DEST.read_bytes())==s,'overlap mismatch')
    for case,data in s['cases'].items():
        for g,rows in data.items():
            print(case,g,[(r['winner'],round(r['margin_ns']/1e9,3),r['paths'][r['winner']]['before']) for r in rows])
