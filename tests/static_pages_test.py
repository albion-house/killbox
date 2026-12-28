"""Regression tests for the pre-deployment static check."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

VALIDATOR = Path(__file__).resolve().parents[1] / 'scripts' / 'validate-pages.py'


class StaticPagesTests(unittest.TestCase):
    def create_fixture(self, root):
        (root / 'assets').mkdir()
        (root / 'index.html').write_text('<meta http-equiv="refresh" content="0; url=killbox.html"><a href="killbox.html">Play</a>')
        (root / 'killbox.html').write_text('<img src="assets/menu.jpg?v=2"><script>const ref = "assets/sprite.png";</script><a href="https://example.invalid/">External</a>')
        (root / 'assets/menu.jpg').write_bytes(b'fixture')
        (root / 'assets/sprite.png').write_bytes(b'fixture')

    def check(self, root):
        return subprocess.run([sys.executable, str(VALIDATOR), str(root)], text=True, capture_output=True)

    def test_normal_entry_and_references(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            self.create_fixture(root)
            result = self.check(root)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('3 local referenced files', result.stdout)

    def test_missing_direct_image_fails_even_if_both_html_files_exist(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            self.create_fixture(root)
            (root / 'assets/menu.jpg').unlink()
            self.assertTrue(all((root / name).is_file() for name in ('index.html', 'killbox.html')))
            result = self.check(root)
            self.assertEqual(result.returncode, 1)
            self.assertIn('missing local file: assets/menu.jpg', result.stderr)

    def test_missing_inline_sprite_fails(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            self.create_fixture(root)
            (root / 'assets/sprite.png').unlink()
            result = self.check(root)
            self.assertEqual(result.returncode, 1)
            self.assertIn('missing local file: assets/sprite.png', result.stderr)

    def test_missing_entry_fails(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            self.create_fixture(root)
            (root / 'killbox.html').unlink()
            result = self.check(root)
            self.assertEqual(result.returncode, 1)
            self.assertIn('Missing entry point: killbox.html', result.stderr)


if __name__ == '__main__':
    unittest.main()
