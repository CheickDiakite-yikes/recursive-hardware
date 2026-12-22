"""Adversarial checks on in-memory copies of two real timing comparisons."""
import json
import unittest
from zipfile import ZipFile

from edgepulse import ticks


def optical(program):
    filename, _ = ticks.PROGRAMS[program]
    with ZipFile(ticks.ROOT/filename) as archive:
        return [archive.read(f'fork-optical-3-1-wired-{mask}-07/sim.out').decode()
                for mask in ('06', '07')]


def change(trace, prefix, n, *fields):
    """Change one search record in the physical arm, preserving all other lines."""
    lines = trace.splitlines()
    arm = lines.index('M 0')
    marker = next(i for i in range(arm+1, len(lines)) if lines[i].startswith('E 8 '))
    stop = next(i for i in range(marker+1, len(lines)) if lines[i].startswith('E 9 '))
    i = [j for j in range(marker+1, stop) if lines[j].startswith(prefix)][n]
    record = lines[i].split()
    for field in fields:
        record[field] = str(int(record[field])+1)
    lines[i] = ' '.join(record)
    return '\n'.join(lines)


class TickAlignment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prior, cls.latest = optical('original')

    def test_reference_offsets(self):
        summary = json.loads(ticks.SUMMARY.read_bytes())
        self.assertEqual(summary['pairs_per_program'], 9)
        self.assertEqual(summary['issues_per_search'], 1280)
        self.assertEqual(summary['aligned_candidate_calls_per_program'], 69120)
        for program, step in [('original', 60), ('paired', 39)]:
            row = ticks.align(*optical(program), 3)
            self.assertEqual(row['first_gap'], 0)
            self.assertEqual(row['last_gap'], 1279*step)
            self.assertEqual(row['candidate_shift'], step)
            self.assertEqual(row['tail'], step)
            self.assertEqual(row['saving'], 1280*step)
            expected = summary['programs'][program]
            self.assertEqual(expected['previous_newest_cycles']['optical'][2],
                             [row['previous'], row['newest']])
            for field in ('first_gap', 'last_gap', 'step', 'tail', 'candidate_shift', 'saving'):
                self.assertEqual(row[field], expected[field])

    def test_issue_slip_while_total_and_latency_stay_fixed(self):
        # G3 with one missing layer has 7 instructions per template. Shift
        # issue and retirement together. Neither search marker moves.
        for pos, error in [(0, 'first issue'), (7*640, 'nonuniform'), (7*640+2, 'candidate issue')]:
            altered = change(self.prior, 'R ', pos, 1, 2)
            with self.assertRaisesRegex(ValueError, error):
                ticks.align(altered, self.latest, 3)

    def test_tail_and_score_mutations(self):
        for tag, pos, field, error in [('E 5 ', 0, 3, 'last parent'),
                                       ('E 4 ', 1, 2, 'different outputs'),
                                       ('R ', 0, 7, 'parent score')]:
            altered = change(self.prior, tag, pos, field)
            with self.assertRaisesRegex(ValueError, error):
                ticks.align(altered, self.latest, 3)

    def test_wrong_role_or_incomplete_trace(self):
        with self.assertRaises(ValueError):
            ticks.align(self.latest, self.prior, 3)
        with self.assertRaises(ValueError):
            ticks.align(self.prior, self.latest, 2)
        with self.assertRaises(ValueError):
            ticks.align(self.prior, self.latest.rsplit('Z ',1)[0], 3)
