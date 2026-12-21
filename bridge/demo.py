"""Generate the self-contained, evidence-backed one-slot demonstration."""
import json
from itertools import combinations
from collections import Counter, defaultdict
from .maps import HERE, designs, atomic
from .check import candidates, cost_fn, initial
from .verify import load


def payload():
    seq=dict(designs())["bar"]
    words=[w for _,w in seq[416:448]]
    goal=load("cover")["01234"]["32"]
    assert goal[:2]==["bar",13]
    main=goal[2]["path"]
    scratch=next(v for n,mode,k,i,v in load("verification")["staging"]
                 if (n,mode,k,i)==("bar","primary",32,13))
    price=cost_fn(words)
    for tour in [main,scratch]:
        assert all(price(frozenset(map(bytes.fromhex,row)))==v for v,row in tour)
    states={frozenset(d):price(frozenset(d)) for d in combinations(candidates(words),4)}
    assert len(states)==31465 and min(states.values())==60
    results=[]
    for ceiling in range(62,66):
        faces=defaultdict(list)
        for ds,value in states.items():
            if value<=ceiling:
                for w in ds:
                    faces[ds-{w}].append(ds)
        reached={initial(words)}
        queue=list(reached)
        while queue:
            ds=queue.pop()
            for w in ds:
                for nxt in faces.pop(ds-{w},[]):
                    if nxt not in reached:
                        queue.append(nxt)
                        reached.add(nxt)
        results.append([len(reached),min(states[d] for d in reached)])
    assert results[2]==[7,62] and results[3][1]==60
    return dict(tours=[main,scratch],reachable=results,words=[
        [w.hex(),n] for w,n in Counter(words).most_common()])


if __name__=="__main__":
    data=payload()
    page=(HERE/"demo.in.html").read_text().replace("/*DATA*/",json.dumps(data))
    atomic(HERE/"one-slot.html",page.encode())
    print("Four-slot reachable states and best cost for limits 62 through 65",data["reachable"])
