"""One serial, resumable set of Pulse II rebuilds. Run from the project root."""
from argparse import ArgumentParser
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import random
import shutil
import subprocess
from time import monotonic_ns
from zipfile import ZipFile

from edgepulse import chips, hardware, serial
from edgepulse.serial_build import SOURCES
from rewire.device import system
from rewire.fabric import route
from tools.record import Run, require, save, sha

BASE = Path("journal/prices")
ROOT = Path("runs/journal/prices")
PLAN = "f8e9ac26cd593e0502dce3ed01f4998ba5c2d665237947a1e86b2a27e498ea24"
ORIGINAL = Path("edgepulse/evidence.zip")
RIVAL = Path("edgepulse/serial.zip")
DESIGNS = ["wired-"+m for m in ("00", "04", "06", "07", "01", "09", "29")] + ["serial"]
PHASES = ["proof", "mutant", "traffic-build", "traffic", "synth", "pnr7", "pack7"]


def order():
    gen = random.Random(224711)
    passes = [DESIGNS.copy() for _ in range(5)]
    for block in passes:
        gen.shuffle(block)
    return passes


def sequence():
    yield "pilot", "wired-00"
    for i, block in enumerate(order(), 1):
        for j, name in enumerate(block, 1):
            yield f"p{i}-{j}-{name}", name


def inputs():
    chips.guard()
    require(sha(BASE/"PLAN.md") == PLAN, "prospective plan changed")
    return {str(p):sha(p) for p in [*SOURCES, ORIGINAL, RIVAL, BASE/"PLAN.md", BASE/"build.py"]}


def environment():
    versions = {}
    for tool, flag in [("yosys","-V"), ("nextpnr-ecp5","--version"),
                       ("ecppack","--version"), ("iverilog","-V"), ("vvp","-V")]:
        text = subprocess.check_output([tool, flag], stderr=subprocess.STDOUT, timeout=10)
        versions[tool] = dict(version=text.decode().splitlines()[0], wrapper_sha=sha(shutil.which(tool)))
    return dict(tools=versions, python=platform.python_version(), system=platform.system(),
                machine=platform.machine(), macOS=platform.mac_ver()[0], kernel=platform.release(),
                logical_cpus=os.cpu_count(), sources=inputs(), order=order())


def measure(folder, name):
    r = Run(folder)
    serial_core = name == "serial"
    mask = 0 if serial_core else int(name[-2:], 16)
    codec = serial if serial_core else hardware
    kind = "serial" if serial_core else "wired"
    start = monotonic_ns()
    src = codec.rtl(kind, mask)
    (r.d/"extension.v").write_text(src)
    generated = monotonic_ns() - start
    codec.prove(r, kind, mask)
    meta = route(r, src, [7], system())
    elapsed = monotonic_ns() - start
    routes = meta["routes"]
    with ZipFile(RIVAL if serial_core else ORIGINAL) as z:
        prior = json.loads(z.read(name+"/complete.json"))
        require(prior["fit"] and meta["fit"] and prior["rtl"] == meta["rtl"]
                and routes == prior["routes"][:1] and routes[0]["seed"] == 7
                and (r.d/"route7.bit").read_bytes() == z.read(name+"/route7.bit"),
                "image or fit differs")
    logs = [json.loads(x) for x in (r.d/"events.jsonl").read_text().splitlines()]
    require([e["stage"] for e in logs] == PHASES, "wrong steps")
    hashes = {f.name:sha(f) for f in sorted(folder.iterdir()) if f.is_file()}
    result = dict(design=name, generate_ns=generated, elapsed_ns=elapsed, route=routes[0],
                  bytes_on_disk=sum((folder/f).stat().st_size for f in hashes), hashes=hashes)
    save(folder/"done.json", result)
    print("timing", name, round(elapsed/1e9, 3), "s", max(e["peak_rss_bytes"] for e in logs),
          "peak child bytes", result["bytes_on_disk"], "bytes on disk", flush=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    parser.add_argument("--pilot",action="store_true")
    args = parser.parse_args()
    require(args.tag.isascii() and args.tag.replace("-", "").isalnum(), "invalid run tag")
    out = ROOT/args.tag
    out.mkdir(parents=True, exist_ok=True)
    (out/"tmp").mkdir(exist_ok=True)
    os.environ["TMPDIR"] = str((out/"tmp").resolve())
    env = environment()
    freeze = out/"start.json"
    if freeze.exists():
        require(json.loads(freeze.read_bytes())["environment"] == env, "resume inputs changed")
    else:
        save(freeze, dict(environment=env, started=datetime.now(timezone.utc).isoformat(),
                          free_bytes=shutil.disk_usage(out).free))
    for group,name in sequence():
        if group != "pilot" and args.pilot:
            break
        directory = out/group
        directory.mkdir(exist_ok=True)
        attempts = list(directory.glob("try*"))
        complete = [d for d in attempts if (d/"done.json").is_file()]
        if complete:
            require(len(complete) == 1, "duplicate completed trial")
            continue
        require(shutil.disk_usage(out).free > 3*1024**3 and
                sum(f.stat().st_size for f in ROOT.rglob("*") if f.is_file()) < 1300*1024**2,
                "insufficient disk")
        measure(directory/f"try{len(attempts)}",name)


if __name__ == "__main__":
    main()
