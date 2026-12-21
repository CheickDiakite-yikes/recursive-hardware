"""After inspecting the pooled result, ask the stronger question separately per size."""
from itertools import permutations
from pathlib import Path
import signal
import sys
import json
import zlib

from .maps import designs, dump, atomic
from .pins import order, permute, assess, stop


def main(root):
    signal.signal(signal.SIGALRM,stop)
    full = {n:[w for _,w in c] for n,c in designs()}
    prior = json.loads((root/"pins.json").read_bytes())
    out, scans = {}, {}
    for a,b in permutations(range(5),2):
        p = order(a,b)
        key = "".join(map(str,p))
        file = root/("size-"+key+".json")
        if not file.exists():
            rec = prior["orders"][key]
            known = {tuple(c):s for c,s in zip(prior["cases"],rec["cases"])}
            known.update({(n,k,i):s for n,k,i,s in rec["others"]})
            evidence, search = {}, []
            for k in (32,64,128):
                matches = [(n,i,s) for (n,size,i),s in known.items() if k==size and isinstance(s,dict)]
                if matches:
                    evidence[k] = matches[0]
                    continue
                screening = [(n,i) for n,seq in full.items() for i in range(len(seq)//k)]
                for n,i in screening:
                    s = known.get((n,k,i))
                    if s is None:
                        s = assess([permute(w,p) for w in full[n][k*i:k*(i+1)]])
                    if s=="unresolved":
                        raise ValueError((p,n,k,i))
                    search.append([n,k,i,s])
                    if isinstance(s,dict):
                        evidence[k] = (n,i,s)
                        break
                else:
                    evidence[k] = None
            dump(file,[evidence,search])
        out[key], scans[key] = json.loads(file.read_bytes())
        print(key,[k for k,t in out[key].items() if t is None],flush=True)
    dump(root/"cover.json",out)
    atomic(root/"scans.zlib",zlib.compress(json.dumps([prior,scans],separators=(",",":")).encode(),9))


if __name__=="__main__":
    main(Path(sys.argv[1]))
