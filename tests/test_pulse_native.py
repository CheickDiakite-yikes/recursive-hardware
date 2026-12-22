"""Synthetic controls. The native CPU test never reads the optical digit tables."""
import json
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
import unittest

from pulse import native
from tools.record import Run, sha


def _fixture():
    rng = random.Random(7)

    def synthetic(n):
        return [[(rng.getrandbits(64), rng.randrange(10)) for _ in range(n)] for _ in range(4)]

    return tuple(rng.getrandbits(64) for _ in range(10)), synthetic(128), synthetic(32)


class PulseNative(unittest.TestCase):
    def test_service_labels_are_never_serialized(self):
        centers, windows, services = _fixture()
        original = native._input(centers, windows, services)
        self.assertEqual(len(original), 5720)
        changed = [[(x, (label+1) % 10) for x, label in batch] for batch in services]
        self.assertEqual(original, native._input(centers, windows, changed))
        with self.assertRaises(ValueError):
            native._input(centers, windows[:-1], services)
        windows[1][-1] = (0, 10)
        with self.assertRaises(ValueError):
            native._input(centers, windows, services)

    @unittest.skipUnless(shutil.which('cc'), 'requires a C11 compiler')
    def test_native_against_oracle_and_invalid_files(self):
        centers, windows, services = _fixture()
        with tempfile.TemporaryDirectory() as tmp:
            r = Run(Path(tmp)/'synthetic')
            result = native.run(r, centers, windows, services)
            self.assertEqual(result['input_sha256'], sha(r.d/'native.bin'))
            self.assertEqual(result['median_s'], min(v['median_s'] for v in result['methods'].values()))
            self.assertEqual([x.bit_count() for x in result['masks']], [56, 48, 40, 32])
            self.assertEqual(result['scores'][0], [5, 7, 9, 9, 8, 8, 9, 6])
            # Reject a plausible but altered output, even when the winner is unchanged.
            result['scores'][0][0] += 1
            with self.assertRaises(ValueError):
                native._check(result, centers, windows, services)

            path = r.d/'control.bin'
            command = [r.d/'native', path]
            all_ties = native._input((0,)*10, [[(0, 0)]*128]*4, [[(0, 0)]*32]*4)
            path.write_bytes(all_ties)
            response = subprocess.run(command, check=True, capture_output=True, timeout=10)
            tied = json.loads(response.stdout)
            self.assertEqual(tied['predictions'], [[0]*32]*4)
            self.assertEqual(tied['scores'], [[128]*k for k in (8, 7, 6, 5)])
            self.assertEqual(tied['masks'], [2**64 - (1 << (8*i)) for i in range(1, 5)])
            for bad in (all_ties[:-1], all_ties+b'0', all_ties[:-1]+b'\xff'):
                path.write_bytes(bad)
                reject = subprocess.run(command, capture_output=True, timeout=10)
                self.assertNotEqual(0, reject.returncode)
                self.assertFalse(reject.stdout)
