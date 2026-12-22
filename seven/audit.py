"""Verify the archived inputs, outputs and printed claims without rerunning any solver."""
from collections import Counter
import csv
from hashlib import sha256
import json
import re

from .check import base, need
from .demo import render


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(file):
    return json.loads((base/file).read_bytes())


def audit():
    root = base.parent
    for p, expected in read("receipts/final/hashes.json").items():
        need(digest(root/p) == expected, p)
    for folder, count in [("receipts", 105), ("receipts/final", 108)]:
        directory = base/folder
        events = [json.loads(s) for s in (directory/"events.jsonl").read_text().splitlines()]
        labels = ({"fixture", "pilot", "tests", "check", "audit", "rebuild"} if count == 105
                  else {"tests", "quick", "controls", "extra", "demo", "paper", "rebuild"})
        need(len(events) == len(labels) and {e["stage"] for e in events} == labels, "stage list")
        for e in events:
            stage = e["stage"]
            need(e["exit"] == 0 and not e.get("timeout"), stage)
            if stage != "demo":  # absolute build path, digest only
                need(digest(directory/(stage+".out")) == e["stdout_sha"], stage)
        log = (directory/"tests.err").read_text()
        need(f"Ran {count} tests" in log and log.strip().endswith("OK"), "test receipt")

    job = read("instance.json")
    words = job["old"] | job["other"]
    need(len(words) == 23 and sum(words.values()) == 1005, "copies")
    need(sum(job["old"].values()) == 646, "old")
    need(sum(words[w]*3 for w in job["destination"] if len(w)==4) == 432, "whole gains")
    need(sum(n for w, n in job["other"].items() if w not in job["destination"]) == 215, "shared")
    paths = read("cert.json")
    need([p["peak"] for p in paths] == [2227, 2083, 2082], "peaks")
    need([len(p["closed"]["component"]) for p in paths[:2]] == [39, 244], "closed")
    need([p["closed"]["tested"] for p in paths[:2]] == [23061, 121640], "exits")
    need((base/"seven.html").read_text() == render(), "demo source or data changed")
    trials = read("sensitivity.json")
    need({(r["word"], r["delta"]) for r in trials} ==
         {("", 0)} | {(w, d) for w in words for d in (-1, 1)}, "missing trial")
    for r in trials[1:]:
        gone = (r["word"] in job["old"]) == (r["delta"] > 0)
        need(r["outcome"] == ("no improvement" if gone else "one spare works"), r["word"])
    need(len(trials) == 47 and trials[0]["outcome"] == "blocked", "census")
    screen = (base/"receipts/screen.log").read_text().splitlines()
    need(Counter(s.split()[-1] for s in screen) == {"timeout": 3, "unsat": 21}, "screen")
    with (root/"paper/claims.csv").open(newline="") as f:
        claims = [c for c in csv.DictReader(f) if c["evidence"].startswith("seven/")]
    need(len(claims)==7 and all((root/c["evidence"]).exists() for c in claims), "claims")
    for file in [*base.glob("*.md"), root/"README.md", root/"STATUS.md", root/"MANIFEST.md"]:
        for path in re.findall(r"\]\(([^)]+)\)", file.read_text()):
            if "://" in path or path.startswith("#"):
                continue
            if file.parent == base or "seven" in path:
                need((file.parent/path.split("#")[0]).exists(), path)
    print("Verified both reruns, file digests, paper totals, replay, census, screen, claims and links.")


if __name__ == "__main__":
    audit()
