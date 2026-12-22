"""Replay the archived 64-launch feasibility check with a bounded long decoder."""
import json
from pathlib import Path
import struct
from zipfile import ZipFile

from . import unequal as u
from .longer.replay import decode
from .longer.study import firmware
from tools.record import require, sha


def main():
    original = json.loads(u.DATA.read_bytes())["cases"]
    result = json.loads(u.OUT.read_bytes())
    boards = json.loads((u.d.HERE/"freeze.json").read_bytes())["boards"]
    require(result["source"]==sha(u.DATA) and result["archive"]==sha(u.ARCH), "inputs")
    require(result["extra"]==list(map(list,u.EXTRA)) and set(result["cases"])==set(u.NEW), "jobs")
    counter = 0
    with ZipFile(u.ARCH) as z:
        fw, _ = firmware(z)
        require(result["binary"]==u.d.digest(fw) and len(fw)==result["size"], "firmware")
        for name in u.NEW:
            inputs = u.d.example(u.d.suite(u.d.EXTRA)[name])
            ref = u.d.reference(inputs)
            require(all(original[name][k]==v for k,v in ref.items()), "different reference")
            records = result["cases"][name]
            totals = {}
            for key,serial,g,h,span in u.d.intervals():
                if key not in u.STEPS:
                    continue
                b = boards[u.d.chip(serial,ref,h)]
                exe = Path("runs/edge-complete" if serial else "runs/edge-v1")/b["path"]
                buf,end = u.d.ram(fw,inputs,g,h,span,1,ref["history"])
                totals[key] = []
                for i,q in enumerate(u.EXTRA):
                    label = f"{name}-{key}-{i}"
                    counts = [1]+[n+1 for n in q]
                    image = buf[:0x47f0]+struct.pack("<4I",*counts)+buf[0x4800:]
                    require(image[:0x7800] in z.read(label+"/state"), "checkpoint")
                    raw = decode(z.read(label+"/encoded"), lambda k:z.read(f"block/{k}"))
                    receipt = json.loads(z.read(label+"/commands"))
                    cmd = receipt["command"]
                    require(receipt["exit"]==0 and not receipt.get("timeout") and
                            receipt["wall_s"]>0 and receipt["stage"]=="sim" and
                            receipt["stdout_sha"]==u.d.digest(raw) and cmd[0]==str(exe) and
                            cmd[3:]==u.d.args(serial,end,g,h,span,1), "receipt")
                    reps = u.Reps(counts[max(g,1):g+span])
                    row = u.d.check(raw.decode(),fw,inputs,ref,serial,g,h,span,reps)
                    require(next(reps.counts,None) is None, "repetition count")
                    totals[key].append(row["ticks"])
                    counter += 1
            require(totals==records["segments"] and sorted(records["paths"])==sorted(u.PATHS),"segments")
            for p in u.PATHS:
                keys = [k for _,k in u.pieces(p)]
                measured = [sum(totals[k][i] for k in keys) for i in range(len(u.EXTRA))]
                prior = sum(original[name]["runs"][k][0]["ticks"] for k in keys)
                rates = [original[name]["slopes"][f"s-{j}-1" if v=="P" else f"w-{j}-{v}-1"]
                         for j,v in enumerate(p) if j]
                for q,t in zip(u.EXTRA,measured,strict=True):
                    require(t-measured[0]==sum(a*b for a,b in zip(q,rates,strict=True)), "different rates")
                require(records["paths"][p]==dict(measured=measured,base_change=measured[0]-prior,
                        increment_errors=[0]*len(u.EXTRA)), "launch arithmetic")
    require(counter==result["launches"]==64,"launch count")
    print(counter,"launches checked, all 24 changes agree.")


if __name__=="__main__":
    main()
