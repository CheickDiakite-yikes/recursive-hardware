"""Extract natural four-byte words from independently mapped EPFL designs."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import resource
import subprocess
import time
import zlib

HERE = Path(__file__).parent
CONF = json.loads((HERE / "protocol.json").read_text())
SOURCE = Path(".local/epfl")
SUITE = Path(".local/oss-cad-suite")


def digest(data):
    return sha256(data).hexdigest()


def atomic(file, data):
    stage = file.with_suffix(file.suffix + ".tmp")
    stage.write_bytes(data)
    stage.replace(file)


def dump(file, data):
    atomic(file, (json.dumps(data, sort_keys=True, indent=2) + "\n").encode())


def parse(blif, net):
    """Match BLIF nets by name, check input order, evaluate both polarities."""
    if len(net["modules"]) != 1:
        raise ValueError("module count")
    module = next(iter(net["modules"].values()))
    names = {n: d["bits"][0] for n, d in module["netnames"].items()}
    seen = {}
    for c in module["cells"].values():
        if c["type"] != "$lut":
            raise ValueError(c["type"])
        a = c["connections"]["A"]
        if len(a) < 2:
            continue
        y, = c["connections"]["Y"]
        if y in seen:
            raise ValueError("multiply driven")
        seen[y] = (a, int(c["parameters"]["LUT"], 2))
    payload = bytearray()
    hist = Counter()
    for body in blif.replace("\\\n", " ").split("\n.names ")[1:]:
        line, *rest = body.splitlines()
        *pins, out = line.split()
        n = len(pins)
        hist[n] += 1
        if n < 2:
            continue
        if n not in CONF["widths"]:
            raise ValueError("unsupported width")
        mask = 0
        polarity = None
        for row in rest:
            if row.startswith("."):
                break
            if not row.strip():
                continue
            pattern, bit = row.split()
            if len(pattern) != n or bit not in ("0", "1") or polarity not in (None, bit):
                raise ValueError("invalid cube")
            polarity = bit
            for address in range(1 << n):
                if all(ch == "-" or int(ch) == (address >> j) & 1
                       for j, ch in enumerate(pattern)):
                    mask |= 1 << address
        if polarity == "0":
            mask ^= (1 << (1 << n)) - 1
        a, truth = seen.pop(names[out])
        if [names[p] for p in pins] != a or truth != mask:
            raise ValueError(f"BLIF and Yosys disagree at {out}")
        payload.append(n)
        payload.extend((mask * (0xffffffff // ((1 << (1 << n)) - 1))).to_bytes(4, "little"))
    if seen or not payload:
        raise ValueError("missing tables")
    return bytes(payload), dict(hist)


def collect(source, root):
    dest = root / source.stem
    dest.mkdir(parents=True, exist_ok=True)
    check = dest / "verified.json"
    if check.exists():
        record = json.loads(check.read_text())
        if (record["source_sha256"] != digest(source.read_bytes()) or
                record["payload_sha256"] != digest((dest / "cells.bin").read_bytes())):
            raise ValueError("stale checkpoint")
        return record
    blif = dest / "mapped.blif"
    net = dest / "net.json"
    cmds = [
        ["yosys-abc", "-q", f"read_aiger {source}; if -K 5; print_stats; write_blif {blif}"],
        ["yosys", "-Q", "-T", "-p", f"read_blif {blif}; stat; write_json {net}"]
    ]
    for cmd in cmds:
        start = time.monotonic()
        with (dest / (cmd[0]+".log")).open("ab") as output:
            p = subprocess.run(cmd, stdout=output, stderr=subprocess.STDOUT,
                               timeout=CONF["timeout_seconds_per_tool"])
        event = {"command": cmd, "exit": p.returncode, "seconds": time.monotonic()-start,
                 "children_peak_rss": resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss}
        with (root / "events.jsonl").open("a") as f:
            print(json.dumps(event), file=f)
        p.check_returncode()
    data, widths = parse(blif.read_text(), json.loads(net.read_bytes()))
    atomic(dest / "cells.bin", data)
    record = dict(source=str(source), source_sha256=digest(source.read_bytes()),
                  payload_sha256=digest(data), widths=widths, cells=len(data)//5)
    dump(check, record)
    return record


def main():
    p = argparse.ArgumentParser()
    p.add_argument("tag")
    p.add_argument("--pilot", action="store_true")
    args = p.parse_args()
    if not args.tag.isalnum():
        raise ValueError("tag")
    root = Path("runs") / ("bridge-" + args.tag)
    if args.pilot:
        print(collect(Path(".local/abc/i10.aig"), root))
        return
    head = subprocess.check_output(["git", "-C", SOURCE, "rev-parse", "HEAD"], text=True).strip()
    if head != CONF["commit"] or (SUITE / "VERSION").read_text().strip() != "20261220":
        raise ValueError("check pins")
    subprocess.run(["git", "-C", SOURCE, "diff", "--exit-code", "HEAD", "--",
                    "arithmetic", "random_control"], check=True)
    metadata = {"source_commit": head, "tools": {
        t: digest((SUITE / "libexec" / t).read_bytes()) for t in ["yosys", "yosys-abc"]},
        "designs": []}
    payload = bytearray()
    for group, names in CONF["circuits"].items():
        for name in names:
            entry = collect(SOURCE / group / (name + ".aig"), root)
            metadata["designs"].append(entry)
            payload.extend((root / name / "cells.bin").read_bytes())
            print(name, entry["cells"], flush=True)
    metadata["uncompressed_sha256"] = digest(payload)
    dump(root / "sources.json", metadata)
    atomic(root / "cells.zlib", zlib.compress(payload, 9))


def designs(folder=HERE):
    sources = json.loads((folder / "sources.json").read_text())
    raw = zlib.decompress((folder / "cells.zlib").read_bytes())
    expected = [name for names in CONF["circuits"].values() for name in names]
    if sources["source_commit"] != CONF["commit"] or digest(raw) != sources["uncompressed_sha256"]:
        raise ValueError("wrong corpus")
    offset = 0
    for name, record in zip(expected, sources["designs"], strict=True):
        cells = raw[offset:offset+5*record["cells"]]
        if Path(record["source"]).stem != name or digest(cells) != record["payload_sha256"]:
            raise ValueError(name)
        offset += len(cells)
        yield name, [(cells[i], cells[i+1:i+5]) for i in range(0, len(cells), 5)]
    if offset != len(raw):
        raise ValueError("trailing data")


if __name__ == "__main__":
    main()
