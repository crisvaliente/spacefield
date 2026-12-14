import hashlib
import json
import subprocess
import unittest
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts.acquire import URLS, check, fetch, main


class Acquisition(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name) / '.g0' / 'run'
        self.manifest = self.directory / 'manifest.json'
        self.responses = ['200 1 application/json; charset=utf-8',
                          '200 2 application/x-compress', '200 3 text/csv']
        self.body = b'sample'
        self.calls = []

    def curl(self, args, *, capture_output, text, check):
        self.assertTrue(capture_output and text and check)
        self.calls.append(args[-1])
        Path(args[args.index('-o') + 1]).write_bytes(self.body)
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return subprocess.CompletedProcess(args, 0, response)

    def test_existing_directory_stops_before_download(self):
        self.directory.mkdir(parents=True)
        self.manifest.write_bytes(b'original')
        with patch('subprocess.run', self.curl), self.assertRaises(FileExistsError):
            fetch(self.directory)
        self.assertEqual(self.calls, [])
        self.assertEqual(self.manifest.read_bytes(), b'original')

    def test_failed_second_request_never_starts_third_or_publishes(self):
        for i, (response, error) in enumerate([
                (subprocess.CalledProcessError(28, 'curl'), subprocess.CalledProcessError),
                ('206 1 application/x-compress', ValueError), ('302 1 text/html', ValueError),
                ('503 1 text/plain', ValueError), ('malformed', ValueError),
                ('200 1 text/html', ValueError)]):
            with self.subTest(response=response):
                self.calls.clear()
                self.responses = ['200 1 application/json', response]
                path = self.directory / str(i)
                with patch('subprocess.run', self.curl), self.assertRaises(error):
                    fetch(path)
                self.assertEqual(self.calls, list(URLS.values())[:2])
                self.assertFalse((path / 'manifest.json').exists())

    def test_empty_http_success_is_incomplete(self):
        self.body = b''
        with patch('subprocess.run', self.curl), self.assertRaises(ValueError):
            fetch(self.directory)
        self.assertEqual(self.calls, [URLS['goes']])
        self.assertFalse(self.manifest.exists())

    def test_interrupted_manifest_write_is_not_published(self):
        def interrupted(path, text):
            path.write_bytes(text[:10].encode())
            raise OSError('disk full')
        with patch('subprocess.run', self.curl), patch.object(Path, 'write_text', interrupted):
            with self.assertRaisesRegex(OSError, 'disk full'):
                fetch(self.directory)
        self.assertFalse(self.manifest.exists())

    def test_verify_rejects_substituted_wind_date_before_decoding(self):
        with patch('subprocess.run', self.curl):
            fetch(self.directory)
        records = json.loads(self.manifest.read_text())
        records['wind']['url'] = records['wind']['url'].replace('20200101', '20200102')
        self.manifest.write_text(json.dumps(records))
        with chdir(self.directory.parents[1]), patch('sys.argv', ['acquire', 'verify', '.g0/run']), \
                patch('scripts.validate.validate') as decode:
            with self.assertRaisesRegex(ValueError, 'unexpected source: wind'):
                main()
            decode.assert_not_called()

    def test_complete_run_records_all_downloads(self):
        with patch('subprocess.run', self.curl):
            fetch(self.directory)
        records = json.loads(self.manifest.read_text())
        self.assertEqual(self.calls, list(URLS.values()))
        self.assertEqual(list(records), list(URLS))
        for name, record in records.items():
            self.assertEqual(record['url'], URLS[name])
            self.assertEqual(record['http'], 200)
            check(self.directory / name, record)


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
