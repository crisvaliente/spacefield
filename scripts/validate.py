"""Offline G0 checks; ValueError rejects inadequate evidence, not scientific quality."""
import csv
import io
import json
import math
import os
import re
import selectors
import subprocess
import time
from datetime import datetime
from pathlib import Path


def number(value):
    try:
        value = float(value) if not isinstance(value, bool) else math.nan
        return value if math.isfinite(value) and value != -9999 else None
    except (ValueError, TypeError):
        return None


def extent(values):
    return [min(values), max(values)] if values else None


WIND_MAX_BYTES = 4_000_000
WIND_TIMEOUT = 30


def _wind_text(path: Path) -> str:
    """Bound decompressed bytes and the entire child lifetime, including EOF/exit."""
    args = ['uncompress', '-c', str(path)]
    deadline = time.monotonic() + WIND_TIMEOUT
    child = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

    def remaining():
        seconds = deadline - time.monotonic()
        if seconds <= 0:
            raise subprocess.TimeoutExpired(args, WIND_TIMEOUT)
        return seconds

    try:
        output = bytearray()
        os.set_blocking(child.stdout.fileno(), False)
        with selectors.DefaultSelector() as selector:
            selector.register(child.stdout, selectors.EVENT_READ)
            while True:
                if not selector.select(remaining()):
                    raise subprocess.TimeoutExpired(args, WIND_TIMEOUT)
                try:
                    chunk = os.read(child.stdout.fileno(),
                                    min(65536, WIND_MAX_BYTES + 1 - len(output)))
                except BlockingIOError:
                    continue
                if not chunk:
                    break
                output.extend(chunk)
                if len(output) > WIND_MAX_BYTES:
                    raise ValueError('RAD1 decompressed output exceeds 4,000,000 bytes')
        code = child.wait(timeout=remaining())
        if code:
            raise subprocess.CalledProcessError(code, args)
        return output.decode('ascii')
    except BaseException:
        child.kill()
        child.wait()
        raise
    finally:
        child.stdout.close()


def _wind_date(source_url):
    match = re.fullmatch(
        r'https://cdaweb\.gsfc\.nasa\.gov/pub/data/wind/waves/'
        r'rad1_ascii_compressed/([0-9]{4})/wind_waves_rad1a_([0-9]{8})\.R1\.Z',
        source_url or '')
    if not match or match[1] != match[2][:4]:
        raise ValueError('expected RAD1 source URL with matching directory year')
    return datetime.strptime(match[2], '%Y%m%d')


def validate(name: str, path: Path, *, source_url: str | None = None) -> dict:
    if name == 'goes':
        rows = json.loads(path.read_text())
        if not isinstance(rows, list) or not rows:
            raise ValueError('expected nonempty XRS row array')
        groups, times, values, usable = {}, set(), [], {}
        for row in rows:
            time = datetime.fromisoformat(row['time_tag'].replace('Z', '+00:00'))
            if time.utcoffset() is None:
                raise ValueError('timestamp must include timezone')
            band = row['energy']
            if band not in ('0.05-0.4nm', '0.1-0.8nm'):
                raise ValueError('unknown XRS band')
            key = (row['satellite'], band)
            if key in groups and time <= groups[key]:
                raise ValueError('instants must be strictly ordered per satellite/band')
            groups[key] = time
            times.add(time)
            value = number(row.get('flux'))
            if value is not None and value >= 0:
                values.append(value)
                usable.setdefault(key, set()).add(time)
        if not any(len(v) >= 2 for v in usable.values()):
            raise ValueError('need multiple usable ordered instants in a band')
        return dict(product='processed XRS irradiance', shape=[len(times), len(groups)],
                    rows=len(rows), time_range=[t.isoformat() for t in (min(times), max(times))],
                    units={'flux': 'W/m^2', 'band': 'nm'}, useful=len(values),
                    bands=sorted({key[1] for key in groups}),
                    electron_contamination=sum(r.get('electron_contaminaton') is True for r in rows),
                    missing=len(rows)-len(values), numeric_range=extent(values))
    if name == 'wind':
        day = _wind_date(source_url)
        text = _wind_text(path)
        rows = [line.split() for line in text.splitlines() if line.strip()]
        if len(rows) != 256 or any(len(row) != 1441 for row in rows):
            raise ValueError('RAD1 requires 256 channel rows x 1441 values')
        rows = [[number(v) for v in row] for row in rows]
        good = lambda v: v is not None and v > 0
        values = [v for row in rows for v in row[:-1] if good(v)]
        instants = sum(sum(good(row[i]) for row in rows) >= 2 for i in range(1440))
        channels = sum(sum(good(v) for v in row[:-1]) >= 2 for row in rows)
        if instants < 2 or channels < 2:
            raise ValueError('need multiple usable channels at multiple instants')
        background = [row[-1] for row in rows if good(row[-1])]
        return dict(product='processed RAD1 spectrum (includes interpolated channels)',
                    shape=[1440, 256], stored_shape=[256, 1441],
                    time_range=[day.strftime('%Y-%m-%dT00:00:00Z'),
                                day.strftime('%Y-%m-%dT23:59:00Z')],
                    time_basis=f'inferred from requested {day:%Y%m%d} daily file; 1-minute cadence',
                    frequency_range=[20, 1040], frequency_mapping='nominal endpoints only',
                    units={'frequency': 'kHz', 'samples': 'multiple of daily minimum',
                           'background': 'mV/sqrt(Hz)'}, useful=len(values),
                    usable_instants=instants, usable_channels=channels,
                    missing=1440*256-len(values),
                    zeros=sum(v == 0 for row in rows for v in row[:-1]),
                    missing_convention='nonfinite, -9999 and nonpositive excluded; zero meaning unconfirmed',
                    numeric_range=extent(values), background_range=extent(background),
                    background_missing=256-len(background))
    if name == 'chime':
        reader = csv.DictReader(io.StringIO(path.read_text()))
        units = {'mjd_400': 'MJD days', 'dm_fitb': 'pc/cm^3', 'flux': 'Jy', 'fluence': 'Jy ms'}
        if not reader.fieldnames or not set(units).union({'tns_name'}) <= set(reader.fieldnames):
            raise ValueError('expected Catalog 1 columns')
        rows = list(reader)
        if not rows or any(None in r or None in r.values() or not r['tns_name'] for r in rows):
            raise ValueError('empty or malformed catalog')
        values, missing, limits = {}, {}, {}
        for key in units:
            cells = [r[key].strip() for r in rows]
            limits[key] = sum(c.startswith(('<', '>')) for c in cells)
            values[key] = [v for c in cells if (v := number(c)) is not None]
            missing[key] = len(rows)-len(values[key])-limits[key]
        if not values['mjd_400']:
            raise ValueError('catalog has no usable arrival times')
        return dict(product='catalog, not dynamic spectrum', shape=[len(rows), len(reader.fieldnames)],
                    bursts=len({r['tns_name'] for r in rows}), time_range=extent(values['mjd_400']),
                    units=units, useful={k: len(v) for k, v in values.items()}, missing=missing,
                    inline_limits=limits,
                    extreme_lower_bound_notes={k: sum('extreme lower bound' in r.get(k+'_notes', '').lower()
                                                     for r in rows) for k in ('flux', 'fluence')},
                    numeric_range={k: extent(v) for k, v in values.items()})
    raise ValueError(f'unknown product: {name}')
