"""Source integrity, independent feature order and training-only controls."""
from collections import Counter
from hashlib import sha256
import unittest
from unittest.mock import patch
import zlib

from pulse import data_model as data


class PulseData(unittest.TestCase):
    def test_official_tables_and_fit_boundary(self):
        # Check raw bytes and row counts without scoring any test example.
        sizes = (('tra', 563639, 3823), ('tes', 264712, 1797))
        for ext, size, count in sizes:
            raw = zlib.decompress((data.DATA / f'optdigits.{ext}.zlib').read_bytes())
            self.assertEqual(len(raw), size)
            self.assertEqual(len(raw.splitlines()), count)
            self.assertEqual(sha256(raw).hexdigest(), data._SPLITS[ext][1])
        self.assertEqual(data.FIT_ROWS, 3000)
        rows = data.train()
        self.assertEqual(rows[0], (0x083C242404262418, 0))
        self.assertEqual(Counter(y for _, y in rows),
                         dict(enumerate([376, 389, 380, 389, 387, 376, 377, 387, 380, 382])))
        fit = {x for x, _ in rows[:3000]}
        design = [x for x, _ in rows[3000:]]
        self.assertEqual((len(fit), len(set(design)), len(fit.intersection(design)),
                          sum(x in fit for x in design)), (2920, 816, 24, 28))

    def test_train_only_model_independent_order_and_counts(self):
        raw = zlib.decompress((data.DATA / 'optdigits.tra.zlib').read_bytes())
        fit = raw.splitlines(keepends=True)[:3000]
        self.assertEqual(sha256(b''.join(fit)).hexdigest(),
                         '95520a39f336c8731bd93ad2e66ff37804013a20d8f46fee5f9843c7b283111f')
        digits = [[] for _ in range(10)]
        for line in fit:
            *pixels, label = map(int, line.split(b','))
            digits[label].append(pixels)
        expected = []
        for examples in digits:
            columns = list(zip(*examples))
            bits = ''.join('1' if sum(v > 7 for v in col)*2 >= len(examples) else '0'
                           for col in reversed(columns))
            expected.append(int(bits, 2))
        templates = data.model()
        self.assertEqual(templates, tuple(expected))
        blob = b''.join(x.to_bytes(8, 'little') for x in templates)
        self.assertEqual(sha256(blob).hexdigest(),
                         'be25d493f861e153440b4c5cfea696ad39c9cd892ea3346cdc04a49017f1d0cb')
        fit_rows = data.train()[:3000]
        self.assertEqual(sum(data.predict(x, templates) == y for x, y in fit_rows), 2370)

    def test_no_suffix_use_and_both_tie_rules(self):
        raw = [pixel*64 + str(label).encode() for label in range(10) for pixel in (b'7,', b'8,')]
        # Invalid rows beyond the fitting boundary must not reach the model.
        with patch.object(data, '_rows', return_value=raw + [b'forbidden']) as opened, \
             patch.object(data, 'FIT_ROWS', len(raw)):
            templates = data.model()
        opened.assert_called_once_with('tra')
        self.assertEqual(templates, (2**64-1,)*10)
        self.assertEqual(data.predict(0, templates), 0)

    def test_invalid_input_and_data_corruption(self):
        for row in (b'0,'*63 + b'0', b'0,'*64 + b'10', b'17,'*64 + b'1', b'-1,'*64 + b'0'):
            with self.assertRaises(ValueError):
                data._decode(row)
        original = (data.DATA / 'optdigits.tra.zlib').read_bytes()
        for payload in (original[:-1], original + b'excess', zlib.compress(b'changed')):
            with patch('pathlib.Path.read_bytes', return_value=payload):
                with self.assertRaises(ValueError):
                    data.model()
