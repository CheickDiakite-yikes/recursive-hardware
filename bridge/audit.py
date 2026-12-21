"""Fail closed on changed numbers in the illustrated note. Offline, no solver calls."""
from collections import Counter
from math import comb
import json
import zlib
from tools.record import require, sha
from .maps import HERE, digest, designs
from .verify import load
from .frames import records
from .demo import payload


def checked(name):
    raw=zlib.decompress((HERE/(name+".zlib")).read_bytes())
    return digest(raw),json.loads(raw)


def audit():
    require(sum(len(c) for _,c in designs())==134927,"mapping")
    h,allrows=checked("blocks")
    require(h==load("counts")["rows_sha256"] and len(allrows)==27949,"blocks")
    rows=[r for r in allrows if r[1]=="primary"]
    require(Counter(r[8] or 0 for r in rows)=={0:7078,1:1080,2:229,3:37,4:1}
            and not any(r[9] for r in allrows[1:]), "primary")
    require(sum(r[3]<=2 for r in rows)==6286 and all(r[3]>2 or (r[8] or 0)<=2 for r in rows),
            "support")
    require(sum(bool(r[10]) and (r[8] or 0)>1 for r in rows)==257,"ties")
    paths=checked("paths")[1]
    require(sum(r[2]==16 and r[4]=="monotone" for r in paths)==1347 and
            not any(r[4]=="unresolved" for r in paths),"paths")
    certs=load("certificates")
    for v,counts in [("primary",[11,6,5]),("reverse",[6,8,3])]:
        for k,m,b in zip([32,64,128],[4208,2100,1046],counts,strict=True):
            require(sum(r[1]==v and r[2]==k for r in paths)==m and
                    sum(r["variant"]==v and r["length"]==k for r in certs)==b,"scale")
    require(Counter(r["peak"]-r["start"] for r in certs)=={1:26,2:7,3:6} and
            len({(r["design"],r["length"],r["block"]) for r in certs})==39,"barriers")
    require(certs[0]["minimum_by_distance"]==[62,62,60,60,64] and
            certs[0]["dictionaries"]==comb(31,4) and certs[0]["support"]==2,"bar")
    d=payload()
    require(d["reachable"]==[[7,62]]*3+[[91,60]] and
            [[t[0] for t in p] for p in d["tours"]]==[[62,65,60],[62,50,55,60]],"demo")
    verify=load("verification")
    require(verify["pins"]=={"32":20,"64":19,"128":20} and
            verify["negative"]==dict(optimal=1782,single_after_private_ties=318),"addresses")
    require(verify["six"]["minimum"]==[158,159,160,161,158,159,156] and
            load("math")["six"]["boxes"]==comb(90,6)==622614630,"six")
    hard=load("hardened")
    require((hard["walk"]["trace"]-3**256)*25**256<71**256 and
            hard["graphs"][-1]["single"]["start"]==1791999 and
            hard["graphs"][-1]["proportional"]["goal"]==1791040,"large graph")
    stages=load("solver")
    require(len(stages)==1676 and all(r[-1]=="unsat" for r in stages),"solver")
    for n,m,total in [(5,173,10428),(6,665,203770)]:
        for prog in ("z3","cvc5"):
            group=[r for r in stages if r[0]==n and r[3]==prog]
            require([r[1] for r in group]==list(range(m)) and sum(r[2] for r in group)==total,"classes")
    store=load("storage")
    h,ledger=checked("storage")
    require(h==store["ledger_sha256"] and len(ledger)==84160,"ordered payloads")
    h,inst=checked("install")
    require(h==load("install")["sha256"] and len(inst)==18233 and
            sum(len(t)==6 for i,t in inst)==202,"installation")
    require(min(store["fixed"].values())==384258 and
            [store[k] for k in ["choose","avoid","best_per_design"]]==[383787,383805,382223],"bytes")
    c=load("counts")["totals"]["primary"]
    require([c[k+"_bytes"] for k in ("raw","native","zlib")]==[539708,285319,74015],"controls")
    rivals=load("rivals")
    require(sum(r[7]<r[4] for r in rivals["barriers"])==37 and
            rivals["totals"]==dict(bytes=381759,fixed_charged=382233,fixed_free=382223),"rivals")
    output,summary=records()
    readers=load("readers")
    require(readers["cases"]==summary and summary[0][-1]==[695,623,668,677],"packed path")
    for name,entries in output.items():
        raw="".join(f"{bits} {hexdata}\n" for bits,hexdata in entries).encode()
        p=readers["plans"][name]
        require(digest(raw)==p["sha256"] and len(entries)==p["frames"] and
                sum(len(b) for b,h in entries)==p["bits"] and
                sum(len(h)//8 for b,h in entries)==p["words"],"frame stream")
    require([sum(readers["plans"][n][k] for k in ("bits","frames"))
            for n in ("staged","direct")]==[192054,61527],"ticks")
    live=load("live")
    require(live["words"]==134656 and sum(v["raw_tail"] for n,v in load("cec").items()
            if n!="bar-fault")==271 and
            Counter(v["verdict"] for v in load("cec").values())=={"pass":19,"different":1,"local":1},"network checks")
    for data,top,cpp,settings,folder in [
        (readers,"stager.v","framed.cpp",{"four":("base",288,115),"five":("extended",306,116)},"readers"),
        (live,"decoder.v","readback.cpp",{"fixed":("fixed",295,118),"select":("select",326,120)},"")]:
        require(data["rtl"]==sha(HERE/top) and data["harness"]==sha(HERE/cpp),"RTL")
        for name,(key,cells,ff) in settings.items():
            for row,seed in zip(data[name],[7,19,41],strict=True):
                r=json.loads((HERE/"receipts"/folder/f"{key}{seed}.json").read_bytes())
                timing,=r["fmax"].values()
                require(row["seed"]==seed and timing["achieved"]==row["mhz"]>=25 and
                        r["utilization"]["TRELLIS_COMB"]["used"]==row["TRELLIS_COMB"]==cells and
                        r["utilization"]["TRELLIS_FF"]["used"]==row["TRELLIS_FF"]==ff,"route")
    return d


if __name__=="__main__":
    audit()
    print("Checked the principal tables, data digests, frame accounting and 12 route reports.")
