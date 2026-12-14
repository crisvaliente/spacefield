import json
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.validate import validate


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
        output = subprocess.CompletedProcess([], 0, '\n'.join(' '.join(r) for r in rows), '')
        with patch('scripts.validate.subprocess.run', return_value=output) as run:
            result = validate('wind', Path('synthetic.Z'))
        self.assertEqual(run.call_args.args[0], ['uncompress', '-c', 'synthetic.Z'])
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
