"""Render a single-file replay. It makes no network requests."""
from pathlib import Path
import json
from .check import base, verify


def render():
    doc = json.loads((base/"instance.json").read_bytes())
    cert = json.loads((base/"cert.json").read_bytes())
    verify(doc, cert)
    payload = json.dumps([doc, cert], separators=(",", ":")).replace("<", "\\u003c")
    return (base/"template.html").read_text().replace("__PROOF__", payload)


if __name__ == "__main__":
    target = base/"seven.html"
    target.write_text(render())
    print(target)
