"""Check service packing, markers, waits and duplicate controls."""
from pathlib import Path
import random
import struct
import unittest
from unittest.mock import patch

from edgepulse import oracle, service


class ServiceTest(unittest.TestCase):
    def test_only_images_and_templates(self):
        rng = random.Random(255)
        c = tuple(rng.getrandbits(64) for _ in range(10))
        rows = [[(rng.getrandbits(64), rng.randrange(10)) for _ in range(32)] for _ in range(4)]
        other = [[(x, (y+1)%10) for x,y in batch] for batch in rows]
        for variant, pack in service.VARIANTS.items():
            def memory(samples):
                with patch.object(service, 'dataset', return_value=(c,None,samples,None)):
                    return service.inputs('optical', 39, b'guest', variant)[2:]
            ram, end = memory(rows)
            self.assertEqual((ram, end), memory(other))
            self.assertEqual(struct.unpack_from('<I', ram, 0x4814)[0], pack)
            self.assertEqual(struct.unpack('<128Q', ram[0x4868:end]),
                             tuple(x for batch in rows for x,_ in batch))

    def test_serial_lanes_and_wired_score(self):
        for d in (0, 1, 0xffffffff, 0xff00ff00aa55aa55, 2**64-1):
            for mask in (15, 39, 105):
                score = oracle.distance(d, mask)
                self.assertEqual(service.read_word(d, mask, False), score)
                packed = service.read_word(d, mask, True)
                self.assertEqual(packed >> 24, score)
                for j in range(4):
                    self.assertEqual((packed >> (6*j)) & 63, oracle.layer(d, j))

    def test_negative_controls(self):
        # A zero input returns zero for every class. The serial installation
        # still needs a real mask write and three nonzero readbacks.
        fw = struct.pack('<11I', *([0xab]*10), 0x040000ab)
        mask = 15
        arms = []
        for mode in (0, 2):
            lines = [f'M {mode}', 'E 5 15 20 1 0', 'R 22 25 40 67109035 15 0 0 0']
            probe = service.read_word(0x10000ff0f, mask, True)
            for i in range(3):
                lines.append(f'R {30+10*i} {34+10*i} 0 171 65295 1 {probe} 1')
            lines += ['E 9 15 60 6 4', 'E 6 4 70 7 4', 'E 3 4 80 8 4']
            for row in range(128):
                t = 90+110*row
                for k in range(10):
                    lines.append(f'R {t+10*k} {t+10*k+4} {4*k} 171 0 0 0 1')
                lines.append(f'E 2 0 {t+100} {19+11*row} {14+10*row}')
            lines += ['E 8 4 14200 1417 1284', 'E 7 0 14210 1418 1284',
                      'Z 14201 1418 1284 256 134 1418 1283']
            arms.append('\n'.join(lines))
        trace = 'M 7\nE 1 1 9 2 0\nZ 10 2 0 0 1 2 0\n' + '\n'.join(arms)
        args = fw, 'serial', mask, (0,)*10, [(0,0)]*128, [0]*128, 'pack4'
        self.assertEqual(service.audit(trace, *args)['service_ops'], 1280)
        for old,new in [('E 2 0 190','E 2 1 190'), ('E 6 4','E 6 0'),
                        ('171 0 0 0 1','171 0 0 1 1'), ('171 0 0 0 1','171 0 0 0 0'),
                        ('65295 1','65294 1'), ('1418 1283','1418 1282')]:
            with self.subTest(old=old,new=new), self.assertRaises(ValueError):
                service.audit(trace.replace(old,new), *args)
        with self.assertRaises(ValueError):
            service.audit(trace.replace('E 2 0 190','E 2 1 190',1), *args)

    @unittest.skipUnless(Path('edgepulse/service.zip').exists(), 'requires archived service run')
    def test_archive(self):
        results = service.review(Path('edgepulse/service.zip'))
        for case, row in results.items():
            self.assertEqual(row['rows'], 128)
            self.assertEqual(row['wired']['service_waits'], 0)
            self.assertEqual(row['serial']['service_waits'], 1280)
            for kind in service.MODES:
                best = min(r[kind]['service'] for r in row['variants'].values())
                self.assertEqual(row[kind]['service'], best, case)
