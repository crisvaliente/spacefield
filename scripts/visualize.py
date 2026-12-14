"""Deterministic offline descriptive SVG exports; no scientific-quality certification."""
import argparse
import base64
from datetime import datetime, timezone
from html import escape
import json
from pathlib import Path
import struct
import subprocess
import sys
import zlib

from scripts.scientific import read_snapshot


WIND_NOTES = [
    'NASA Wind/WAVES RAD1; dimensionless ratio to background; linear scale, no flooring below one.',
    'Channel index only; index 0 at bottom; no certified frequency mapping or absolute calibration.',
    'Zeros masked gray as unknown, not silence; never filled. Reference column is not plotted.',
    'Interpolated rows are not independent bins; anchor candidates are not per-minute sampling flags.',
    'Background estimator unknown; reference units conflict: µV/√Hz versus mV/√Hz (factor 1000).',
    'Nominal UTC convention only: sample times, exposure, bin anchor and simultaneity unknown.',
    'Possible RAD1 undersampling/picket-fence artifacts; no event, drift or cross-instrument inference.',
]
GOES_NOTES = [
    'NOAA SWPC operational GOES XRS one-minute averages, not NCEI science L2.',
    'Irradiance W/m², linear scale; no legacy scaling or second electron-correction subtraction.',
    'Exclude true/absent/non-boolean electron_contaminaton, invalid time and missing/nonfinite/nonpositive flux.',
    'False does not certify full quality; no full quality bitmask. Screening may bias weak-band coverage.',
    'No interpolation: paths break at every excluded/invalid row and gaps >60 seconds; isolated samples are points.',
    'Missing minutes count absent nominal slots within each supplied UTC span, not excluded rows or a promised cadence.',
    'No official flare classification, fluence, plasma diagnostics or cross-instrument alignment.',
]


def _text(x, y, value, **attrs):
    attributes = ' '.join(f'{k}="{escape(str(v), quote=True)}"' for k, v in attrs.items())
    return f'<text x="{x}" y="{y}" {attributes}>{escape(str(value))}</text>'


def _document(title, content, metadata, notes, bottom):
    lines = notes + ['Attribution: ' + title + '; descriptive export, not scientific-quality certification.']
    provenance = metadata['provenance']
    lines += [f'{key}: {value}' for key, value in sorted(provenance.items())]
    # JSON is visible as well as machine-readable; no arrays of source measurements.
    details = {k: v for k, v in metadata.items() if k != 'provenance'}
    def describe(values, prefix=''):
        for key, value in values.items():
            label = f'{prefix}{key}'
            if isinstance(value, dict):
                yield from describe(value, label + ' / ')
            else:
                yield f'{label}: {json.dumps(value, ensure_ascii=False)}'
    lines += list(describe(details))
    footer = ''.join(_text(35, bottom + i*20, line) for i, line in enumerate(lines))
    encoded = escape(json.dumps(metadata, sort_keys=True, ensure_ascii=False, allow_nan=False))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1700" height="{bottom+len(lines)*20+30}" '
            f'viewBox="0 0 1700 {bottom+len(lines)*20+30}">'
            f'<title>{escape(title)}</title><desc>Local descriptive scientific export; provenance and limitations below.</desc>'
            f'<metadata>{encoded}</metadata>'
            '<rect width="100%" height="100%" fill="white"/>'
            '<style>text{font:12px monospace;fill:#111}path{fill:none;stroke:#064eae;stroke-width:1.5}</style>'
            + _text(35, 28, title) + content + footer + '</svg>\n')


def _color(value, low, high):
    fraction = (value-low)/(high-low) if high > low else 0.5
    red = round(255*fraction)
    return bytes((red, 0, 255-red))


def _png(rows, low, high):
    def chunk(kind, payload):
        return (struct.pack('>I', len(payload)) + kind + payload
                + struct.pack('>I', zlib.crc32(kind+payload)))
    raw = b''.join(b'\x00' + b''.join(_color(value, low, high) if value > 0 else b'\xa0\xa0\xa0'
                                    for value in row) for row in reversed(rows))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 1440, 256, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


def wind_svg(wind, provenance):
    """One native raster pixel per supplied minute/channel, zero index at bottom."""
    low, high = wind['summary']['numeric_range']
    raster = base64.b64encode(_png(wind['original'], low, high)).decode('ascii')
    title = f"NASA Wind/WAVES RAD1 — {wind['nominal_utc'][0][:10]} (nominal UTC)"
    content = f'<image x="100" y="70" width="1440" height="256" href="data:image/png;base64,{raster}"/>'
    for index in (0, 64, 128, 192, 255):
        content += _text(55, 70+255-index+4, index)
    content += _text(35, 50, 'Channel index (not frequency); index 0 at bottom')
    for minute in (0, 360, 720, 1080, 1439):
        x = 100+minute+0.5
        content += f'<path d="M {x} 326 L {x} 332"/>'
        content += _text(x-18, 350, f'{minute//60:02}:{minute%60:02}')
    content += _text(600, 375, 'Nominal UTC minute; 1440 × 256 supplied cells')
    for i in range(256):
        value = low+(high-low)*i/255
        content += f'<rect x="{100+i*2}" y="400" width="2" height="18" fill="#{_color(value, low, high).hex()}"/>'
    for i in (0, 64, 128, 192, 255):
        content += _text(100+i*2, 440, f'{low+(high-low)*i/255:.6g}')
    content += _text(650, 415, 'linear relative ratio (dimensionless); min → max; gray = zero/unknown')
    metadata = dict(provenance=provenance, **wind['summary'], units=wind['units'],
                    time_basis=wind['time_basis'], uncertainty=wind['uncertainty'],
                    nominal_range=[wind['nominal_utc'][0], wind['nominal_utc'][-1]],
                    empty_minutes=len(wind['empty_minutes']), partial_minutes=len(wind['partial_minutes']),
                    coverage_minutes=1440-len(wind['empty_minutes']),
                    missing_minutes=len(wind['empty_minutes']), anchor_candidates=len(wind['anchor_candidates']))
    return _document(title, content, metadata, WIND_NOTES, 485)


def _instant(utc):
    return datetime.fromisoformat(utc.replace('Z', '+00:00')).timestamp()


def goes_svg(goes, provenance):
    """Separate satellite/band panels on real UTC and independent linear y scales."""
    content, summaries = '', {}
    groups = sorted(goes['groups'], key=lambda group: (group['satellite'], group['band']))
    for index, group in enumerate(groups):
        top = 95 + index*270
        times = [_instant(utc) for utc in group['utc'] if utc is not None]
        start, end = (min(times), max(times)) if times else (0, 0)
        span = end-start
        ceiling = group['numeric_range'][1] if group['numeric_range'] else 1
        x = lambda t: 100 + (t-start)/span*1440 if span else 820
        y = lambda value: top+160-value/ceiling*160
        label = f"GOES-{group['satellite']} / {group['band']}"
        panel = _text(100, top-30, label + ' — linear irradiance W/m²')
        panel += f'<path style="stroke:#666" d="M 100 {top} L 100 {top+160} L 1540 {top+160}"/>'
        for fraction in (0, 0.5, 1):
            panel += _text(5, y(ceiling*fraction)+4, f'{ceiling*fraction:.3g}')
        for fraction in (0, 0.25, 0.5, 0.75, 1):
            t = start+span*fraction
            stamp = datetime.fromtimestamp(t, tz=timezone.utc)
            panel += _text(x(t)-55, top+183, stamp.strftime('%Y-%m-%d'))
            panel += _text(x(t)-35, top+201, stamp.strftime('%H:%M:%S UTC') if times else 'no valid UTC')
        segments, run, previous = [], [], None
        for utc, value in zip(group['utc'], group['screened']):
            instant = _instant(utc) if utc else None
            if value is None or instant is None or (previous is not None and instant-previous > 60):
                if run:
                    segments.append(run)
                run = []
            if value is not None and instant is not None:
                run.append((x(instant), y(value)))
            previous = instant
        if run:
            segments.append(run)
        for segment in segments:
            if len(segment) == 1:
                px, py = segment[0]
                panel += f'<circle cx="{px:.6f}" cy="{py:.6f}" r="2.5" fill="#064eae"/>'
            else:
                commands = ' '.join(f'{"M" if i == 0 else "L"} {px:.6f} {py:.6f}'
                                    for i, (px, py) in enumerate(segment))
                panel += f'<path d="{commands}"/>'
        # Only metadata/counts, never the original rows or numeric arrays.
        summary = {k: v for k, v in group.items() if k not in ('utc', 'screened')}
        summary.update(utc_span=[datetime.fromtimestamp(t, timezone.utc).isoformat() for t in (start, end)] if times else [],
                       valid_time_records=len(times), invalid_time_records=group['total']-len(times),
                       coverage_minutes=len({int(t//60) for t, v in zip(
                           [_instant(u) if u else None for u in group['utc']], group['screened'])
                                             if t is not None and v is not None}),
                       missing_minutes=(int(end//60)-int(start//60)+1-len({int(t//60) for t in times})) if times else 0)
        summaries[label] = summary
        panel += _text(100, top+225, 'supplied={total}; retained={retained}; excluded={excluded}; '
                       'coverage_minutes={coverage_minutes}; missing_minutes={missing_minutes}'.format(**summary))
        content += f'<g aria-label="{label}">{panel}</g>'
    return _document('NOAA SWPC GOES XRS — separate UTC panels (not aligned with Wind)', content,
                     dict(provenance=provenance, groups=summaries, units=goes['units'], quality=goes['quality']),
                     GOES_NOTES, 95+len(groups)*270)


def _output_path(output):
    output = Path(output)
    absolute = output.absolute()
    root = Path.cwd() / '.g0'
    if not absolute.is_relative_to(root) or absolute == root or not output.resolve().is_relative_to(root.resolve()):
        raise ValueError('output must be inside .g0')
    if any(path.is_symlink() for path in (absolute, *absolute.parents) if path.is_relative_to(root)):
        raise ValueError('output path must not contain symlinks')
    if output.exists():
        raise ValueError('output already exists')
    if not output.parent.is_dir():
        raise ValueError('output parent must exist')
    return output


def export(directory, manifest, output):
    """Validate and render both documents before creating a fresh output directory."""
    output = _output_path(output)
    snapshot = read_snapshot(directory, manifest)
    documents = {'wind.svg': wind_svg(snapshot['wind'], snapshot['provenance']['wind']),
                 'goes.svg': goes_svg(snapshot['goes'], snapshot['provenance']['goes'])}
    output.mkdir()  # Exclusive ownership: no reuse/overwrite, including empty directories.
    for name, document in documents.items():
        with (output / name).open('x', encoding='utf-8', newline='\n') as stream:
            stream.write(document)
    return [output / name for name in documents]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        paths = export(args.directory, args.manifest, args.output)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        print(f'visualize: {error}', file=sys.stderr)
        return 1
    print('\n'.join(map(str, paths)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
