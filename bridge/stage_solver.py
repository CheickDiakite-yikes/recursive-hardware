"""Check the staging lemma beyond the hand proof, using two exact linear encodings."""
from collections import Counter
from itertools import combinations as choose, combinations_with_replacement as multi, permutations
from math import comb
from pathlib import Path
import json
import subprocess
import sys
import time

from .maps import digest, dump
from tools.record import require


def orbits(n):
    # Each row places two unit charges, possibly at the same column.
    # Two distinct columns can occur together in only the two possible orders.
    kinds = list(multi(range(n), 2))
    seen = set()
    for edges in multi(kinds, n):
        if edges in seen or any(a != b and k > 2 for (a,b), k in Counter(edges).items()):
            continue
        orbit = {tuple(sorted(tuple(sorted((p[i], p[j]))) for i,j in edges))
                 for p in permutations(range(n))}
        require(not (seen & orbit), "orbit overlap")
        seen.update(orbit)
        yield edges, len(orbit)
    # Coefficient of x^n in (1+x+x^2)^C(n,2) / (1-x)^n.
    expected = sum(comb(comb(n,2),two) * comb(comb(n,2)-two,one) *
                   comb(n-1+n-2*two-one,n-1)
                   for two in range(n//2+1) for one in range(n-2*two+1))
    require(len(seen) == expected, "orbit gap")


def formula(edges, backward):
    """The first encoding propagates reachable prefixes, the second viable suffixes."""
    n = len(edges)
    indices = range(n)
    b, d = [[f"{letter}{i}" for i in indices] for letter in "bd"]
    def add(xs):
        return "(+ 0 " + " ".join(xs) + ")"
    yield "(set-logic QF_LRA)"
    for x in b+d:
        yield f"(declare-const {x} Real)"
        yield f"(assert (>= {x} 0))"
    yield f"(assert (>= {add(b)} {add(d)}))"
    prev = {}
    levels = range(n-2, 0, -1) if backward else range(1, n-1)
    for t in levels:
        now = {}
        for rows in choose(indices,t):
            for cols in choose(indices,t+1):
                v = f"v{t}_{len(now)}"
                yield f"(declare-const {v} Bool)"
                R, S = frozenset(rows), frozenset(cols)
                if backward:
                    # Start with the whole loss at each old word and credit present stamps.
                    due = add(f"(* 3 {d[i]})" for i in R)
                    have = add([b[j] for j in S]+[d[i] for i in R for j in edges[i] if j in S])
                    links = [prev[R|{i},S|{j}] for i in indices if i not in R
                             for j in indices if j not in S] if prev else []
                else:
                    # Charge one unavoidable unit and one per missing occurrence.
                    due = add(f"(* {1+sum(j not in S for j in edges[i])} {d[i]})" for i in R)
                    have = add(b[j] for j in S)
                    links = [p for (r,s),p in prev.items() if r <= R and s <= S]
                adjacent = "(or " + " ".join(links) + ")" if links else "true"
                op = "=" if backward else "=>"
                yield f"(assert ({op} (and (>= {have} {due}) {adjacent}) {v}))"
                now[R,S] = v
        require(len(now) == comb(n,t)*comb(n,t+1), "layer size")
        prev = now
    yield "(assert (not (or " + " ".join(prev.values()) + ")))"
    yield "(check-sat)"


def run(root):
    root.mkdir(exist_ok=True,parents=True)
    # Five distinct old words cannot all concatenate the same two pairs.
    # Deliberately lift this restriction. Both encodings must find an obstruction.
    for back,cmd in enumerate((["z3","-in"],["cvc5","--lang=smt2"])):
        case = "\n".join(formula(((0,1),)*5,back))+"\n"
        verdict = subprocess.check_output(cmd,input=case,text=True,timeout=30)
        require(verdict.strip()=="sat","missing relaxed obstruction")
    stages = []
    for n in (5,6):
        for i,(pattern,count) in enumerate(orbits(n)):
            for back,prog in enumerate(["z3","cvc5"]):
                path = root/f"{n}-{i:03}-{prog}.json"
                smt = "\n".join(formula(pattern,back))+"\n"
                h = digest(smt.encode())
                if not path.exists():
                    command = ["cvc5","--lang=smt2"] if back else ["z3","-in"]
                    start = time.monotonic()
                    p = subprocess.run(command,input=smt,text=True,capture_output=True,timeout=60)
                    dump(path,dict(command=command,sha256=h,exit=p.returncode,
                                   out=p.stdout.strip(),err=p.stderr,wall_s=time.monotonic()-start))
                rec = json.loads(path.read_bytes())
                require(rec["sha256"]==h and rec["exit"]==0 and rec["out"]=="unsat",str(path))
                stages.append([n,i,count,prog,h,rec["out"]])
            if i%50==0:
                print(n,i,flush=True)
    dump(root/"solver.json",stages)


if __name__=="__main__":
    run(Path(sys.argv[1]))
