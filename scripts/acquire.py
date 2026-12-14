"""One-shot G0 downloads; no redirects, authentication or retries."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

URLS = {
    'goes': 'https://services.swpc.noaa.gov/json/goes/primary/xrays-6-hour.json',
    'wind': ('https://cdaweb.gsfc.nasa.gov/pub/data/wind/waves/'
             'rad1_ascii_compressed/2020/wind_waves_rad1a_20200101.R1.Z'),
    'chime': ('https://assets.chime-frb.ca/catalogs/catalog1/releases/'
              '210806.vFINAL/data/catalog1.210806.vFINAL.csv'),
}


# Restrict fetch to the media types observed in the G0 evidence.
MEDIA_TYPES = {'goes': 'application/json', 'wind': 'application/x-compress', 'chime': 'text/csv'}


def fingerprint(path):
    return {'bytes': path.stat().st_size,
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def check(path, record):
    if any(record[k] != v for k, v in fingerprint(path).items()):
        raise ValueError(f'integrity failure: {path}')


def fetch(directory):
    directory.mkdir(parents=True, exist_ok=False)
    records = {}
    for name, url in URLS.items():
        path = directory / name
        result = subprocess.run([
            'curl', '-q', '-sS', '--max-time', '25', '--max-filesize', '2000000',
            '-o', str(path), '-w', '%{http_code} %{time_total} %{content_type}', url,
        ], capture_output=True, text=True, check=True)
        code, elapsed, mime = result.stdout.split(' ', 2)
        if code != '200':
            raise ValueError(f'{name}: HTTP {code}')
        if mime.partition(';')[0].strip().lower() != MEDIA_TYPES[name]:
            raise ValueError(f'{name}: unexpected content type')
        if not path.stat().st_size:
            raise ValueError(f'{name}: empty response')
        records[name] = dict(url=url, http=int(code), seconds=float(elapsed),
                             mime=mime, received=datetime.now(timezone.utc).isoformat(),
                             **fingerprint(path))
    partial = directory / 'manifest.json.part'
    partial.write_text(json.dumps(records, indent=2) + '\n')
    partial.replace(directory / 'manifest.json')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['fetch', 'verify'],
                        help='fetch once (reserve 6 MB first) or verify offline')
    parser.add_argument('directory', type=Path, help='local snapshot under .g0/')
    parser.add_argument('--manifest', type=Path, help='trusted checksum file for verify')
    args = parser.parse_args()
    if not args.directory.resolve().is_relative_to(Path('.g0').resolve()):
        parser.error('use a directory under .g0/')
    if args.action == 'fetch':
        if args.manifest:
            parser.error('--manifest is only for verify')
        fetch(args.directory)
        return
    from scripts.validate import validate
    records = json.loads((args.manifest or args.directory / 'manifest.json').read_text())
    for name, url in URLS.items():
        if records[name]['url'] != url:
            raise ValueError(f'unexpected source: {name}')
        check(args.directory / name, records[name])
    print(json.dumps({n: validate(n, args.directory / n, source_url=records[n]['url'])
                      for n in URLS},
                     indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
