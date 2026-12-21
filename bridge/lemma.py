"""Challenge the inequalities in the hand proof directly with real-valued credits."""
from itertools import combinations
from pathlib import Path
import subprocess
import sys
from .maps import digest,dump
from tools.record import require


def question(r,case):
    lines=["(set-logic QF_LRA)"]
    def emit(term):
        lines.append("(assert "+term+")")
    def total(terms):
        return "(+ "+" ".join(terms)+")"
    def real(name):
        lines.append("(declare-const "+name+" Real)")
        emit("(>= "+name+" 0)")
        return name
    b=[real(f"b{i}") for i in range(r)]
    d=real("d")
    e=real("e")
    emit("(<= d e)")
    emit(f"(>= {total(b)} (+ d (* {r-1} e)))")
    c=[real(f"c{i}") for i in range(r)]
    u=[real(f"u{i}") for i in range(r)]
    emit(f"(<= {total(c)} (* 2 d))")
    emit(f"(<= {total(u)} (* 2 e))")
    # Only the second row needs sparsity in this argument.
    for i,j,k in combinations(range(r),3):
        emit(f"(or (= u{i} 0) (= u{j} 0) (= u{k} 0))")
    a=f"(+ d {total(c)})"
    z=[f"(+ b{i} c{i})" for i in range(r)]
    if case=="false_factor":
        emit(f"(< {total(z)} (* 2 {a}))")
    elif case=="bound":
        emit(f"(< (* 3 {total(z)}) (* {5 if r==3 else 6} {a}))")
    else:
        # Deny each way to meet the first test with a compatible final arrival.
        for i,j in combinations(range(r),2):
            fail=f"(< (+ {z[i]} {z[j]}) {a})"
            if r==3:
                emit(fail)
            else:
                for k in set(range(r))-{i,j}:
                    emit(f"(or {fail} (> (+ {z[k]} u{k} d e) {total(b)}))")
    return "\n".join(lines+["(check-sat)",""])


def run(dest):
    records=[]
    for r,case in [(3,"false_factor"),(3,"bound"),(4,"bound"),(3,"schedule"),(4,"schedule")]:
        query=question(r,case)
        for cmd in [["z3","-in"],["cvc5","--lang=smt2"]]:
            verdict=subprocess.check_output(cmd,input=query,text=True,timeout=15).strip()
            require(verdict==("sat" if case=="false_factor" else "unsat"),"lemma")
            records.append([r,case,cmd[0],digest(query.encode()),verdict])
    dump(dest,records)
    print("Both solvers detect the incorrect factor and validate the corrected inequalities.")


if __name__=="__main__":
    run(Path(sys.argv[1]))
