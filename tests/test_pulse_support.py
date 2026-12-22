"""Exercise the exact-support compiler using only templates and synthetic images."""
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from pulse import support
from pulse.data_model import model


def nearest(x, centers, keep=(1 << 64)-1):
    return min(range(len(centers)), key=lambda i: ((x ^ centers[i]) & keep).bit_count())


class PulseSupport(unittest.TestCase):
    def test_saved_pairs_and_byte_pruning(self):
        centers = model()
        raw = Path(support.__file__).with_name('support.json').read_bytes()
        cert = json.loads(raw)
        self.assertEqual(raw, (json.dumps(support.certificate(centers),
                                          sort_keys=True, indent=2) + '\n').encode())
        # The independent checker must work even if the constructor is unavailable.
        with patch.object(support, 'mask', side_effect=AssertionError), \
             patch.object(support, 'certificate', side_effect=AssertionError):
            support.check(cert, centers)
        self.assertEqual((cert['mask'], cert['count']), (0x7c7c7c7c3c3c343c, 35))
        self.assertEqual({w['bit']//8 for w in cert['witnesses']}, set(range(8)))
        for w in cert['witnesses']:
            x, y = w['x'], w['y']
            for image, label in ((x, w['class_x']), (y, w['class_y'])):
                self.assertEqual(nearest(image, centers), label)
                self.assertEqual(nearest(image, centers, cert['mask']), label)
            self.assertEqual(x ^ y, 1 << w['bit'])
            self.assertNotEqual(w['class_x'], w['class_y'])
            byte = 255 << (8*(w['bit']//8))
            self.assertEqual(x & ~byte, y & ~byte)

    def test_every_three_bit_three_class_problem(self):
        # Include all class orderings and duplicates. A projection fails if
        # it maps differently classified inputs to the same observed vector.
        for centers in product(range(8), repeat=3):
            cert = support.certificate(centers)
            labels = [nearest(x, centers) for x in range(8)]
            for keep in range(8):
                labels_by_view = {(x & keep, y) for x, y in enumerate(labels)}
                works = len(labels_by_view) == 1 << keep.bit_count()
                self.assertEqual(works, keep & cert['mask'] == cert['mask'])
                if works:
                    self.assertEqual(labels, [nearest(x, centers, keep) for x in range(8)])

    def test_even_odd_and_boundary(self):
        full = 2**64-1
        for d in (1, 2, 3, 63, 64):
            opposite = full ^ (full >> d)
            centers = (opposite, opposite, 0, 0)
            cert = support.certificate(centers)
            self.assertEqual(cert['mask'], opposite)
            for w in cert['witnesses']:
                self.assertEqual((w['class_x'], w['class_y']), (0, 2))
                self.assertEqual((w['x'] ^ opposite).bit_count(), d//2)
                self.assertEqual((w['y'] ^ opposite).bit_count(), d//2 + 1)
        for centers in [(full,), (full, full), (0,)*10]:
            cert = support.certificate(centers)
            self.assertEqual((cert['mask'], cert['count'], cert['witnesses']), (0, 0, []))

    def test_pooling_labels_breaks_the_conclusion_for_indices(self):
        centers = (0b00, 0b10, 0b01, 0b11)
        labels = (0, 0, 1, 1)
        cert = support.certificate(centers)
        self.assertEqual(cert['mask'], 0b11)
        for image in range(4):
            winner = nearest(image, centers)
            self.assertNotEqual(winner, nearest(image ^ 0b10, centers))
            self.assertEqual(labels[winner], image & 1)
            self.assertEqual(labels[nearest(image ^ 0b10, centers)], labels[winner])

    def test_corrupted_or_incomplete_proof(self):
        centers = (0, 3, 5)
        original = support.certificate(centers)
        for edit in (
            lambda c: c.update(mask=15),
            lambda c: c.update(mask=6),
            lambda c: c.update(width=3),
            lambda c: c.update(count=3.0),
            lambda c: c.update(extra=0),
            lambda c: c.pop('mask'),
            lambda c: c['centroids'].__setitem__(0, False),
            lambda c: c['witnesses'].pop(),
            lambda c: c['witnesses'].reverse(),
            lambda c: c['witnesses'][0].update(bit=1),
            lambda c: c['witnesses'][0].update(x=-1),
            lambda c: c['witnesses'][0].update(y=1 << 64),
            lambda c: c['witnesses'][0].update(class_y=0),
            lambda c: c['witnesses'][0].update(class_x=False),
            lambda c: c['witnesses'][0].update(x=0, y=1),
        ):
            bad = deepcopy(original)
            edit(bad)
            with self.assertRaises(ValueError):
                support.check(bad, centers)
        with self.assertRaises(ValueError):
            support.check(original, (1, 3, 5))
        for invalid in ([], None, (True, 1), (-1, 0), (2**64, 0), (0.0, 1)):
            with self.assertRaises(ValueError):
                support.certificate(invalid)
