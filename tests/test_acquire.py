import hashlib
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.acquire import check


class Integrity(unittest.TestCase):
    def test_same_size_tampering(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'sample'
            path.write_bytes(b'abc')
            record = {'bytes': 3, 'sha256': hashlib.sha256(b'abc').hexdigest()}
            check(path, record)
            path.write_bytes(b'abd')
            with self.assertRaisesRegex(ValueError, 'integrity'):
                check(path, record)
            self.assertEqual(path.read_bytes(), b'abd')
