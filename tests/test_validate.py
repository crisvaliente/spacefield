import json
import os
import subprocess
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import validate as validator
from scripts.validate import validate


WIND_URL = ('https://cdaweb.gsfc.nasa.gov/pub/data/wind/waves/'
            'rad1_ascii_compressed/2020/wind_waves_rad1a_20200101.R1.Z')


class Validators(unittest.TestCase):
    def run_data(self, name, data):
        with patch.object(Path, 'read_text', return_value=data):
            result = validate(name, Path('synthetic'))
        json.dumps(result, allow_nan=False)
        return result

    def goes(self):
        return [dict(time_tag=f'2020-01-01T00:0{i}:00Z', energy='0.1-0.8nm',
                     satellite=18, flux=value) for i, value in enumerate([1e-6, 2e-6, None])]

    def test_goes_summary(self):
        result = self.run_data('goes', json.dumps(self.goes()))
        self.assertEqual(result['shape'], [3, 1])
        self.assertEqual(result['missing'], 1)
        self.assertEqual(result['numeric_range'], [1e-6, 2e-6])
        self.assertEqual(result['units'], {'flux': 'W/m^2', 'band': 'nm'})

    def test_goes_rejects_unordered_single_or_unusable(self):
        rows = self.goes()
        for bad in [rows[:1], rows[::-1], rows + rows[:1],
                    *[[dict(r, flux=v) for r in rows] for v in [None, float('nan'), True]],
                    [dict(r, time_tag='invalid') for r in rows]]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.run_data('goes', json.dumps(bad))

    def wind(self, rows):
        output = '\n'.join(' '.join(r) for r in rows)
        with patch('scripts.validate._wind_text', return_value=output) as read:
            result = validate('wind', Path('synthetic.Z'), source_url=WIND_URL)
        read.assert_called_once_with(Path('synthetic.Z'))
        json.dumps(result, allow_nan=False)
        return result

    def test_wind_summary_and_background_separation(self):
        rows = [['2'] * 1440 + ['0.1'] for _ in range(256)]
        rows[0][:5] = ['0', 'NaN', 'inf', '-1', '-9999']
        result = self.wind(rows)
        self.assertEqual(result['shape'], [1440, 256])
        self.assertEqual(result['missing'], 5)
        self.assertEqual(result['numeric_range'], [2.0, 2.0])
        self.assertEqual(result['background_range'], [0.1, 0.1])
        self.assertEqual(result['usable_instants'], 1440)

    def test_wind_rejects_wrong_shape_and_no_spectrum(self):
        for rows in [[['1', '2']], [['0'] * 1441 for _ in range(256)],
                     [['1'] + ['0'] * 1439 + ['0.1'] for _ in range(256)],
                     [['1'] * 1440 + ['0.1']] + [['0'] * 1441 for _ in range(255)]]:
            with self.subTest(rows=len(rows)), self.assertRaises(ValueError):
                self.wind(rows)

    def child_output(self, code):
        """Run a real child, replacing only the external uncompress executable."""
        popen = subprocess.Popen
        children = []

        def spawn(args, **kwargs):
            self.assertEqual(args, ['uncompress', '-c', 'synthetic.Z'])
            self.assertEqual(kwargs['stderr'], subprocess.DEVNULL)
            child = popen([sys.executable, '-c', code], **kwargs)
            children.append(child)
            return child

        def check_reaped():
            self.assertTrue(children, 'the real child must have been spawned')
            for child in children:
                self.assertIsNotNone(child.returncode)
                self.assertIsNotNone(child.poll())
                self.assertTrue(child.stdout.closed)

        self.addCleanup(check_reaped)
        return patch('scripts.validate.subprocess.Popen', side_effect=spawn)

    def test_wind_actual_subprocess_bounded_output(self):
        for count in (3_320_576, 4_000_000):
            with self.subTest(count=count), self.child_output(
                    f'import sys; sys.stdout.buffer.write(b"x" * {count})'):
                self.assertEqual(len(validator._wind_text(Path('synthetic.Z'))), count)
        with self.child_output('import os, time; os.write(1, b"x" * 4_000_001); time.sleep(5)'):
            with self.assertRaisesRegex(ValueError, '4,000,000'):
                validator._wind_text(Path('synthetic.Z'))

    def test_wind_actual_subprocess_read_error_reaps_child(self):
        with self.child_output('import os, time; os.write(1, b"x"); time.sleep(5)'):
            # Replace only the validator's module reference, not Popen's os.read.
            with patch('scripts.validate.os', wraps=os) as wind_os:
                wind_os.read.side_effect = OSError('read failed')
                with self.assertRaisesRegex(OSError, 'read failed'):
                    validator._wind_text(Path('synthetic.Z'))
                wind_os.read.assert_called_once()

    def test_wind_actual_subprocess_deadline_and_errors(self):
        self.assertEqual(validator.WIND_TIMEOUT, 30)
        cases = [
            ('import time; time.sleep(5)', subprocess.TimeoutExpired),
            ('import os, time; os.close(1); time.sleep(5)', subprocess.TimeoutExpired),
            ('import os, time\nwhile True:\n os.write(1, b"x"); time.sleep(.01)',
             subprocess.TimeoutExpired),
            ('import sys; sys.stderr.buffer.write(b"x" * 4_000_001); sys.exit(7)',
             subprocess.CalledProcessError),
            ('import os; os.write(1, b"\\xff")', UnicodeDecodeError),
        ]
        for code, error in cases:
            with self.subTest(code=code), self.child_output(code), patch.object(
                    validator, 'WIND_TIMEOUT', 0.2, create=True):
                started = time.monotonic()
                with self.assertRaises(error):
                    validator._wind_text(Path('synthetic.Z'))
                self.assertLess(time.monotonic() - started, 2)

    def test_wind_source_date(self):
        text = '\n'.join(' '.join(['2'] * 1441) for _ in range(256))
        with patch('scripts.validate._wind_text', return_value=text, create=True):
            for day in ('20240229', '20251231'):
                url = WIND_URL.replace('2020/', day[:4] + '/').replace('20200101', day)
                result = validate('wind', Path('synthetic.Z'), source_url=url)
                date = f'{day[:4]}-{day[4:6]}-{day[6:]}'
                self.assertEqual(result['time_range'], [date + 'T00:00:00Z', date + 'T23:59:00Z'])
                self.assertIn(day, result['time_basis'])
            for url in (None, WIND_URL.replace('20200101', '20200230'),
                        WIND_URL.replace('20200101', '20210229'),
                        WIND_URL.replace('/2020/', '/2021/'),
                        WIND_URL.replace('.R1.Z', '.R2.Z'),
                        WIND_URL.replace('rad1a_', 'rad1b_'),
                        WIND_URL + '/extra', WIND_URL + '?date=20200102'):
                with self.subTest(url=url), self.assertRaises(ValueError):
                    validate('wind', Path('synthetic.Z'), source_url=url)

    def test_chime_catalog_not_spectrum(self):
        result = self.run_data('chime', 'tns_name,mjd_400,dm_fitb,flux,fluence,flux_notes\n'
                               'FRB1,59001,100,-9999,<2,-9999\n'
                               'FRB1,59000,101,3,4,Flux is an extreme lower bound\n')
        self.assertEqual(result['shape'], [2, 6])
        self.assertEqual(result['product'], 'catalog, not dynamic spectrum')
        self.assertEqual(result['bursts'], 1)
        self.assertEqual(result['missing']['flux'], 1)
        self.assertEqual(result['inline_limits']['fluence'], 1)
        self.assertEqual(result['extreme_lower_bound_notes']['flux'], 1)
        self.assertEqual(result['time_range'], [59000.0, 59001.0])
        self.assertEqual(result['numeric_range']['fluence'], [4.0, 4.0])

    def test_chime_and_unknown_rejection(self):
        for name, data in [('chime', '<html>error</html>'), ('chime', ''),
                           ('chime', 'tns_name,mjd_400,dm_fitb,flux,fluence\n'),
                           ('other', '')]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.run_data(name, data)


if __name__ == '__main__':
    unittest.main()
