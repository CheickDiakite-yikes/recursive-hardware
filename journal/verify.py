"""Check manuscript figures, passages and estimates against the saved evidence."""
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
import re
from statistics import median
from subprocess import check_output
import xml.etree.ElementTree as ET

from tools.record import require
from .compare import HERE, NEW, OUT, DATA, PRICES, early

PDF = Path("output/pdf/when.pdf")


def read(path):
    return json.loads(path.read_bytes())


def data():
    source = read(DATA)
    prices = read(PRICES)["passes"]
    study = read(OUT)["cases"]
    text = {}
    def expect(page, *values):
        text.setdefault(page, set()).update(map(str, values))

    require(source["firmware_bytes"]==10541 and len(prices)==5, "build identity")
    require(all(len(x["seconds"])==8 for x in prices), "build count")
    expect(1, "66,662", "40 builds", "34 schedules", "100,000")
    expect(3, "10,541", "8,193", "2,400", "650", "25 MHz", "No physical board ran.")
    require(sum(len(v) for d in source["cases"].values() for k,v in d["runs"].items()
                if k!="serial")==390, "launch count")
    require(all(row==[66662]*3 for row in read(HERE/"decision.json")["savings"].values()), "paired gains")
    accuracy = read(Path("flagship/handwriting.json"))
    require(not accuracy["pulse2_gate"], "quality verdict")
    for case, group in [("optical","test"), ("optical","validation"), ("semeion","test")]:
        a = accuracy[case]["pulse2"][group]
        expect(2, *(f'{a[k]:,}' for k in ("before","after","n")))
    cases = [study[k]["scenarios"] for k in NEW]
    for s in cases:
        require(all(b["winner"]==["0000"] for b in s["cold"]), "wrong cold winner")
        require(all(b["winner"]==["PPPP"] for b in s["ready"]), "wrong warm winner")
        for p in ("0000","0123","PPPP"):
            expect(4, f'{median(b["costs"][p]["total_s"] for b in s["cold"]):.2f}')
        expect(4, f'{s["cold"][0]["final_s"]:.2f}')
        for b in s["cold"]:
            gap = min(d["builds_s"] for p,d in b["costs"].items() if early(p))-b["costs"]["0000"]["total_s"]
            require(gap>=5.94, "generous zero-cost comparison")
        thresholds = [x["first_early"]["uniform"] for x in s["cold"]]
        expect(5, f'{min(thresholds):,}', f'{max(thresholds):,}')
    bill = cases[0]["cold"][0]["costs"]
    for p in ("PPPP","0123"):
        expect(4, f'{sum(study[NEW[0]]["plans"][p]["ticks"].values()):,}')
    for p in ("0000","PPPP","0022","0123"):
        for i,t in enumerate(study[NEW[0]]["plans"][p]["extra"]):
            expect(5, f"{t:,}")
    for p in ("0022","PPPP","0003"):
        for i in [1,2]:
            expect(5, f'{bill[p]["total_s"]+.1*bill[p]["extra_us"][i]:.2f}')
    cert = read(HERE/"intervals.json")["common"]
    expect(6, f'{cert["first"]:,}', f'{cert["last"]:,}', cert["waiting"]["margins_ns"][-1])
    expect(6, *(f'{q:,}' for q in cert["waiting"]["points"][-1]))
    expect(6, f'{cert["inequalities"][-1]["cap_ns"]:,}')
    decisions = read(HERE/"decision.json")["cases"]
    joined = []
    for k in NEW:
        joined.extend(sum(decisions[k]["matched"], []))
        for name, result in decisions[k]["sensitivity"].items():
            require(result=={("PPPP PPPP" if name in ("initial","ready") else "0022 PPPP"):5},
                    "timing sensitivity")
    require(len(joined)==120, "paired substitutions")
    for g in ("second","third"):
        expect(7, f'{min(q[g]["gap_ns"] for q in joined)/1e9:.3f}')
    a = decisions[NEW[0]]["original"][4]
    expect(7, *(f'{a[g]["regret_ns"]/1e9:.3f}' for g in ("second","third")),
           f'{float(Fraction(a["regret_ns"]))/1e9:.3f}', "180", "179")
    concurrent = read(HERE/"overlap.json")["cases"]
    for g, wins in [("2", {"0022":9,"PP2P":1}), ("3", {"PPP3":10})]:
        require(Counter(r["winner"] for c in concurrent.values() for r in c[g])==wins, "overlap effect")
    sample = concurrent[NEW[0]]["3"][0]["paths"]
    expect(8, f'{sample["PPP3"]["before"]:,}', f'{sample["PPP3"]["cost_ns"]/1e9:.2f}',
           f'{(sample["PPPP"]["cost_ns"]-sample["PPP3"]["cost_ns"])/1e9:.2f}')
    robust = read(HERE/"robust.json")
    expect(5, *(f'{robust["cold_longer"][k]:,}' for k in ("first","last")))
    for _,low,high in robust["examples"]:
        expect(9, f"{low:,}", f"{high:,}")
    require(min(sum(robust["lower_bounds_ns"], []))>30_000_000, "overlap proof")
    mechanisms = read(HERE/"mechanism.json")
    for label,entry in mechanisms["builds"].items():
        for key in ["low","median","high"]:
            expect(8,f'{entry[key]:.2f}')
        if label in ("wired-06","wired-07","wired-09","wired-29"):
            expect(8,f'{entry["synth_median"]:.2f}')
    require(mechanisms["controls"]["overlap_both_low"]["winners"]==["PP2P","PPP3"] and
            mechanisms["controls"]["overlap_both_high"]["winners"]==["PPPP","PPPP"],"equal build control")
    future = read(HERE/"lookahead/results.json")["tests"]
    for p in ("PP2P","P1P3"):
        t = future[p]["tests"]
        require(t["overlap"]["winners"]==[p] and t["serial"]["winners"]==["PPPP"] and
                t["reload"]["winners"][0][1]=='1', "wrong control")
        expect(10, p, f'{t["overlap"]["different_action_ns"]//10**7/100:.2f}',
               f'{min(v["first_action_ns"] for v in mechanisms["stress"][p])//10**7/100:.2f}')
    fork = read(HERE/"deadline/results.json")["cases"]
    for k,(total,first,last) in zip(("optical","semeion","zero"),
                                    [(70797,289124,359920),(164024,293008,535267),(0,0,0)],strict=True):
        d = fork[k]
        require(d["counts"]["different"]==total and not d["counts"]["bypass_only"], "deadline counts")
        if total:
            require(d["packed_P_emission"]<first, "strong comparator")
            expect(11, f'{d["packed_P_emission"]:,}', f'{first:,}', f'{last:,}', f'{d["counts"]["enabled_only"]:,}')
    for arm, k, score in [("enabled",1,89),("bypass",0,87)]:
        last = [t for t in fork["optical"]["methods"][arm]["scores"] if t["ticks"]<=300000][-1]
        require((last["incumbent"],last["best"])==(k,score), "chosen deadline")
    expect(11, "300,000", "286,470", "89", "87")
    expect(12, "390", "288", read(HERE/"unequal.json")["launches"], read(HERE/"longer/results.json")["launches"])
    expect(13, "Codex", "Gemini")
    return text


def inspect_pdf(path, checks):
    raw = check_output(["pdftotext","-bbox",str(path),"-"])
    root = ET.fromstring(raw)
    pages = root.findall(".//{*}page")
    require(len(pages)==13 and b'content="Anonymous"' in raw, "pagination or byline")
    for page in pages:
        for word in page.findall("{*}word"):
            a,b,c,d = (float(word.get(k)) for k in ("xMin","xMax","yMin","yMax"))
            require(48<=a<b<=564 and 64<=c<d<=730, (a,b,c,d,word.text))
    parts = check_output(["pdftotext",str(path),"-"]).decode().split("\f")
    require(len(parts)==14 and not parts[-1].strip(), "PDF text")
    for i,values in checks.items():
        page = " ".join(parts[i-1].split())
        for v in values:
            require(v in page, ("stale value",i,v))
    alltext = " ".join(parts)
    urls = re.findall(r'https://doi.org/\S+',check_output(["pdfinfo","-url",str(path)]).decode())
    require(len(set(urls))==13 and all(url in alltext for url in urls), "DOI annotations")
    require(all("Figure "+str(i) in alltext for i in range(1,9)), "figures")
    print(len(pages), "pages,", sum(map(len,checks.values())), "passage checks, 13 DOI annotations.")


if __name__=="__main__":
    inspect_pdf(PDF, data())
