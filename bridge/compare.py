"""Match rebuilt networks to the archive, allowing just ABC's timestamp to vary."""
from pathlib import Path
import json
import lzma
import re
import sys

from tools.record import require
from .bundle import read
from .maps import HERE, digest, dump


def stable(data):
    line, sep, body = data.partition(b"\n")
    m = re.fullmatch(rb'(# Benchmark "[^"]+" written by ABC on )'
                     rb'[A-Za-z]{3} [A-Za-z]{3} [ 0-9][0-9] \d\d:\d\d:\d\d \d{4}', line)
    require(m and sep, "missing ABC header")
    return m[1] + sep + body


def compare(live, rebuilt):
    require((live/"live.json").read_bytes() == (HERE/"live.json").read_bytes(),
            "changed simulation or route")
    a, b = read("cec"), json.loads((rebuilt/"cec.json").read_bytes())
    al, bl = read("local"), json.loads((rebuilt/"local.json").read_bytes())
    require(a.keys() == b.keys() == al.keys() == bl.keys(), "verdict coverage")
    archive = lzma.decompress((HERE/"networks.xz").read_bytes())
    pos, checks, bar_header = 0, {}, None
    for row in read("sources")["designs"]:
        name = Path(row["source"]).stem
        for expected in [row["source_sha256"], a[name]["sha"]]:
            size = int.from_bytes(archive[pos:pos+4],"little")
            original = archive[pos+4:pos+4+size]
            pos += size+4
            require(digest(original) == expected, "wrong archive")
        new = (rebuilt/(name+".blif")).read_bytes()
        require(stable(original) == stable(new), name)
        checks[name] = digest(stable(new))
        if name == "bar":
            bar_header = original.split(b"\n",1)[0]
    require(pos == len(archive) and set(a) == set(checks) | {"bar-fault"}, "archive")
    for name in a:
        # Restore the first run's audited header on the fault control too.
        new = (rebuilt/(name+".blif")).read_bytes()
        require(digest(new) == b[name]["sha"], "changed BLIF")
        if name == "bar-fault":
            header = (rebuilt/"bar.blif").read_bytes().split(b"\n",1)[0]
            require(new.split(b"\n",1)[0] == header, "fault header")
            require(digest(bar_header + b"\n" + new.split(b"\n",1)[1]) == a[name]["sha"], "fault")
            checks[name] = digest(stable(new))
        if "rebuilt" in al[name]:
            require(bl[name]["rebuilt"] == b[name]["sha"] and
                    al[name]["rebuilt"] == a[name]["sha"], "local digest")
            bl[name]["rebuilt"] = al[name]["rebuilt"]
        b[name]["sha"] = a[name]["sha"]
    require(a == b and al == bl, "changed equivalence result")
    dump(rebuilt/"comparison.json", dict(stable_sha256=checks, identical_live=True,
                                        identical_verdicts=True))
    print("Matched 20 networks and one fault except ABC times. All verdicts and live.json match.")


if __name__ == "__main__":
    compare(*map(Path,sys.argv[1:]))
