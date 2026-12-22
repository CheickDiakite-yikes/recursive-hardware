"""Reproduce the label-free Pen Digits timing batches from the repository root."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

from pulse import data_model, transfer


HERE = Path(__file__).resolve().parent
FREEZE = "8a128a72b18dac08297b829c72a03cb437319125f14767e297150e51adf3004e"
SOURCE = "8bd03229c5c5291fefe43e45465dd948d2645bf23328b9d993e0b777666b2015"
XY = "bfd62bc6ad99807ff62d55b9a70c89a301f663dc99a433dd80fdbc190f8d0a54"
COUNT = 3498


def digest(data):
    return sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def strip_labels(raw):
    """Retain all coordinates in published order, one unsigned byte per value."""
    require(digest(raw) == SOURCE, "unexpected pendigits.tes file")
    rows = raw.splitlines()
    require(len(rows) == COUNT, "wrong test split length")
    packed = bytearray()
    for row in rows:
        coordinates = row.rsplit(b",", 1)[0].split(b",")
        require(len(coordinates) == 16, "coordinate count")
        packed.extend(map(int, coordinates))
    return bytes(packed)


def rounded(n, d):
    return (2 * n + d) // (2 * d)


def raster(row):
    require(len(row) == 16 and min(row) >= 0 and max(row) <= 100, "bad pen input")
    points = [(rounded(7*x, 100), rounded(7*(100-y), 100))
              for x, y in zip(row[::2], row[1::2], strict=True)]
    word = 0
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        n = max(1, abs(x1-x0), abs(y1-y0))
        for i in range(n+1):
            x = rounded(x0*(n-i) + x1*i, n)
            y = rounded(y0*(n-i) + y1*i, n)
            word |= 1 << (8*y + x)
    return word


def exclusions():
    semeion, centers, *_ = transfer.partition()
    return {
        "optical_train": {x for x, _ in data_model.train()},
        "optical_test": {x for x, _ in data_model.test()},
        "semeion": {x for x, _ in semeion},
        "optical_templates": set(data_model.model()),
        "semeion_templates": set(centers),
        "zero": {0},
    }


def select(coords, prior):
    require(len(coords) == COUNT * 16 and max(coords) <= 100, "coordinate data")
    kept, skipped = {}, []
    for i in range(COUNT):
        word = raster(coords[i*16:(i+1)*16])
        reasons = [key for key, grids in prior.items() if word in grids]
        if word in kept:
            reasons.append("duplicate_grid")
        if reasons:
            skipped.append(dict(row=i+1, reasons=reasons))
            continue
        kept[word] = i+1
        if len(kept) == 128:
            break
    require(len(kept) == 128, "too few new grids")
    words = [f"{w:016x}" for w in kept]
    batches = [words[i:i+32] for i in range(0, 128, 32)]
    return batches, list(kept.values()), skipped


def encode(data):
    return (json.dumps(data, indent=2, sort_keys=True) + "\n").encode("ascii")


def reproduce(coords):
    freeze = (HERE / "freeze.json").read_bytes()
    require(digest(freeze) == FREEZE, "input selection freeze changed")
    require(digest(coords) == XY, "unexpected coordinate bytes")
    for path, expected in json.loads(freeze)["previous_inputs_sha256"].items():
        require(digest(Path(path).read_bytes()) == expected, f"prior input changed: {path}")
    prior = exclusions()
    batches, rows, skipped = select(coords, prior)
    payload = encode({"pen_" + case: dict(case=case, service=batches)
                      for case in ("optical", "semeion")})
    audit = dict(
        freeze_sha256=FREEZE, pendigits_tes_sha256=SOURCE,
        source_rows=COUNT, xy_sha256=digest(coords),
        distinct_excluded_grids={key: len(grids) for key, grids in prior.items()},
        distinct_excluded_union=len(set().union(*prior.values())),
        retained_rows_1_based=rows, skipped_rows_1_based=skipped,
        batches_json_sha256=digest(payload),
        batch_sha256_little_endian=[digest(b"".join(int(w, 16).to_bytes(8, "little")
                                                   for w in group)) for group in batches],
    )
    return {"pendigits.xy": coords, "selection.json": encode(audit), "batches.json": payload}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="also verify the original UCI pendigits.tes")
    parser.add_argument("--write", action="store_true", help="create missing artifacts only")
    args = parser.parse_args()
    coords = (strip_labels(args.source.read_bytes()) if args.source
              else (HERE / "pendigits.xy").read_bytes())
    for name, expected in reproduce(coords).items():
        path = HERE / name
        if args.write and not path.exists():
            with path.open("xb") as output:
                output.write(expected)
        require(path.read_bytes() == expected, f"reproduction mismatch: {name}")
        print(digest(expected), name)


if __name__ == "__main__":
    main()
