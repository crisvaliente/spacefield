"""Synthetic renderer contracts; these fixtures are not scientific evidence."""
import base64
import gzip
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zlib

from scripts.acquire import MEDIA_TYPES, URLS
from scripts.scientific import decode_wind, screen_goes
from scripts import visualize

NS = {'s': 'http://www.w3.org/2000/svg'}


def fixture():
    grid = [[2.0] * 1440 + [0.0] for _ in range(256)]
    for row in grid:
        row[0] = 0.0
    grid[0][1], grid[1][1], grid[-1][-1] = 0.25, 0.0, 0.1
    grid[2][1] = 1.125
    text = '\n'.join(' '.join(map(str, row)) for row in grid)
    rows = []
    for satellite in (18, 19):
        for band in ('0.05-0.4nm', '0.1-0.8nm'):
            for minute, flag in ((0, False), (1, False), (2, True),
                                 (3, False), (5, False), (6, False)):
                rows.append(dict(satellite=satellite, energy=band, flux=1e-6 * (minute+1),
                                 time_tag=f'2026-12-14T00:{minute:02}:00Z',
                                 electron_contaminaton=flag))
            rows.insert(len(rows)-1, dict(rows[-1], time_tag='invalid'))
    return text, rows


class Visualize(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Path('.g0').mkdir(exist_ok=True)
        cls.text, cls.rows = fixture()
        cls.wind = decode_wind(cls.text, URLS['wind'])
        cls.goes = screen_goes(cls.rows)

    def snapshot(self, root):
        records = {}
        for name, body in [('wind', gzip.compress(self.text.encode(), mtime=0)),
                           ('goes', json.dumps(self.rows).encode())]:
            (root / name).write_bytes(body)
            records[name] = dict(url=URLS[name], http=200, mime=MEDIA_TYPES[name],
                                 received='2026-12-14T01:00:00Z', seconds=1.25,
                                 bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
        manifest = root / 'manifest.json'
        manifest.write_text(json.dumps(records))
        return manifest, records

    def cli(self, directory, manifest, output):
        return subprocess.run([sys.executable, '-B', '-m', 'scripts.visualize', str(directory),
                               '--manifest', str(manifest), '--output', str(output)],
                              capture_output=True, text=True)

    def test_cli_determinism_provenance_and_self_containment(self):
        with tempfile.TemporaryDirectory(dir='.g0') as tmp:
            root = Path(tmp)
            manifest, records = self.snapshot(root)
            for name in ('first', 'second'):
                out = root / name
                result = self.cli(root, manifest, out)
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (0, f'{out}/wind.svg\n{out}/goes.svg\n', ''))
            for product in ('wind', 'goes'):
                data = (root / 'first' / f'{product}.svg').read_bytes()
                self.assertEqual(data, (root / 'second' / f'{product}.svg').read_bytes())
                svg = ET.fromstring(data)
                metadata = json.loads(svg.find('s:metadata', NS).text)
                self.assertEqual(metadata['provenance'], records[product])
                text = ''.join(svg.itertext())
                for field in ('url', 'sha256', 'received', 'seconds', 'bytes', 'http', 'mime'):
                    self.assertIn(str(records[product][field]), text)
                self.assertIn('not scientific-quality certification', text)
                self.assertFalse(svg.findall('.//s:script', NS))
                self.assertFalse(svg.findall('.//s:a', NS))
                for node in svg.iter():
                    for key, value in node.attrib.items():
                        if key.endswith('href'):
                            self.assertTrue(value.startswith('data:image/png;base64,'))

    def test_cli_rejections_have_exact_diagnostics_and_no_effects(self):
        with tempfile.TemporaryDirectory(dir='.g0') as tmp:
            root = Path(tmp)
            manifest, _ = self.snapshot(root)
            existing = root / 'existing'
            existing.mkdir()
            sentinel = existing / 'keep'
            sentinel.write_text('unchanged')
            occupied = root / 'file'
            occupied.write_text('unchanged')
            link = root / 'link'
            link.symlink_to(existing.resolve(), target_is_directory=True)
            cases = [(existing, 'output already exists'), (occupied, 'output already exists'),
                     (root / 'absent' / 'nested', 'output parent must exist'),
                     (Path('forbidden-svg-output'), 'output must be inside .g0'),
                     (root / '..' / '..' / 'escape-svg', 'output must be inside .g0'),
                     (link / 'child', 'output path must not contain symlinks')]
            for output, message in cases:
                before = sorted(str(p) for p in root.rglob('*'))
                result = self.cli(root, manifest, output)
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (1, '', f'visualize: {message}\n'))
                self.assertEqual(before, sorted(str(p) for p in root.rglob('*')))
            (root / 'wind').write_bytes(b'drift')
            result = self.cli(root, manifest, root / 'invalid')
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, '')
            self.assertTrue(result.stderr.startswith('visualize: '))
            self.assertFalse((root / 'invalid').exists())
            self.assertEqual(sentinel.read_text(), 'unchanged')
            self.assertEqual(occupied.read_text(), 'unchanged')

    def test_wind_public_png_orientation_mask_and_linear_scale(self):
        svg = ET.fromstring(visualize.wind_svg(self.wind, {}))
        image = svg.find('s:image', NS)
        self.assertEqual((image.get('width'), image.get('height')), ('1440', '256'))
        png = base64.b64decode(image.get('href').split(',', 1)[1])
        self.assertEqual(png[:8], b'\x89PNG\r\n\x1a\n')
        offset, compressed = 8, b''
        while offset < len(png):
            size = struct.unpack('>I', png[offset:offset+4])[0]
            kind, payload = png[offset+4:offset+8], png[offset+8:offset+8+size]
            crc = struct.unpack('>I', png[offset+8+size:offset+12+size])[0]
            self.assertEqual(crc, zlib.crc32(kind + payload))
            if kind == b'IHDR':
                self.assertEqual(struct.unpack('>IIBBBBB', payload), (1440, 256, 8, 2, 0, 0, 0))
            if kind == b'IDAT':
                compressed += payload
            offset += size + 12
        raw = zlib.decompress(compressed)
        stride = 1 + 1440 * 3
        self.assertEqual(len(raw), stride * 256)
        self.assertTrue(all(raw[i*stride] == 0 for i in range(256)))
        pixel = lambda y, x: raw[y*stride+1+x*3:y*stride+4+x*3]
        self.assertEqual(pixel(0, 0), bytes((160, 160, 160)))
        self.assertEqual(pixel(254, 1), bytes((160, 160, 160)))
        self.assertEqual(pixel(255, 1), bytes((0, 0, 255)))
        self.assertEqual(pixel(0, 1), bytes((255, 0, 0)))
        self.assertEqual(pixel(253, 1), bytes((128, 0, 127)))
        text = ''.join(svg.itertext())
        for label in ('0.25', '2', 'linear', 'index 0 at bottom', 'positive_subunity',
                      'interpolated display rows', 'unknown bin anchor/exposure'):
            self.assertIn(label, text)

    def test_empty_screened_series_and_constant_wind_render_without_inventing_data(self):
        rows = [dict(self.rows[0], electron_contaminaton=True)]
        empty = ET.fromstring(visualize.goes_svg(screen_goes(rows), {}))
        self.assertFalse(empty.findall('.//s:circle', NS))
        self.assertIn('retained=0', ''.join(empty.itertext()))
        rows[0]['time_tag'] = 'invalid'
        invalid = ET.fromstring(visualize.goes_svg(screen_goes(rows), {}))
        self.assertIn('no valid UTC', ''.join(invalid.itertext()))
        constant = dict(self.wind, original=[[2.0]*1440 for _ in range(256)],
                        summary=dict(self.wind['summary'], numeric_range=[2.0, 2.0]))
        ET.fromstring(visualize.wind_svg(constant, {}))

    def test_goes_public_paths_break_on_exclusions_invalid_times_and_gaps(self):
        svg = ET.fromstring(visualize.goes_svg(self.goes, {}))
        panels = svg.findall('s:g', NS)
        self.assertEqual(len(panels), 4)
        for panel in panels:
            paths = [p for p in panel.findall('s:path', NS) if p.get('style') is None]
            points = panel.findall('s:circle', NS)
            # 0->1, singleton 3, singleton 5, singleton 6 (invalid time in between).
            self.assertEqual(len(paths), 1)
            self.assertEqual(len(points), 3)
            commands = paths[0].get('d').split()
            self.assertEqual(commands[0], 'M')
            self.assertEqual(commands[3], 'L')
            xs = [float(commands[1])] + [float(p.get('cx')) for p in points]
            self.assertAlmostEqual((xs[2]-xs[0]) / (xs[1]-xs[0]), 5/3, places=5)
        text = ''.join(svg.itertext())
        for label in ('W/m²', 'linear', 'missing_minutes', 'excluded', 'UTC', '2026-12-14',
                      'False does not certify full quality'):
            self.assertIn(label, text)


if __name__ == '__main__':
    unittest.main()
