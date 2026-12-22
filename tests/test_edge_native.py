"""Native parity search on synthetic inputs only."""
from copy import deepcopy
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
import unittest

from edgepulse import native
from tools.record import Run, sha


def fixture():
    rng = random.Random(4747)

    def batches(n):
        return [[(rng.getrandbits(64), rng.randrange(10)) for _ in range(n)] for _ in range(4)]

    return tuple(rng.getrandbits(64) for _ in range(10)), batches(128), batches(32)


class NativeTest(unittest.TestCase):
    def test_layout_and_no_service_labels(self):
        centers, windows, services = fixture()
        data = native.image(centers, windows, services)
        self.assertEqual(len(data), 5720)
        services = [[(x, (y+1) % 10) for x, y in s] for s in services]
        self.assertEqual(native.image(centers, windows, services), data)
        windows[2][10] = (0, True)
        with self.assertRaises(ValueError):
            native.image(centers, windows, services)

    @unittest.skipUnless(shutil.which('cc'), 'C compiler required')
    def test_scalar_and_neon_against_oracle(self):
        with tempfile.TemporaryDirectory() as d:
            r = Run(Path(d)/'trial')
            host = native.build(r)
            args = fixture()
            res = native.replay(r, host, 'sample', *args)
            self.assertEqual(res['input_sha256'], sha(r.d/'sample.bin'))
            self.assertGreater(res['median_s'], 0)
            self.assertEqual([m.bit_count() for m in res['trace']['masks']], [1, 2, 3, 4])
            self.assertEqual([len(s) for s in res['trace']['scores']], [8, 7, 6, 5])
            for key in ['scores', 'predictions', 'choices', 'masks', 'batch_ns']:
                bad = deepcopy(res['trace'])
                if key == 'batch_ns':
                    bad[key]['scalar'][0] = 0
                elif key in ('scores', 'predictions'):
                    bad[key][0][0] += 1
                else:
                    bad[key][0] ^= 1
                with self.assertRaises(ValueError):
                    native.summarize(bad, host['cpu'], *args)
            ties = ((0,)*10, [[(0xffffffff, 0)]*128]*4, [[(2**64-1, 9)]*32]*4)
            tied = native.replay(r, host, 'ties', *ties)['trace']
            self.assertEqual(tied['choices'], [0, 1, 2, 3])
            self.assertEqual(tied['scores'], [[128]*n for n in (8, 7, 6, 5)])
            self.assertEqual(tied['predictions'], [[0]*32]*4)
            path = r.d/'invalid.bin'
            encoded = native.image(*ties)
            for data in (encoded[:-1], encoded+b'x', encoded[:-1]+b'\x0a', b'?'+encoded[1:]):
                path.write_bytes(data)
                bad = subprocess.run([r.d/'native', path], capture_output=True, timeout=5)
                self.assertNotEqual(bad.returncode, 0)
                self.assertFalse(bad.stdout)
