# SPACEFIELD — G0

A personal digital observatory feasibility experiment. Can a laptop retrieve and inspect real electromagnetic observations without dedicated hardware or paid services? This repository contains a one-shot experiment, not a monitoring service.

Start with the [decision](docs/research/G0-feasibility.md), [source inventory](docs/research/source-inventory.md) and [checkpoint](docs/research/checkpoint.md). Read [operating rules](AGENTS.md) before downloading anything.

## Offline G1-B reader

For the authorized descriptive scope, see [G1-A](docs/research/G1-A.md).
From the repository root, first run both G0 `verify` commands below; stop on
any mismatch. Then reproduce the reader summaries without downloads or output files:

```sh
python3 -B -m scripts.scientific .g0 --manifest docs/research/manifest.json
python3 -B -m scripts.scientific .g0/replay --manifest docs/research/replay.json
python3 -B -m unittest discover -s tests -p test_scientific.py -v
```

Public Python API (`from scripts.scientific import ...`):

| Function | Contract |
|---|---|
| `read_snapshot(directory, manifest)` | Explicitly trusted manifest; checks both GOES/Wind sizes, SHA-256, source URLs, HTTP, media types, receipt timestamps and transfer durations before parsing either. Returns `goes`, `wind`, `provenance`. No CHIME file required. |
| `screen_goes(rows)` | Pure screening helper. Returns copied `records` with original fields, UTC, inclusion and reason codes; independent satellite/band `groups` with aligned UTC/screened values, counts, exclusions and ranges. |
| `decode_wind(text, source_url)` | Pure ASCII helper; checks 256 × 1441 finite nonnegative values and archive date. Returns channel × minute `original`, separate `references`, `screened`, `zero_mask`, anchor candidates, empty/partial minutes, nominal UTC grid and numerical summary. |

Only `read_snapshot` performs integrity/provenance checks; the pure helpers are
for already trusted data and synthetic tests. Manifest trust is the caller's
responsibility: use the committed evidence, not a replacement supplied with data.
Snapshots require both expected GOES bands with at least two source records each;
counts include screened-out rows. No fixed length or complete cadence is required.
`screen_goes` also accepts single-band subsets; satellite IDs must be positive integers.
Wind decoding reuses the G0 bounded decoder (4,000,000 bytes, 30 seconds).

GOES excludes true/absent/non-boolean `electron_contaminaton`, invalid times and
missing/nonfinite/nonpositive flux, preserving each original row and reason.
Flux stays W/m²; corrections are not subtracted again. False is not full quality
certification. Missing instants are not synthesized; excluded points are `None`.
Wind keeps positive subunity ratios and positive samples on zero-reference rows.
Zeros become `None` only in the screened layer; empty/partial minutes stay explicit.
Indices are not physical frequencies; UTC is nominal, not measured timing.
Reference units and background estimator remain unresolved; anchor candidates
are not a per-minute sampling mask. No interpolation, calibration, event logic,
frequency drift or cross-instrument comparison is performed.
The CLI prints counts/ranges, interpolation-residual checks, GOES units/quality
caveat and Wind units, time basis, uncertainty and nominal UTC range, not full
arrays; use the API for originals and masks. External observations remain local.

## Local scientific SVG export (G1-C)

Export retained, verified observations offline with the unchanged reader. Each
command requires a **fresh** output directory beneath the repository's ignored
`.g0/`, with an existing parent; existing files/directories and symlink output
paths are rejected. No downloads or additional dependencies are used.

```sh
python3 -B -m scripts.visualize .g0 --manifest docs/research/manifest.json --output .g0/g1c-pilot
python3 -B -m scripts.visualize .g0/replay --manifest docs/research/replay.json --output .g0/g1c-replay
python3 -B -m unittest discover -s tests -p test_visualize.py -v
```

Success exits 0, prints the `wind.svg` then `goes.svg` paths (one per line), and
leaves stderr empty. Rejected inputs exit 1 with `visualize: <reason>` on stderr,
empty stdout and no output writes; argument errors use argparse's exit 2.
Both inputs are validated and both documents rendered before directory creation.
An I/O failure during writing may leave a partial directory; never reuse it.
For a repeatability check, choose another fresh directory: identical inputs produce
byte-identical exports, without embedding the destination or current clock.

Open either SVG directly in an SVG-capable viewer; no server, network, scripts,
external fonts or linked resources are needed. The documents include visible
source URLs, hashes, receipt/transfer metadata, counts, units and limitations.

| Export | Interpretation |
|---|---|
| `wind.svg` | 2020-01-01 nominal UTC × channel index, index 0 at bottom. Embedded lossless 1440 × 256 PNG, one pixel per supplied cell; zeros gray/unknown. Explicit linear relative-ratio min/max colorbar preserves subunity samples; no frequency or absolute calibration. |
| `goes.svg` | Separate satellite/band panels with date ticks, real UTC spacing and independent linear irradiance W/m² axes. Excluded/invalid rows and gaps >60 seconds break curves; isolated samples are points. Coverage counts retained minute slots; missing minutes count absent slots inside each supplied span, separately from exclusions. |

These are descriptive derived exports, **not scientific-quality certification**.
Wind reference units/background, interpolation and nominal timing remain
unresolved; GOES false flags are not full quality control. Dates are intentionally
separate: no alignment, event detection, calibration or cross-instrument inference.
Exports contain metadata, vector curves and embedded raster, not original data
arrays. **Keep real exports ignored/local**: no redistribution of inputs or derived
graphics without checking terms. Synthetic tests validate rendering only, never
scientific access. Human visual inspection, independent review and checkpoint
remain separate gates; this command does not authorize publication or G2.

## Reproduce G0

From the repository root on Linux, use Python 3.11+, GNU `uncompress` (gzip) and, only for acquisition, curl ≥8.4 with streaming `--max-filesize` enforcement. No Python packages, API keys or accounts. Tested on Python 3.14.4 and curl 8.18.0.

```sh
# Offline synthetic tests
python3 -m unittest discover -s tests -v
# Original workstation only: verify retained bytes against committed hashes
python3 -m scripts.acquire verify .g0 --manifest docs/research/manifest.json
python3 -m scripts.acquire verify .g0/replay --manifest docs/research/replay.json
```

For a **new** snapshot, check the cumulative budget first. Reserve 6,000,000 bytes for each invocation, including failures, and record usage in the checkpoint. The cap is 2,000,000 bytes per response, 25 seconds per URL. The script does not track prior manual downloads. Never run this periodically.

```sh
python3 -m scripts.acquire fetch .g0/new
python3 -m scripts.acquire verify .g0/new
```

`fetch` requires a fresh directory, HTTP 200, nonempty bodies and the G0 media types (JSON `application/json`, Wind `application/x-compress`, CSV `text/csv`). It publishes `manifest.json` by atomic rename only after all transfers finish. Failures can leave partial files; do not use them. A manifest records transport success, not scientific validity.

`verify` checks URLs, sizes and SHA-256 before decoding and printing summaries; failures exit nonzero. Wind decoding stops above 4,000,000 output bytes. The verified archive URL supplies the calendar date; its directory year and RAD1 filename must agree. The minute grid is still inferred, not measured timestamps. A local manifest detects accidental changes, not malicious replacement of both data and manifest. The GOES URL rolls forward: compare schema, cadence and units, not hashes across dates. External payloads are not included. See [protocol](docs/research/protocol.md) for the evidence threshold.
