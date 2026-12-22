"""Small independent checks on the exploratory frame comparison."""
from itertools import combinations
import unittest

from analysis.frames import MENUS, decode, encode, optimize, unpack
from bridge.check import candidates


class Frames(unittest.TestCase):
    def test_all_substrings_including_private_and_repeated(self):
        for block in ([b'abab', b'abab', b'abcd', b'cdcd', b'xabc'],
                      [b'abcd', b'abcc', b'bcdd', b'abxy', b'abcd'],
                      [b'aaaa', b'aaaa', b'aaaa']):
            pool = candidates(block)
            for k in (1, 2, 3):
                # No private-fragment reduction or branch bound.
                best = min(len(encode(block, k, 'tagged', table)[1]) - 1 - 34*k
                           for table in combinations(pool, k))
                value, table = optimize(block, k)
                self.assertEqual(best, value)
                frame = encode(block, k, 'tagged', table)[1]
                self.assertEqual(decode(frame, len(block), k, 'tagged'), block)

    def test_hidden_header_cost_and_raw(self):
        b = [b'abab'] * 20
        for fmt, table, width, cost in [
                ('byte', [b'a', b'b'], 8, 16), ('half', [b'ab'], 16, 8),
                ('whole', [b'abab'], 32, 4), ('nine', [b'ab'], 34, 18),
                ('tagged', [b'ab'], 34, 8)]:
            chosen, packed = encode(b, 2, fmt, table)
            self.assertEqual(len(packed), 1 + 2*width + len(b)*cost)
            self.assertEqual(decode(chosen, len(b), 2, fmt), b)
            raw, _ = encode([b'1234'], 8, fmt, table)
            self.assertEqual(raw[0], '0')
            self.assertEqual(decode(raw, 1, 8, fmt), [b'1234'])

    def test_bad_streams(self):
        frame = encode([b'abab'], 1, 'tagged', [b'ab'])[1]
        for bad in (frame[:-1], frame + '0', frame[:-3] + '111',
                    '111' + frame[3:], frame[:19] + '1' + frame[20:]):
            with self.assertRaises(ValueError):
                decode(bad, 1, 1, 'tagged')
        # A valid but incorrect output needs a separate source comparison.
        corrupt = frame[:3] + str(1-int(frame[3])) + frame[4:]
        self.assertNotEqual(decode(corrupt, 1, 1, 'tagged'), [b'abab'])

    def test_menus(self):
        for menu in MENUS.values():
            for p, q in combinations(menu.values(), 2):
                self.assertFalse(p.startswith(q) or q.startswith(p))
            self.assertEqual(unpack(menu['raw'] + '0'*32, 1, 7, menu), [bytes(4)])
            with self.assertRaises(ValueError):
                unpack('', 1, 7, menu)
