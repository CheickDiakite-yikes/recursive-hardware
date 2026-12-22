"""Fast structural and replay integrity checks without external CAD tools."""
import json
import random
import re
import unittest
from unittest.mock import Mock

from pulse.hardware import FULL, _vectors, prove, rtl


def leaves(source):
    """Recover both selected bits and their multiplicities from the adder DAG."""
    nodes = {"7'd0": []}
    for i in range(64):
        nodes["{6'b0, bits[%d]}" % i] = [i]
    for name, left, right in re.findall(r'wire \[6:0\] (sum\d+) = (.*?) \+ (.*?);', source):
        if name in nodes:
            raise ValueError('two assignments')
        nodes[name] = nodes[left] + nodes[right]
    masked, plain = re.search(r'score = \(k == 0\) \? (.*?) : (.*?);', source).groups()
    return nodes[masked], nodes[plain]


def witness(op, bits):
    port = Mock()
    fields = {'op': op, 'a': bits & 0xffffffff, 'b': bits >> 32}
    port.read_text.return_value = json.dumps({
        'signal': [{'name': name, 'data': ['', f'{x:032b}']} for name, x in fields.items()]
    })
    return port


class TestPulseHardware(unittest.TestCase):
    def test_mask_contract(self):
        for bad in (-1, 1 << 64, True, False, '12', 1.0, [0]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                rtl(bad)

    def test_specialized_uses_every_selected_bit_exactly_once(self):
        rng = random.Random(721)
        masks = [sum(0xff << (8*i) for i in range(8) if choice >> i & 1)
                 for choice in range(256)]
        masks.extend(rng.getrandbits(64) for _ in range(20))
        for mask in masks:
            source = rtl(mask)
            self.assertNotIn('active', source)
            selected, plain = leaves(source)
            self.assertEqual(selected, [i for i in range(64) if mask >> i & 1])
            self.assertEqual(plain, list(range(64)))
        self.assertEqual(leaves(rtl(None)), (list(range(64)), list(range(64))))

    def test_witness_requires_a_real_carry_or_torn_high_half(self):
        with self.assertRaises(ValueError):
            _vectors(None, witness(0x0200002b, FULL))
        with self.assertRaises(ValueError):
            _vectors(1, witness(0x0400002b, FULL-1))
        with self.assertRaises(ValueError):
            _vectors(1, witness(43, FULL))
        with self.assertRaises(ValueError):
            _vectors(None, witness(43, 0))

    def test_replay_controls_and_vector_width(self):
        for mask, sample, value in ((None, witness(0x0200002b, 0x11ffffffff), 2),
                                    (1, witness(0x0400002b, FULL), 64)):
            rows = _vectors(mask, sample)
            self.assertTrue(all(len(s) == 33 for s in rows))
            replay, = [s for s in rows if int(s[0], 16) & 1]
            self.assertEqual(int(replay[-8:], 16), value)
            # Last 128 samples span the entire funct7 field with arbitrary
            # source and destination register encodings.
            tail = rows[-128:]
            self.assertEqual([int(s[1:9], 16) >> 25 for s in tail], list(range(128)))
            accepted = [i for i, s in enumerate(tail) if int(s[0], 16) & 2]
            self.assertEqual(accepted, [0, 1, 2] if mask is None else [0, 2])

    def test_existing_different_file_blocks_verification(self):
        run = Mock()
        run.d = Mock()
        file = Mock()
        run.d.__truediv__ = Mock(return_value=file)
        file.exists.return_value = True
        file.read_text.return_value = rtl(None)
        with self.assertRaisesRegex(ValueError, 'wrong extension'):
            prove(run, 0)
        file.write_text.assert_not_called()
        run.call.assert_not_called()
