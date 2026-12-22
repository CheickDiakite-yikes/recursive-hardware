"""Offline controls on the published receipts. No FPGA tools or live run required."""
import hashlib
import json
from math import fsum
import unittest
from zipfile import ZipFile

from journal.prices import audit


class Trial:
    """Modify an in-memory copy and rehash it to exercise the semantic checks."""
    key = "p1-1-wired-04"

    def __init__(self):
        with ZipFile(audit.BASE/"receipts.zip") as z:
            self.files = {f:z.read(self.key+"/"+f) for f in audit.KEEP+["normalized.json"]}

    def read(self, path):
        return self.files[path.removeprefix(self.key+"/")]

    def replace(self, filename, content):
        self.files[filename] = content
        meta = json.loads(self.files["done.json"])
        meta["hashes"][filename] = hashlib.sha256(content).hexdigest()
        self.files["done.json"] = json.dumps(meta).encode()

    def alter_event(self, index, **fields):
        events = audit.read_events(self.files["events.jsonl"])
        events[index].update(fields)
        self.replace("events.jsonl", b"".join(json.dumps(e).encode()+b"\n" for e in events))

    def check(self):
        with ZipFile(audit.ORIGINAL) as original:
            archive = audit.previous(original, "wired-04")
        return audit.check_trial(self, self.key, "wired-04", archive)


class Tests(unittest.TestCase):
    def test_independent_totals(self):
        report = json.loads((audit.BASE/"results.json").read_bytes())
        self.assertEqual([b["pass"] for b in report["passes"]], [1,2,3,4,5])
        with ZipFile(audit.BASE/"receipts.zip") as z:
            for b in report["passes"]:
                self.assertCountEqual(b["order"], audit.DESIGNS)
                for j,name in enumerate(b["order"],1):
                    root = f'p{b["pass"]}-{j}-{name}/'
                    ns = json.loads(z.read(root+"done.json"))["generate_ns"]
                    events = [json.loads(line) for line in z.read(root+"events.jsonl").splitlines()]
                    self.assertEqual(len(events),7)
                    cost = fsum([ns/1e9, *(e["wall_s"] for e in events)])
                    self.assertAlmostEqual(cost,b["seconds"][name],places=11)

    def test_rehashed_bad_intervals_and_commands(self):
        Trial().check()
        for change in [{"wall_s":-1},{"wall_s":True},{"wall_s":119},{"exit":1},
                       {"timeout":True},{"stage":"proof"},{"command":["wrong","top"]}]:
            with self.subTest(change=change):
                trial = Trial()
                trial.alter_event(4,**change)
                with self.assertRaises(ValueError):
                    trial.check()

    def test_substitution(self):
        for filename in ("witness.json","traffic.out"):
            trial = Trial()
            trial.replace(filename,b"{}")
            with self.assertRaises(ValueError):
                trial.check()
        trial = Trial()
        meta = json.loads(trial.files["done.json"])
        meta["hashes"]["route7.bit"] = "0"*64
        trial.files["done.json"] = json.dumps(meta).encode()
        with self.assertRaisesRegex(ValueError,"changed route7.bit"):
            trial.check()

    def test_clock(self):
        stamp = "2026-12-22T19:00:01Z"
        event = {"utc":stamp,"wall_s":0.6}
        start = "2026-12-22T19:00:00+00:00"
        audit.check_clock(start,[event]*2)
        with self.assertRaisesRegex(ValueError,"overlapping"):
            audit.check_clock(start,[event]*3)


if __name__ == "__main__":
    unittest.main()
