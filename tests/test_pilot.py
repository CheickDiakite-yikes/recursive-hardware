"""Offline regressions for the starter kit. Run from the project root."""
import json
from itertools import product
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import check_pilot as cp


class PilotTests(unittest.TestCase):
    def test_gate_semantics(self):
        for r in (False, True):
            g = cp.BDD(r)
            x, y, z = map(g.bit, range(3))
            lhs = g.apply('&', x, g.apply('|', y, z))
            rhs = g.apply('|', g.apply('&', x, y), g.apply('&', x, z))
            self.assertEqual(lhs, rhs)
            for a, b, c in product([0, 1], repeat=3):
                active = {i for i, v in enumerate((a, b, c)) if v}
                self.assertEqual(g.evaluate(lhs, active), a & (b | c))
                self.assertEqual(g.evaluate(g.apply('^', x, y), active), a ^ b)

    def test_original_replay(self):
        proc = subprocess.run([sys.executable, '-B', 'check.py'], cwd=cp.HERE,
                              capture_output=True, text=True, check=True, timeout=90)
        self.assertEqual(proc.stdout, (cp.HERE / 'results.txt').read_text())
        self.assertIn('4,194,304 combinations | 0 differences', proc.stdout)

    def test_symbolic_and_control(self):
        proc = subprocess.run([sys.executable, '-B', str(Path(cp.__file__).resolve())],
                              capture_output=True, text=True, check=True, timeout=90)
        results = json.loads(proc.stdout)
        self.assertEqual([r['nonterminal_nodes_per_reduced_graph'] for r in results], [121, 71])
        for r in results:
            self.assertTrue(r['same_root'])
            self.assertEqual(r['covered_assignments'], 4194304)
            self.assertFalse(r['load_mismatch_satisfiable'])
            w = r['fault_witness']
            self.assertEqual(w['instruction'], '0x00000103')
            self.assertEqual(w['expected'], w['regenerated'])
            self.assertNotEqual(w['regenerated'], w['miswired'])

    def test_damaged_circuit_fails_even_without_digest_check(self):
        src = {n: (cp.HERE/n).read_text() for n in cp.DIGESTS}
        src['regenerated.v'] = src['regenerated.v'].replace('i[1784]', 'i[1785]')
        with self.assertRaisesRegex(ValueError, 'Unexpected input set|Canonical roots disagree'):
            cp.audit(src, False)
        # A different mutation preserves the input set.
        src['regenerated.v'] = (cp.HERE / 'regenerated.v').read_text().replace(
            'assign o = l_0[0]', 'assign o = !l_0[0]')
        with self.assertRaisesRegex(ValueError, 'Canonical roots disagree'):
            cp.audit(src, False)

    def test_missing_or_tampered_input_fails(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(cp, 'HERE', Path(tmp)):
            with self.assertRaises(FileNotFoundError):
                cp.main()
            (Path(tmp) / 'published.v').write_text('bad')
            with self.assertRaisesRegex(ValueError, 'Unexpected bytes'):
                cp.main()

    def test_unsupported_syntax_fails(self):
        src = (cp.HERE / 'published.v').read_text()
        with self.assertRaises(ValueError):
            cp.parse(src.replace('endmodule', 'always @(*) o=1;\nendmodule'), cp.BDD())


if __name__ == '__main__':
    unittest.main()
