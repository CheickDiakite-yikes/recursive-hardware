from pathlib import Path
import unittest

from pulse import packing


class PackingTest(unittest.TestCase):
    def test_extract(self):
        cells = {'b': {'type': 'LUT4', 'parameters': {'INIT': '1111111100001111'}},
                 'skip': {'type': 'CCU2C'},
                 'a': {'type': 'LUT4', 'parameters': {'INIT': '0000000100000010'}}}
        net = {'modules': {'classifier': {'cells': cells}}}
        self.assertEqual(packing.extract(net), bytes.fromhex('02010fff'))
        for invalid in ('0'*15, '0'*15+'x', 'f'*16, 0):
            cells['a']['parameters']['INIT'] = invalid
            with self.assertRaises(ValueError):
                packing.extract(net)
        cells.clear()
        with self.assertRaises(ValueError):
            packing.extract(net)

    def test_boundaries(self):
        tail = bytes.fromhex('adde')
        for extended in (False, True):
            self.assertEqual(packing.encode(tail, 32, 8, extended), (tail, []))
            raw = bytes.fromhex('55aa55aa')*32 + tail
            packet, lengths = packing.encode(raw, 32, 8, extended)
            self.assertEqual(lengths, [5+32+32])
            self.assertEqual(len(packet), 2 + 9 + len(tail))
            self.assertEqual(packet[-2:], tail)
            self.assertEqual(packing.decode(packet, len(raw), 32, 8, extended), raw)
            damaged = bytearray(packet)
            damaged[-3] |= 1
            for bad in (packet[:1], packet[:-1], packet+b'x', bytes(2)+packet[2:], damaged):
                with self.assertRaises(ValueError):
                    packing.decode(bad, len(raw), 32, 8, extended)

    def test_zero_flag_padding_and_literals(self):
        self.assertEqual(packing.zero_control(bytes(18), 1), 3)
        self.assertEqual(packing.zero_control(bytes(18), 2), 2)
        self.assertEqual(packing.zero_control(bytes(17)+b'x', 2), 4)
        self.assertEqual(packing.zero_control(b'x'*18, 1), 21)

    def test_archive(self):
        results = packing.run(Path(packing.__file__).with_name('receipts.zip'))
        for key, sizes, cases in [('direct', (1696, 1137, 1795, 1802), [1326, 1300, 1314, 1284]),
                                  ('reduced', (1152, 887, 1209, 1224), [924, 908, 928, 903])]:
            r = results[key]
            self.assertEqual(tuple(r[f] for f in ('raw', 'global_table', 'zero8', 'zero16')), sizes)
            self.assertEqual([c['simple'] for c in r['cases']], cases)
            self.assertEqual([c['extended'] for c in r['cases']], cases)
            for case in r['cases']:
                self.assertTrue(all(a == b for a, b in case['frame_bits']))
