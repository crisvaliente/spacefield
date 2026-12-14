"""Offline G1-A descriptive readers, not calibration or full quality control."""
import argparse
from collections import Counter
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
import math
from pathlib import Path
import re

from scripts.acquire import MEDIA_TYPES, URLS, check
from scripts import validate


def _utc(value):
    if not isinstance(value, str):
        raise ValueError('expected timestamp string')
    instant = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if instant.utcoffset() is None:
        raise ValueError('timestamp needs timezone')
    return instant.astimezone(timezone.utc).isoformat().replace('+00:00', 'Z')


def _finite(value):
    return type(value) in (float, int) and math.isfinite(value)


def screen_goes(rows):
    """Keep every original row; excluded samples become None, never bridged.

    Groups are independent satellite/band series in source order. False flags
    allow descriptive inclusion only, not certification of scientific quality.
    """
    if not isinstance(rows, list) or not rows:
        raise ValueError('expected nonempty GOES array')
    records, groups, previous = [], {}, {}
    for row in rows:
        if (not isinstance(row, dict) or type(row.get('satellite')) is not int
                or row['satellite'] <= 0 or row.get('energy') not in ('0.05-0.4nm', '0.1-0.8nm')):
            raise ValueError('unknown GOES satellite/band schema')
        reasons = []
        try:
            utc = _utc(row.get('time_tag'))
        except ValueError:
            utc = None
            reasons.append('invalid_time')
        key = (row['satellite'], row['energy'])
        if utc is not None:
            instant = datetime.fromisoformat(utc.replace('Z', '+00:00'))
            if key in previous and instant <= previous[key]:
                raise ValueError('GOES times must strictly increase per satellite/band')
            previous[key] = instant
        flag = row.get('electron_contaminaton')
        if flag is True:
            reasons.append('electron_contamination')
        elif flag is not False:
            reasons.append('unknown_electron_flag')
        flux = row.get('flux')
        if not _finite(flux) or flux <= 0:
            reasons.append('invalid_flux')
        record = dict(original=deepcopy(row), utc=utc, included=not reasons, reasons=reasons)
        records.append(record)
        groups.setdefault(key, []).append(record)
    summaries = []
    for (satellite, band), group in groups.items():
        values = [r['original']['flux'] for r in group if r['included']]
        summaries.append(dict(satellite=satellite, band=band, total=len(group),
                              retained=len(values), excluded=len(group)-len(values),
                              reasons=dict(Counter(reason for r in group for reason in r['reasons'])),
                              utc=[r['utc'] for r in group],
                              screened=[r['original']['flux'] if r['included'] else None for r in group],
                              numeric_range=validate.extent(values)))
    return dict(records=records, groups=summaries, units={'flux': 'W/m^2', 'band': 'nm'},
                quality='descriptive screening only; False does not certify full quality')


def decode_wind(text, source_url):
    """Decode supplied ASCII into channel × minute arrays; no frequency mapping.

    Day comes from the checked archive URL, not payload timestamps. References
    stay separate: zero references do not invalidate positive supplied ratios.
    """
    day = validate._wind_date(source_url)
    rows = [list(map(float, line.split())) for line in text.splitlines() if line.strip()]
    if len(rows) != 256 or any(len(r) != 1441 for r in rows):
        raise ValueError('RAD1 requires 256 x 1441 values')
    if any(not math.isfinite(v) or v < 0 for r in rows for v in r):
        raise ValueError('unexpected RAD1 nonfinite or negative value')
    original = [r[:-1] for r in rows]
    references = [r[-1] for r in rows]
    anchors = [i for i, v in enumerate(references) if v > 0]
    counts = [sum(r[t] > 0 for r in original) for t in range(1440)]
    complete = [t for t, n in enumerate(counts) if n == 256]
    residual_count, residual_max = 0, 0.0
    for a, b in zip(anchors, anchors[1:]):
        for i in range(a + 1, b):
            for t in complete:
                expected = ((b-i)*original[a][t] + (i-a)*original[b][t]) / (b-a)
                residual_max = max(residual_max, abs(original[i][t] - expected))
                residual_count += 1
    positive = [v for r in original for v in r if v > 0]
    if sum(n >= 2 for n in counts) < 2 or sum(any(v > 0 for v in r) for r in original) < 2:
        raise ValueError('need multiple usable channels and minutes')
    return dict(channel_indices=list(range(256)), minute_indices=list(range(1440)),
                original=original, references=references, anchor_candidates=anchors,
                screened=[[v if v > 0 else None for v in r] for r in original],
                zero_mask=[[v == 0 for v in r] for r in original],
                empty_minutes=[t for t, n in enumerate(counts) if n == 0],
                partial_minutes=[t for t, n in enumerate(counts) if 0 < n < 256],
                nominal_utc=[(day + timedelta(minutes=t)).strftime('%Y-%m-%dT%H:%M:%SZ')
                             for t in range(1440)],
                time_basis='nominal UT minute convention; unknown bin anchor/exposure',
                units={'samples': 'dimensionless ratio to background',
                       'references': 'unresolved: microvolt/sqrt(Hz) versus millivolt/sqrt(Hz)'},
                uncertainty='interpolated display rows; anchors not simultaneous sampling flags; '
                            'zero meaning unknown; no certified frequency mapping',
                summary=dict(shape=[256, 1440], positive=len(positive),
                             zeros=256*1440-len(positive),
                             positive_subunity=sum(v < 1 for v in positive),
                             anchor_subunity=sum(0 < v < 1 for i in anchors for v in original[i]),
                             numeric_range=validate.extent(positive),
                             complete_minutes=len(complete), interpolation_values=residual_count,
                             interpolation_max_residual=residual_max))


def read_snapshot(directory, manifest):
    """Read GOES/Wind only, using an explicitly trusted manifest (never local default).

    Validate both provenance records and fingerprints before parsing either body.
    The caller owns manifest trust; replacing it and the bodies defeats integrity.
    """
    directory = Path(directory)
    records = json.loads(Path(manifest).read_text())
    for name in ('goes', 'wind'):
        record = records.get(name, {})
        try:
            valid = (record['url'] == URLS[name] and type(record['http']) is int
                     and record['http'] == 200 and record['mime'] == MEDIA_TYPES[name]
                     and type(record['bytes']) is int and record['bytes'] > 0
                     and isinstance(record['sha256'], str)
                     and re.fullmatch('[0-9a-f]{64}', record['sha256'])
                     and _finite(record['seconds']) and record['seconds'] >= 0)
            _utc(record['received'])
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(f'invalid provenance: {name}') from error
        if not valid:
            raise ValueError(f'invalid provenance: {name}')
        check(directory / name, record)
    goes = screen_goes(json.loads((directory / 'goes').read_text()))
    counts = Counter(r['original']['energy'] for r in goes['records'])
    if any(counts[band] < 2 for band in ('0.05-0.4nm', '0.1-0.8nm')):
        raise ValueError('GOES snapshot needs both expected bands with multiple records each')
    wind = decode_wind(validate._wind_text(directory / 'wind'), records['wind']['url'])
    return dict(goes=goes, wind=wind, provenance={n: records[n] for n in ('goes', 'wind')})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--manifest', type=Path, required=True)
    args = parser.parse_args()
    result = read_snapshot(args.directory, args.manifest)
    wind = result['wind']
    groups = [{k: v for k, v in group.items() if k not in ('utc', 'screened')}
              for group in result['goes']['groups']]
    print(json.dumps(dict(goes=groups, goes_units=result['goes']['units'],
                          goes_quality=result['goes']['quality'],
                          wind=dict(wind['summary'], units=wind['units'],
                                    time_basis=wind['time_basis'], uncertainty=wind['uncertainty'],
                                    nominal_range=[wind['nominal_utc'][0], wind['nominal_utc'][-1]],
                                    anchor_candidates=wind['anchor_candidates'],
                                    empty_minutes=wind['empty_minutes'],
                                    partial_minutes=wind['partial_minutes']),
                          provenance=result['provenance']), indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
