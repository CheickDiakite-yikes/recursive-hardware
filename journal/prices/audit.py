"""Check the compact timing receipts without invoking an FPGA tool."""
from argparse import ArgumentParser
from datetime import datetime
from fractions import Fraction
import json
import math
from pathlib import Path
from statistics import median
from zipfile import ZipFile

from pulse.receipts import digest, write
from tools.record import require, save, sha
from .build import (BASE, DESIGNS, ORIGINAL, PHASES, RIVAL, ROOT, chips,
                    inputs, order, sequence)

TERMINALS = ["wired-27", "wired-69"]
OUTPUTS = [name+ext for name in PHASES for ext in (".out", ".err")]
KEEP = ["done.json", "events.jsonl", "route7.json", "witness.json", *OUTPUTS]
PRIVACY = [b"/Users/", b"/home/", b"/private/var/"]


def bundle(root):
    """Check the complete local file inventory before omitting large products."""
    require(root.parent == ROOT and root.name.isascii() and root.name.replace("-", "").isalnum(),
            "run directory")
    temporary = root/"receipts.partial"
    path = root/"receipts.zip"
    require(not path.exists(), "preserve the existing archive")
    with ZipFile(temporary, "x") as z:
        write(z, "start.json", (root/"start.json").read_bytes())
        for key, name in sequence():
            # No unreported retries in this experiment.
            trial, = (root/key).glob("try*")
            require(trial.name == "try0", "retry requires separate documentation")
            meta = json.loads((trial/"done.json").read_bytes())
            raw = {p.name:sha(p) for p in trial.iterdir() if p.name != "done.json"}
            require(meta["design"] == name and meta["hashes"] == raw, "raw inventory "+key)
            changed = {}
            for filename in KEEP:
                data = (trial/filename).read_bytes()
                clean = data.replace(str(Path.cwd()).encode(), b"$ROOT")
                if clean != data:
                    changed[filename] = digest(clean)
                write(z, key+"/"+filename, clean)
            write(z, key+"/normalized.json", json.dumps(changed,sort_keys=True).encode())
    temporary.replace(path)
    return path


def projection(raw, bit, seed):
    doc = json.loads(raw)
    clock, = doc["fmax"].values()
    counts = {k:v["used"] for k,v in doc["utilization"].items()}
    require(clock["constraint"] == 25 and clock["achieved"] >= 25 and
            all(counts[k] <= cap for k,cap in chips.LOCK["cap"].items()), "cap or clock")
    return dict(seed=seed, bit=digest(bit), bytes=len(bit), mhz=clock["achieved"], **counts)


def read_events(data):
    return [json.loads(line) for line in data.splitlines()]


def charge(ns, times):
    require(type(ns) is int and ns > 0, "generation interval")
    require(all(type(v) in (int,float) and math.isfinite(v) and v>0 for v in times.values()),
            "nonpositive or nonnumeric duration")
    return float(Fraction(ns, 10**9) + sum(Fraction(str(s)) for s in times.values()))


def check_clock(start, events):
    """Check for impossible overlaps given second-resolution UTC start stamps."""
    earliest = datetime.fromisoformat(start).timestamp()
    last = 0
    for e in events:
        stamp = datetime.fromisoformat(e["utc"].replace("Z","+00:00")).timestamp()
        require(last <= stamp and earliest < stamp+1, "timestamp order or overlapping commands")
        earliest = max(earliest,stamp) + e["wall_s"]
        last = stamp


def previous(z, name):
    def read(k):
        return z.read(name+"/"+k)
    meta = json.loads(read("complete.json"))
    events = read_events(read("events.jsonl"))
    require([e["stage"] for e in events[:7]] == PHASES and meta["fit"] and
            all(e["exit"] == 0 and not e.get("timeout") for e in events), name)
    by_name = {e["stage"]:e for e in events}
    prices = []
    for seed, raw in zip((7,19,41),meta["routes"], strict=True):
        bit = read(f"route{seed}.bit")
        data = projection(read(f"route{seed}.json"), bit, seed)
        require(data == raw, "prior route "+name)
        phases = [*PHASES[:5], f"pnr{seed}", f"pack{seed}"]
        price = charge(meta["generate_ns"], {k:by_name[k]["wall_s"] for k in phases})
        prices.append(dict(seed=seed,seconds=price,mhz=data["mhz"],
                           cells=data["TRELLIS_COMB"],bit=data["bit"]))
    return dict(meta=meta, events=events[:7], prices=prices, bit=read("route7.bit"),
                traffic=read("traffic.out").splitlines()[:2])


def check_trial(z, key, name, previous_data):
    prior = previous_data["meta"]
    data = {f:z.read(key+"/"+f) for f in KEEP}
    meta = json.loads(data["done.json"])
    hashes = meta["hashes"]
    normal = json.loads(z.read(key+"/normalized.json"))
    require(set(normal) <= {"proof.out","mutant.out","synth.out","route7.json","pnr7.err"},
            "unexpected path normalization")
    require(meta["design"] == name and set(hashes) == {
        "contract.v","fault.v","extension.v","system.v","events.jsonl","witness.json",
        "traffic.v","traffic.hex","traffic.vvp","net.json","route7.bit","route7.json",
        "route7.config",*OUTPUTS}, key+" file inventory")
    for f,b in data.items():
        require(not any(p in b for p in PRIVACY), key+" local path")
        if f != "done.json":
            require(digest(b) == normal.get(f,hashes[f]) and (f in normal) == (b"$ROOT" in b),
                    key+" digest "+f)
    # These inputs and the actual packed image must agree with the original experiment.
    for k in ("extension.v","system.v","contract.v","fault.v","traffic.v","traffic.hex",
              "witness.json","route7.bit"):
        require(hashes[k] == prior["files"][prior["attempt"]+"/"+k], key+" changed "+k)
    route = projection(data["route7.json"], previous_data["bit"], 7)
    require(route == prior["routes"][0] == meta["route"] and
            b"SAT proof finished - no model found: SUCCESS!" in data["proof.out"] and
            b"SAT proof finished - model found: FAIL!" in data["mutant.out"] and
            json.loads(data["witness.json"])["signal"] and
            data["traffic.out"].splitlines()[:2] == previous_data["traffic"] and
            b"PASS " in data["traffic.out"] and b"WITNESS " in data["traffic.out"] and
            b"Executing JSON backend." in data["synth.out"] and
            b"Program finished normally." in data["pnr7.err"], key+" verification")

    events = read_events(data["events.jsonl"])
    baseline = previous_data["events"]
    old = str(Path(baseline[3]["command"][1]).parent)
    new = Path(events[3]["command"][1]).parent
    require(new.name == "try0" and new.parent.name == key and new.parents[2] == ROOT,
            "trial directory")
    for e,ref in zip(events, baseline, strict=True):
        require(e["stage"] == ref["stage"] and e["timeout_s"] == ref["timeout_s"] and
                e["command"] == [v.replace(old,str(new)) for v in ref["command"]] and
                e["stdout_sha"] == hashes[e["stage"]+".out"] and type(e["exit"]) is int and
                e["exit"] == 0 and type(e["wall_s"]) in (int,float) and
                not e.get("timeout") and 0 < e["wall_s"] <= e["timeout_s"]+1 and
                e["peak_rss_bytes"] > 0, key+" command "+e["stage"])
    steps = {e["stage"]:e["wall_s"] for e in events}
    total = charge(meta["generate_ns"], steps)
    require(0 < total <= meta["elapsed_ns"]/1e9 and 0 < meta["bytes_on_disk"] < 50*2**20,
            "resource envelope")
    info = {k:route[k] for k in ["bit","bytes","mhz",*chips.LOCK["cap"]]}
    info.update(generate_ns=meta["generate_ns"], stages_s=steps,
                elapsed_s=meta["elapsed_ns"]/1e9, bytes_on_disk=meta["bytes_on_disk"],
                max_child_bytes=max(e["peak_rss_bytes"] for e in events))
    return total, info, events


def audit(path):
    with ZipFile(ORIGINAL) as w, ZipFile(RIVAL) as s:
        archive = {n:previous(s if n=="serial" else w, n) for n in DESIGNS+TERMINALS}
    with ZipFile(path) as z:
        names = ["start.json"]+[k+"/"+f for k,_ in sequence() for f in KEEP+["normalized.json"]]
        require(z.namelist() == names, "archive layout or incomplete series")
        start = json.loads(z.read("start.json"))
        env = start["environment"]
        require(env["sources"] == inputs() and env["order"] == order() and
                set(env["tools"]) == {"yosys","nextpnr-ecp5","ecppack","iverilog","vvp"} and
                all(v["version"] and len(v["wrapper_sha"])==64 for v in env["tools"].values()),
                "plan, tools or sources changed")
        passes = [{"pass":i, "order":block, "seconds":{}, "boards":{}}
                  for i,block in enumerate(order(),1)]
        commands = []
        for idx,(key,name) in enumerate(sequence()):
            price,info,events = check_trial(z,key,name,archive[name])
            commands.extend(events)
            if idx == 0:
                pilot = dict(design=name, seconds=price, board=info)
                continue
            block = passes[(idx-1)//len(DESIGNS)]
            block["boards"][name] = info
            block["seconds"][name] = price
    check_clock(start["started"], commands)
    spread = {}
    for name in DESIGNS:
        sample = [b["seconds"][name] for b in passes]
        spread[name] = dict(min=min(sample), median=median(sample), max=max(sample))
    return dict(seed=7, passes=passes, spread_s=spread, excluded_pilot=pilot,
                terminal_s={n:archive[n]["prices"][0]["seconds"] for n in TERMINALS},
                archived_routes={n:v["prices"] for n,v in archive.items()},
                receipts_sha256=sha(path), plan_sha256=env["sources"][str(BASE/"PLAN.md")])


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", metavar="TAG", help="package a completed fresh build")
    args = parser.parse_args()
    if args.bundle:
        destination = ROOT/args.bundle
        result = audit(bundle(destination))
        save(destination/"results.json", result)
    else:
        result = audit(BASE/"receipts.zip")
        require(result == json.loads((BASE/"results.json").read_bytes()), "price table changed")
    print("Five interleaved passes, excluding one pilot. All 41 images match seed 7.")
    for name, values in result["spread_s"].items():
        print(name, *(f"{k}={v:.6f}s" for k,v in values.items()))


if __name__ == "__main__":
    main()
