"""Synthetic behavior tests; fixtures are not observations."""
import copy
import hashlib
import gzip
import json
from pathlib import Path
import tempfile
import subprocess
import sys
import unittest
from unittest.mock import patch

from scripts.acquire import MEDIA_TYPES, URLS
from scripts import scientific as science


def row(**changes):
    return dict(time_tag='2020-01-01T00:00:00Z', satellite=18,
                energy='0.05-0.4nm', flux=0.5, observed_flux=1.0,
                electron_correction=0.5, electron_contaminaton=False, **changes)


class Scientific(unittest.TestCase):
    def test_goes_screening_preserves_original_and_band_gaps(self):
        rows = [row(), dict(row(), electron_contaminaton=True),
                dict(row(), energy='0.1-0.8nm')]
        for changes in ({'electron_contaminaton': None}, {'electron_contaminaton': 0},
                        {'flux': 0}, {'flux': -1}, {'flux': float('inf')},
                        {'flux': True}, {'time_tag': 'bad'},
                        {'time_tag': '2020-01-01T00:00:00'}):
            rows.append(dict(row(), **changes))
        absent = row()
        del absent['electron_contaminaton']
        rows.append(absent)
        for i, item in enumerate(rows):
            if item['time_tag'] == '2020-01-01T00:00:00Z':
                item['time_tag'] = f'2020-01-01T00:{i:02d}:00Z'
        result = science.screen_goes(rows)
        self.assertEqual([i for i, x in enumerate(result['records']) if x['included']], [0, 2])
        self.assertEqual(result['records'][1]['reasons'], ['electron_contamination'])
        self.assertEqual(result['records'][-1]['reasons'], ['unknown_electron_flag'])
        self.assertIsNone(result['records'][9]['utc'])
        self.assertEqual(result['groups'][0]['screened'], [0.5] + [None] * 10)
        self.assertEqual(result['groups'][1]['screened'], [0.5])
        self.assertEqual(result['units']['flux'], 'W/m^2')
        result['records'][0]['original']['flux'] = 99
        self.assertEqual(rows[0]['flux'], 0.5)

    def test_goes_utc_missing_fields_and_independent_satellites(self):
        rows = [row(), dict(row(), satellite=19, flux=None),
                dict(row(), time_tag='2020-01-01T01:02:00+01:00')]
        missing = dict(row(), time_tag='2020-01-01T00:03:00Z')
        del missing['flux']
        rows.append(missing)
        result = science.screen_goes(rows)
        self.assertEqual(result['groups'][0]['utc'], [
            '2020-01-01T00:00:00Z', '2020-01-01T00:02:00Z', '2020-01-01T00:03:00Z'])
        self.assertEqual(result['groups'][0]['screened'], [0.5, 0.5, None])
        self.assertEqual(result['groups'][1]['retained'], 0)
        self.assertEqual(result['groups'][1]['numeric_range'], None)
        for bad in ([], [dict(row(), energy='unknown')], [dict(row(), satellite=True)],
                    [rows[2], rows[0]], [row(), row()]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                science.screen_goes(bad)

    def wind_text(self):
        rows = [[2.0] * 1440 + [0.0] for _ in range(256)]
        rows[0][-1] = rows[-1][-1] = 0.1
        for r in rows:
            r[0] = 0.0
        rows[0][1] = 0.5
        rows[1][1] = 0.0
        return '\n'.join(' '.join(map(str, r)) for r in rows)

    def test_wind_keeps_subunity_zero_reference_and_nominal_grid(self):
        result = science.decode_wind(self.wind_text(), URLS['wind'])
        self.assertEqual(result['anchor_candidates'], [0, 255])
        self.assertEqual(result['original'][0][1], 0.5)
        self.assertEqual(result['screened'][0][1], 0.5)
        self.assertEqual(result['screened'][2][1], 2.0)
        self.assertTrue(result['zero_mask'][1][1])
        self.assertIsNone(result['screened'][1][1])
        self.assertEqual(result['empty_minutes'], [0])
        self.assertEqual(result['partial_minutes'], [1])
        self.assertEqual(result['nominal_utc'][-1], '2020-01-01T23:59:00Z')
        self.assertEqual(result['summary']['positive_subunity'], 1)
        self.assertEqual(result['summary']['interpolation_values'], 254 * 1438)
        for text in ('1 2', self.wind_text().replace('2.0', 'nan', 1),
                     self.wind_text().replace('2.0', '-1', 1)):
            with self.subTest(text=text[:20]), self.assertRaises(ValueError):
                science.decode_wind(text, URLS['wind'])
        with self.assertRaises(ValueError):
            science.decode_wind(self.wind_text(), URLS['wind'].replace('/2020/', '/2021/'))

    def snapshot(self, directory, rows=None, wind=b'synthetic'):
        if rows is None:
            rows = [dict(row(), energy=band, time_tag=time, flux=flux)
                    for band in ('0.05-0.4nm', '0.1-0.8nm')
                    for time, flux in [('2020-01-01T00:00:00Z', 0.5), ('bad', None)]]
        records = {}
        for name, data in [('goes', json.dumps(rows).encode()), ('wind', wind)]:
            (directory / name).write_bytes(data)
            records[name] = dict(url=URLS[name], http=200, mime=MEDIA_TYPES[name],
                                 received='2020-01-02T00:00:00Z', seconds=1.0,
                                 bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
        manifest = directory / 'trusted.json'
        manifest.write_text(json.dumps(records))
        return manifest, records

    def test_snapshot_needs_no_chime_and_reuses_bounded_decoder(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            manifest, _ = self.snapshot(directory)
            with patch('scripts.validate._wind_text', return_value=self.wind_text()) as decoder:
                result = science.read_snapshot(directory, manifest)
            decoder.assert_called_once_with(directory / 'wind')
            self.assertEqual(result['goes']['groups'][0]['retained'], 1)
            self.assertEqual(set(result['provenance']), {'goes', 'wind'})

    def test_snapshot_requires_two_bands_multiple_rows_and_positive_satellites(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for rows in ([row()], [row(), dict(row(), energy='0.1-0.8nm')],
                         [row(), dict(row(), time_tag='2020-01-01T00:02:00Z')],
                         [dict(row(), satellite=0)], [dict(row(), satellite=-18)]):
                manifest, _ = self.snapshot(directory, rows)
                with self.subTest(rows=rows), patch('scripts.validate._wind_text',
                        return_value=self.wind_text()), self.assertRaises(ValueError):
                    science.read_snapshot(directory, manifest)
        self.assertEqual(science.screen_goes([row()])['groups'][0]['total'], 1)
        for satellite in (0, -18):
            with self.subTest(satellite=satellite), self.assertRaises(ValueError):
                science.screen_goes([dict(row(), satellite=satellite)])

    def test_cli_retains_units_caveats_and_nominal_range(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            manifest, _ = self.snapshot(directory, wind=gzip.compress(self.wind_text().encode()))
            process = subprocess.run([sys.executable, '-B', '-m', 'scripts.scientific',
                                      str(directory), '--manifest', str(manifest)],
                                     capture_output=True, text=True, check=True)
        result = json.loads(process.stdout)
        self.assertEqual(result['goes_units'], {'flux': 'W/m^2', 'band': 'nm'})
        self.assertIn('does not certify full quality', result['goes_quality'])
        self.assertEqual(result['wind']['units']['samples'], 'dimensionless ratio to background')
        self.assertIn('unresolved', result['wind']['units']['references'])
        self.assertIn('nominal', result['wind']['time_basis'])
        self.assertIn('no certified frequency mapping', result['wind']['uncertainty'])
        self.assertEqual(result['wind']['nominal_range'],
                         ['2020-01-01T00:00:00Z', '2020-01-01T23:59:00Z'])
        self.assertEqual([g['retained'] for g in result['goes']], [1, 1])

    def test_integrity_and_metadata_rejected_before_any_parse(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            manifest, records = self.snapshot(directory)
            mutations = [('bytes', 1), ('sha256', '0' * 64), ('url', 'https://wrong'),
                         ('http', 404), ('mime', 'text/html'), ('received', 'bad'),
                         ('seconds', -1), ('bytes', True)]
            for name in ('goes', 'wind'):
                for key, value in mutations:
                    bad = copy.deepcopy(records)
                    bad[name][key] = value
                    manifest.write_text(json.dumps(bad))
                    with self.subTest(name=name, key=key), patch.object(
                            science, 'screen_goes') as goes, patch(
                            'scripts.validate._wind_text') as wind:
                        with self.assertRaises(ValueError):
                            science.read_snapshot(directory, manifest)
                        goes.assert_not_called()
                        wind.assert_not_called()
            manifest.write_text(json.dumps(records))
            (directory / 'wind').write_bytes(b'drift')
            with patch.object(science, 'screen_goes') as goes, self.assertRaises(ValueError):
                science.read_snapshot(directory, manifest)
            goes.assert_not_called()


if __name__ == '__main__':
    unittest.main()
