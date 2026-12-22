"""Build and test the anonymous arithmetic archive from the repository root."""
import csv
from decimal import Decimal
from fractions import Fraction
from io import BytesIO, StringIO
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path("journal/supplement")
DEST = Path("output/journal/evidence.zip")
CASES = {"A":"pen_optical", "B":"pen_semeion"}
FORBIDDEN = re.compile(rb"(?i)pulse|cheick|diakite|/users/|/home/|/private/|https?://|"
                       rb"github|journal/|optical|semeion|[a-f0-9]{32,}")


def check(ok, *detail):
    if not ok:
        raise ValueError(detail)


def get(name):
    return json.loads(Path("journal", name+".json").read_bytes(), parse_float=Decimal)


def exact(x):
    n = round(x)
    check(abs(x-n) < Decimal("0.0001"), "fractional nanoseconds", x)
    return n


def csv_bytes(header, rows):
    buffer = StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(header.split())
    writer.writerows(rows)
    return buffer.getvalue().encode("ascii")


def extracts():
    devices, prices, source = map(get, ("device/results", "prices/results", "comparison"))
    fresh, partial = [get(s+"/results")["cases"] for s in ("diverse", "stale")]
    fw = round(devices["firmware_s"]*10**9)
    check(fw == source["firmware_ns"], "firmware price")
    bills, costs, times, paired = [], [], [], []
    for reader, name in CASES.items():
        data = devices["cases"][name]
        case = source["cases"][name]
        check(not data["mismatches"] and data["history"] == case["history"], name)
        ids = {str(i):f"wired-{m:02x}" for i,m in enumerate(data["history"][:4])}
        ids["P"] = "serial"
        for raw, observations in sorted(data["runs"].items()):
            if raw == "serial":
                check(observations == data["runs"]["s-0-4"], "duplicate")
                continue
            kind, g, *h, span = raw.split("-")
            device = "P" if kind == "s" else h[0]
            times.append((reader, g, span, device, *(o["ticks"] for o in observations)))
        for block, results in zip(prices["passes"], case["scenarios"]["cold"], strict=True):
            index = block["pass"]
            for h, k in ids.items():
                board = block["boards"][k]
                ns = round(board["generate_ns"] + 10**9*sum(board["stages_s"].values()))
                check(ns == round(block["seconds"][k]*10**9), "price rounding", index, k)
                costs.append((reader, index, h, ns, board["bytes"]))
            for p, row in sorted(results["costs"].items()):
                bills.append((reader, index, p, fw, exact(row["builds_s"]*10**9),
                              row["transfer_bytes"], exact(row["execution_s"]*25000000),
                              exact(row["total_s"]*10**9),
                              *(exact(t*1000) for t in row["extra_us"])))
        for g in (2, 3):
            batches = [s[name][str(g)]["batches"] for s in (fresh, partial)]
            for i, (a, b) in enumerate(zip(*batches, strict=True), 1):
                check(a["P"]-a["W"] == a["P_minus_W"], "paired rate")
                entries = {"P":a["P"], "0":a["W0"], str(g):a["W"]}
                for j in range(1, g):
                    entries[str(j)] = b[f"W{j}"]
                paired.extend((reader, i, g, h, v) for h,v in sorted(entries.items()))
    long = get("longer/results")
    segment_table = [(reader, key, *values) for reader, name in CASES.items()
                     for key, values in sorted(long["cases"][name]["segments"].items())]
    return {
        "flex.csv": csv_bytes("reader segment base one two earlier later", segment_table),
        "bills.csv": csv_bytes("reader block path firmware_ns build_ns bytes ticks "
                               "base_ns gap1_ns gap2_ns gap3_ns", bills),
        "prices.csv": csv_bytes("reader block device build_ns bytes", costs),
        "ticks.csv": csv_bytes("reader start span device one two three", times),
        "paired.csv": csv_bytes("reader batch gap device ticks", paired),
    }


def assemble():
    data = {n:(HERE/n).read_bytes() for n in ("README.md", "check.py")}
    data.update(extracts())
    buf = BytesIO()
    with ZipFile(buf, "w") as z:
        for name, content in sorted(data.items()):
            check(not FORBIDDEN.search(content), "possible identifying text", name)
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, content, compress_type=ZIP_DEFLATED, compresslevel=9)
    return buf.getvalue()


def test(blob):
    # The reviewer gets only this directory. Run without access via the
    # normal user or working-directory import search path.
    expected = get("intervals")
    previous = get("decision")["cases"]
    with TemporaryDirectory(dir=HERE) as folder:
        with ZipFile(BytesIO(blob)) as z:
            check(z.testzip() is None, "bad compression")
            z.extractall(folder)
        def invoke(*args, succeeds=True):
            r = subprocess.run([sys.executable, "-I", "-B", "-O", *args], cwd=folder,
                               timeout=20, capture_output=True, text=True)
            check((r.returncode == 0) == succeeds, r.stderr, r.stdout)
            return r.stdout
        text = invoke("check.py")
        print(text, end="")
        for r, name in CASES.items():
            for row in expected["cases"][name]:
                check(f'{r} {row["block"]} individual {row["first"]} {row["last"]}\n' in text,
                      "individual bound mismatch")
        common = expected["common"]
        check(f'interval {common["first"]} {common["last"]} count {common["count"]}\n'
              in text, "shared cap mismatch")
        proof = get("robust")["cold_longer"]
        check(f'Flexible endpoints {proof["first"]} {proof["last"]}' in text, "flexible prices")
        actual = json.loads(invoke("-c", """import contextlib,io,json,runpy
m = runpy.run_path('check.py')
with contextlib.redirect_stdout(io.StringIO()):
    rows = m['decisions'](m['rebuild']())
print(json.dumps(rows,default=str))"""))
        target = [[], []]
        def triple(rec):
            return [rec["second"]["gap_ns"], rec["third"]["gap_ns"],
                    str(Fraction(rec["regret_ns"]))]
        for name in CASES.values():
            ref = previous[name]
            target[0].extend(map(triple, ref["original"]))
            for block in range(5):
                target[1].extend(triple(line[block]) for line in ref["matched"])
        check(actual == target, "paired leads or regret mismatch")
        # Defective inputs must stop the checker even under optimized Python.
        for filename in ("bills.csv", "prices.csv", "paired.csv", "ticks.csv", "flex.csv"):
            p = Path(folder, filename)
            raw = p.read_bytes()
            rows = raw.decode().splitlines()
            if filename == "paired.csv":
                rows.pop()
            else:
                prefix, number = rows[1].rsplit(",", 1)
                rows[1] = prefix+","+str(int(number)+1)
            p.write_text("\n".join(rows)+"\n")
            invoke("check.py", succeeds=False)
            p.write_bytes(raw)
    print("Matched 10 interval proofs, 130 paired decisions. Five corruptions rejected.")


if __name__ == "__main__":
    archive = assemble()
    check(archive == assemble() and len(archive) < 10**6, "size or repeatability")
    test(archive)
    if sys.argv[1:] == ["--verify"]:
        check(DEST.read_bytes() == archive, "archive is out of date")
    else:
        check(len(sys.argv) == 1, "use --verify or no options")
        DEST.parent.mkdir(parents=True, exist_ok=True)
        DEST.write_bytes(archive)
    print(DEST, len(archive), "bytes")
