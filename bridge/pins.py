"""Test common address-bit permutations, modulo bijective byte relabeling."""
from functools import lru_cache
from itertools import permutations
import json
from pathlib import Path
import signal
import sys

from .check import certify
from .longer import larger, stop
from .maps import HERE, designs, dump


def order(a,b):
    return tuple(i for i in range(5) if i not in (a,b)) + (a,b)


@lru_cache(None)
def table(p):
    return [sum(((j>>i)&1)<<bit for i,bit in enumerate(p)) for j in range(32)]


@lru_cache(50000)
def permute(w,p):
    v = int.from_bytes(w,"little")
    return sum(((v>>a)&1)<<j for j,a in enumerate(table(p))).to_bytes(4,"little")


def assess(block):
    try:
        signal.alarm(30)
        status, trace = larger(block)
        if status == "barrier":
            return dict(check=certify(block, trace), path=trace)
        return status
    except TimeoutError:
        return "unresolved"
    finally:
        signal.alarm(0)


def main(root):
    root.mkdir(parents=True,exist_ok=True)
    signal.signal(signal.SIGALRM,stop)
    full = {n:[w for width,w in c] for n,c in designs()}
    rows = json.loads((HERE/"certificates.json").read_bytes())
    cases = [(r["design"],r["length"],r["block"]) for r in rows]
    if len(set(cases)) != len(cases):
        raise ValueError("overlap")
    results = {}
    for a,b in permutations(range(5),2):
        p = order(a,b)
        key = "".join(map(str,p))
        check = root / (key+".json")
        if not check.exists():
            def test(n,k,i):
                return assess([permute(w,p) for w in full[n][k*i:k*(i+1)]])
            record = {"cases":[test(*case) for case in cases],"others":[]}
            if not any(isinstance(r,dict) for r in record["cases"]):
                for n,seq in full.items():
                    for k in (32,64,128):
                        for i in range(len(seq)//k):
                            if (n,k,i) not in cases:
                                status = test(n,k,i)
                                record["others"].append([n,k,i,status])
                                if isinstance(status,dict):
                                    break
                        else:
                            continue
                        break
                    else:
                        continue
                    break
            dump(check,record)
        record = json.loads(check.read_bytes())
        results[key] = record
        print(key,sum(isinstance(r,dict) for r in record["cases"]),len(record["others"]),flush=True)
    counts = [sum(isinstance(r["cases"][i],dict) for r in results.values())
              for i in range(len(cases))]
    dump(root/"pins.json",dict(cases=cases, counts=counts, orders=results))


if __name__=="__main__":
    main(Path(sys.argv[1]))
