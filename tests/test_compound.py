"""Break the arithmetic and the fork receipts independently."""
import copy
import json
import struct
import unittest
from zipfile import ZipFile

from compound import evidence as e
from compound import study as s


class JointTest(unittest.TestCase):
    def test_false_positive_and_reverse(self):
        m = dict(neither=100, first=90, second=80, both=70, bank=67)
        r = e.contrast(m)
        self.assertEqual((r['interaction'], r['product']), (0, 200))
        self.assertEqual(e.contrast(dict(m, both=71))['interaction'], -1)
        self.assertGreater(e.contrast(dict(m, both=71))['product'], 0)
        self.assertEqual(e.contrast(dict(m, both=69))['interaction'], 1)
        self.assertEqual(e.contrast(dict(m, bank=70))['bank_lead'], 0)

    def test_illegal_opcode_bad_output_and_stale_transaction(self):
        event = [1, 2, 512, 0x2b, 23, 77, 77]
        def validate(*records):
            s.verify_ops(b''.join(struct.pack('<7I', *r) for r in records), [0]*len(records), 4)
        validate(event)
        for index in (3, 6):
            bad = event.copy()
            bad[index] ^= 1
            with self.assertRaises(ValueError):
                validate(bad)
        with self.assertRaises(ValueError):
            validate(event, event)
        with self.assertRaises(ValueError):
            s.verify_ops(b'', [0], 10)


class ArchiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = s.archive()
        cls.task = next(s.tasks(cls.old))
        row, _, depth, t, _ = cls.task
        cls.gold = s.Reference().oracle(t, row['prefix'], depth)
        with ZipFile('compound/ordinary.zip') as z:
            cls.core = json.loads(z.read('core/core.json'))
            cls.base = {k: z.read(s.job_name(cls.task)+'/'+k) for k in e.RETAIN+e.LOGS}

    def replay(self, **changes):
        read = {**self.base, **changes}.__getitem__
        return e.record(read, self.task, self.gold, self.core, self.old, 'ordinary')[0]

    def test_worked_example(self):
        row = self.replay()
        self.assertEqual((row['seed'], row['winner'], row['interaction'], row['bank_lead']),
                         (10001, 56, 0, 56454))

    def test_hash_fork_and_order(self):
        with self.assertRaisesRegex(ValueError, 'child output'):
            self.replay(**{'second.out': self.base['second.out']+b' '})
        events = [json.loads(v) for v in self.base['events.jsonl'].splitlines()]
        for reason in ('wrong mode', 'wrong order'):
            bad = copy.deepcopy(events)
            if reason == 'wrong mode':
                bad[-1]['command'][1] += '.other'
            else:
                bad[3], bad[4] = bad[4], bad[3]
            with self.assertRaisesRegex(ValueError, reason):
                self.replay(**{'events.jsonl': '\n'.join(map(json.dumps, bad)).encode()})

    def test_false_gain_or_changed_winner(self):
        for field, reason in [('second', 'timing'), ('sham', 'sham'), ('winner', 'outcome')]:
            changed = json.loads(self.base['result.json'])
            if field == 'winner':
                changed['winner'] ^= 1
            else:
                changed['arms'][field]['cycles'] -= 10
            with self.assertRaisesRegex(ValueError, reason):
                self.replay(**{'result.json': json.dumps(changed).encode()})
