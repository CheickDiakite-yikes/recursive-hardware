"""The export is usable with a new model and rejects a broken certificate."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from pulse.compiler import centers_from, export, network
from pulse.data_model import model
from pulse.split import FULL
from pulse.support import check


class Compiler(unittest.TestCase):
    def test_compile(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)/'model'
            info = export(out, model())
            self.assertEqual((info['positions'], info['witnesses']), (35, 35))
            self.assertEqual(centers_from(out/'templates.json'), model())
            self.assertEqual((out/'reference.v').read_text(), network(model(), FULL))
            proof = json.loads((out/'certificate.json').read_text())
            check(proof, model())
            self.assertEqual((out/'classifier.v').read_text(), network(model(), proof['mask']))
            self.assertNotEqual((out/'live_pcpi.v').read_bytes(), (out/'static_pcpi.v').read_bytes())
            self.assertEqual(len({(p['class_x'],p['class_y']) for p in proof['witnesses']}),9)
            with self.assertRaises(FileExistsError):
                export(out, model())
            proof['mask'] ^= 1
            with self.assertRaises(ValueError):
                check(proof, model())

    def test_custom(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)/'new'
            info = export(out, (0,1)+(0,)*8)
            self.assertEqual(info['positions'], 1)
            cli = [sys.executable, '-B', '-m', 'pulse.compiler', '--templates', str(out/'templates.json')]
            proof = subprocess.check_output([*cli, 'check', str(out/'certificate.json')])
            self.assertEqual(json.loads(proof), {'valid': True, 'positions': 1})
            for pixels in ('10000000'+'/00000000'*7, '0000000000000001'):
                p = json.loads(subprocess.check_output([*cli,'predict',pixels]))
                self.assertEqual((p['digit'], p['used']), (1, 1))
            for pixels in ('', '1', '0'*17, 'a'*15+'!', '0101/10'):
                self.assertNotEqual(subprocess.run([*cli, 'predict', pixels], capture_output=True).returncode,0)
            for value in ([0]*10, ['0'*16]*9, ['z'*16]*10, ['0'*17]*10, {}):
                path = Path(d)/'input.json'
                path.write_text(json.dumps(value))
                with self.assertRaises(ValueError):
                    centers_from(path)
            self.assertIn("7'd0",network((0,)*10,0))
            with self.assertRaises(ValueError):
                network(model(), FULL+1)
