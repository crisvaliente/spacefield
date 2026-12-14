"""Offline G0 checks; ValueError rejects inadequate evidence, not scientific quality."""
import csv
import io
import json
import math
import subprocess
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


def validate(name: str, path: Path) -> dict:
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
        text = subprocess.run(['uncompress', '-c', str(path)], check=True,
                              capture_output=True, text=True, timeout=30).stdout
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
                    time_range=['2020-01-01T00:00:00Z', '2020-01-01T23:59:00Z'],
                    time_basis='inferred from requested 20200101 daily file; 1-minute cadence',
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
