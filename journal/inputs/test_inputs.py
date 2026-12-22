"""Independent raster, service format, overlap and fault checks."""
from fractions import Fraction
import json
import unittest

from edgepulse.run import dataset
from . import build


def reference(row):
    """Rational interpolation, then pack one byte per scanline."""
    def nearest(v):
        return int(v + Fraction(1, 2))

    points = [(nearest(Fraction(7 * row[i], 100)),
               nearest(7 - Fraction(7 * row[i+1], 100))) for i in range(0, 16, 2)]
    scan = bytearray(8)
    for i in range(1, 8):
        start, end = points[i-1], points[i]
        dx, dy = end[0] - start[0], end[1] - start[1]
        steps = max(abs(dx), abs(dy))
        for k in range(steps + 1):
            t = Fraction(k, steps) if steps else 0
            scan[nearest(start[1] + t*dy)] |= 2**nearest(start[0] + t*dx)
    return int.from_bytes(scan, "little")


class TestInputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.xy = (build.HERE / "pendigits.xy").read_bytes()
        cls.payload = json.loads((build.HERE / "batches.json").read_bytes())
        cls.groups = cls.payload["pen_optical"]["service"]
        cls.grids = [int(word, 16) for group in cls.groups for word in group]

    def test_schema_and_labels(self):
        self.assertEqual(set(self.payload), {"pen_optical", "pen_semeion"})
        for key in self.payload:
            self.assertEqual(self.payload[key], {"case": key[4:], "service": self.groups})
        self.assertEqual([len(group) for group in self.groups], [32]*4)
        for group in self.groups:
            for word in group:
                self.assertRegex(word, r"^[0-9a-f]{16}$")
        self.assertEqual(len(set(self.grids)), 128)

    def test_prefix_independent_geometry(self):
        chosen = {}
        duplicates = []
        for i in range(130):
            row = self.xy[i*16:(i+1)*16]
            grid = reference(row)
            if grid in chosen:
                duplicates.append(i+1)
            else:
                chosen[grid] = row
        self.assertEqual(duplicates, [45, 112])
        self.assertEqual(self.grids, list(chosen))
        self.assertEqual(len(set(chosen.values())), 128)

    def test_prior_datasets(self):
        # Directly check the paired simulator's reference pictures and examples.
        grids = set(self.grids)
        for key in ("optical", "semeion", "zero"):
            centers, practice, service, validation = dataset(key)
            self.assertTrue(grids.isdisjoint(centers))
            for rows in practice + service + [validation or []]:
                self.assertTrue(grids.isdisjoint(x for x, _ in rows))
        prior = set().union(*build.exclusions().values())
        self.assertEqual(len(prior), 7006)
        self.assertTrue(grids.isdisjoint(prior))

    def test_forced_exclusion(self):
        batches, kept, skipped = build.select(self.xy, {"old": {self.grids[0]}})
        self.assertNotIn(1, kept)
        self.assertEqual(skipped[0], {"row": 1, "reasons": ["old"]})
        self.assertEqual(batches[0][0], self.groups[0][1])

    def test_geometry_and_corruption(self):
        self.assertEqual(build.raster([0, 100] * 8), 1)
        self.assertEqual(build.raster([100, 0] * 8), 1 << 63)
        self.assertEqual(build.raster([50, 50] * 8), 1 << 36)
        self.assertEqual(build.raster([0, 100, 100, 100] * 4), 255)
        with self.assertRaises(ValueError):
            build.raster([101, 0] * 8)
        with self.assertRaises(ValueError):
            build.reproduce(self.xy[:-1] + bytes([self.xy[-1] ^ 1]))
        with self.assertRaises(ValueError):
            build.strip_labels(self.xy)
