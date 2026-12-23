"""Offline archive safety checks. No Drive connection or real research files."""
import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest

if sys.version_info >= (3, 14):
    from tools import run_archive as arc


@unittest.skipIf(sys.version_info < (3, 14), "Optional archive tool uses Python 3.14")
class ArchiveTest(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        root = stack.enter_context(tempfile.TemporaryDirectory())
        stack.enter_context(contextlib.chdir(root))
        stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        self.folder = Path('backup')
        p = Path('runs/example')
        p.mkdir(parents=True)
        (p/'file').write_bytes(b'same content')
        (p/'file').chmod(0o750)
        (p/'empty').touch()
        (p/'pointer').symlink_to('../../outside')
        Path('outside').write_bytes(b'untouched')
        Path('runs/twin').write_bytes(b'same content')
        Path('runs/archive').write_bytes(b'large' * 1_680_000)
        arc.pack(self.folder,['runs'])

    def test_restore(self):
        arc.read(self.folder)
        arc.read(self.folder, dest=Path('test'))
        self.assertFalse(Path('test/runs/example/pointer').is_symlink())
        for path in ['example/file','example/empty','archive','twin']:
            a, b = Path('runs')/path, Path('test/runs')/path
            self.assertEqual(a.read_bytes(),b.read_bytes())
            self.assertEqual(a.stat().st_mtime_ns,b.stat().st_mtime_ns)
            self.assertEqual(a.stat().st_mode,b.stat().st_mode)
        self.assertEqual(Path('outside').read_bytes(),b'untouched')
        with self.assertRaises(FileExistsError):
            arc.read(self.folder, dest=Path('test'))

    def test_selective(self):
        arc.read(self.folder, 'runs/example', Path('selected'), links=True)
        link = Path('selected/runs/example/pointer')
        self.assertEqual(str(link.readlink()), '../../outside')
        self.assertFalse(Path('selected/runs/twin').exists())
        with self.assertRaises(ValueError):
            arc.read(self.folder, 'runs/absent')
        with self.assertRaises(ValueError):
            arc.safe('../elsewhere')
        with self.assertRaises(ValueError):
            arc.safe('/etc')

    def test_corruption(self):
        (self.folder/'payload-0001.zst').write_bytes(b'changed')
        with self.assertRaises(ValueError):
            arc.read(self.folder)
        (self.folder/arc.INDEX).write_bytes(b'changed')
        with self.assertRaises(ValueError):
            arc.read(self.folder, listing=True)
