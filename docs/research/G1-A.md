# G1-A — Relative Wind spectra and screened GOES irradiance only

**Decision:** descriptive inspection of the retained products is defensible. Neither native Wind spectra nor fully quality-controlled GOES observations can be recovered from these files alone. Stop here; G1-B requires a separate decision.

Baseline: clean `research/g0` at `45e88d4e1721b9111605b8d5a292372222692fe6`. [G0](G0-feasibility.md), [inventory](source-inventory.md) and [G0-H](checkpoint.md) remain historical evidence. Both [pilot](manifest.json) and [repeat](replay.json) passed offline verification (six bodies, including CHIME for integrity only). Wind is byte-identical; GOES windows overlap by 357 minutes with identical records in the overlap. These are not independent replicates. No acquisition of observations, alignment or correlations.

## Wind/WAVES RAD1 — 2020-01-01

**Primary evidence.** NASA's [One Minute Averages](https://spdf.gsfc.nasa.gov/pub/data/stereo/documents/websites/solar-radio/wind/one_minute_doc.html) explicitly covers compressed ASCII, unlike the primarily IDL description in the [SPDF README](https://cdaweb.gsfc.nasa.gov/pub/data/wind/waves/00readme.txt) §B. Compare [receiver specifications](https://spdf.gsfc.nasa.gov/pub/data/stereo/documents/websites/solar-radio/wind/instrument.html) and the team's [WAVESDSP](https://cdaweb.gsfc.nasa.gov/pub/data/wind/waves/wavesdsp.pro) lines 52–57, 161–190. Display conventions are not calibration metadata.

| Topic | Documentation and measurement | Interpretation / unresolved |
|---|---|---|
| Grid | Receiver: 256 channels, 20–1040 kHz, 3 kHz bandwidth. Display: `20 + 4i` kHz for zero-based i. README says logarithmic. ASCII has no frequency vector. | Linear is the stronger **display hypothesis**, not a certified mapping. Bandwidth is not spacing. Uneven reference indices could explain the log description; not proven. Use channel index. |
| Time | Each of 256 rows has 1440 minute averages then one background (`1440(1x,f8.3),1e10.3`). Display slices minutes by hour. No timestamps in payload. | Day from verified filename; minute 0–1439, nominal 00:00–23:59 UT by convention only. Unknown bin anchor, sample times, exposure and simultaneity. The team warns of picket-fence artifacts below ~150 kHz from undersampling in RAD1 plots; not evidence of periodic emission. |
| Scale | Team: dimensionless ratio to background, reference in **µV/√Hz**. README: daily minimum, **mV/√Hz**. Positive references 0.048–0.338. Of 364,294 positive samples (0.290–12.576), 1,603 are below one, **1,051 on reference rows**. | Prefer the ASCII guide for relative semantics; a literal minimum of those same samples fails even without interpolated rows. Estimator unknown; unit conflict is ×1000. WAVESDSP floors values below 1 before `20 log10`; this loses information, not a missing-value rule. Preserve positive subunity values. |
| Interpolation | Team: LIST mode interpolation, background entries only for actually sampled frequencies. 32 positive references, 224 zeros. In 1,423 complete minutes, all 318,752 interior values fit linear interpolation in row index between adjacent positive-reference rows (max absolute residual 0.000968 rounded; ASCII step 0.001). | Strong evidence for interpolated rows, not a per-minute sampling mask or proof of algorithm. Treat 32 as anchor candidates, not guaranteed simultaneous measurements. Zero reference does **not** invalidate positive display samples. |
| Sample zeros | 4,346 = 14 × 256 + 3 × 254. Partial minute 212 retains indices 196,255; 445 and 952 retain 0,8. Reference column excluded. | Gaps or incomplete sweeps plausible; no explicit zero sentinel established. Mask zeros as unknown, distinguish partial from empty minutes. Never fill, bridge or interpret as silence. |

**Allow:** index × minute heatmap of supplied positive ratios with gap mask and interpolation legend, coverage counts, and descriptive traces on labeled anchor candidates. **Block:** calibrated amplitude or power, physical frequency drift, narrowband identification, independent-bin statistics, exact onset timing, automatic burst claims or cross-day normalization. Require product-specific channel/time metadata, sampling flags, background algorithm and resolved units before quantitative use.

## GOES-18 XRS — operational SWPC JSON

[SWPC product](https://www.spaceweather.gov/products/goes-x-ray-flux) describes one-minute averages and possible calibration/eclipse dropouts. [SWPC flare units](https://www.spaceweather.gov/phenomena/solar-flares-radio-blackouts) and the [NOAA XRS L2 guide](https://data.ngdc.noaa.gov/platforms/solar-space-observing-satellites/goes/goes16/l2/docs/GOES-R_XRS_L2_Data_Users_Guide.pdf) (6 Oct 2026, §§1–4, Tables 3–4) support irradiance in W/m², not spectral density. JSON carries bands in nm, not flux units. Do not apply legacy scaling.

**Distinction:** NCEI science L2 is not this operational endpoint. L2 distinguishes good, eclipse, bad and interpolated status from valid/invalid, interpolated, decaying and significant electron corrections. Significant means roughly >50% of observed signal; exact threshold belongs to file metadata. The JSON has only `electron_contaminaton` (exact spelling) as an explicit quality indicator, no full bitmask or constituent counts. False does not certify science quality.

**Measured:** 358 consecutive UTC `time_tag`s per snapshot, 60 s spacing, both bands present, all fluxes positive. Pilot 2026-12-13 21:46 through Dec 14 03:43; repeat shifted +1 minute. No inference of 360 expected valid samples or subminute timing.

| Band | Pilot true / retained | Repeat true / retained |
|---|---:|---:|
| A 0.05–0.4 nm | 63 / 295 | 62 / 296 |
| B 0.1–0.8 nm | 0 / 358 | 0 / 358 |

`flux ≈ observed_flux − electron_correction` (maximum absolute residual 3.411 × 10⁻¹³ W/m² rounded). Across both snapshots, largest unflagged correction fraction 0.496853, smallest flagged 0.508770. **Hypothesis:** consistent with the L2 significant flag; neither equivalence nor the exact boundary is established. Do not derive a replacement flag or subtract twice.

**Policy, not a NOAA mandate:** retain original fields; show flagged points only in a separate quality layer. Exclude true, absent or non-boolean flags, invalid times, missing/nonfinite or nonpositive flux from the primary descriptive series, by satellite and band. Report exclusions; don't discard B because A failed. Never interpolate gaps. Allow separate UTC curves, coverage and screened per-band ranges with denominators. Screening disproportionately removes weak A values here; no unbiased population inference. Block official flare detection/classification, precision fluence, plasma diagnostics and claims of full quality until operational schema, sample coverage and status metadata are verified. No cross-instrument analysis: different years.

## Offline reproduction

Run the two `verify` commands in the [README](../../README.md) first; stop on any mismatch. Only for these hash-verified local bytes, from repository root (Python 3, GNU gzip):

```python
import json, subprocess
from collections import Counter
from pathlib import Path

rows = [list(map(float, line.split())) for line in
        subprocess.check_output(['gzip', '-dc', '.g0/wind']).splitlines()]
k = [i for i, r in enumerate(rows) if r[-1] > 0]
t = list(zip(*rows))[:-1]
print(k, Counter(v.count(0) for v in t))
print([(j, [i for i,x in enumerate(v) if x]) for j,v in enumerate(t) if 0 in v])
print(Counter(i in k for i,r in enumerate(rows) for x in r[:-1] if 0 < x < 1))
full = [v for v in t if 0 not in v]
e = [abs(v[i] - ((b-i)*v[a]+(i-a)*v[b])/(b-a))
     for a,b in zip(k,k[1:]) for i in range(a+1,b) for v in full]
print(len(e), max(e))

pilot, repeat = [json.loads(Path(p, 'goes').read_bytes()) for p in ('.g0','.g0/replay')]
print(pilot[2:] == repeat[:-2])
for data in (pilot, repeat):
    print(Counter((x['energy'], x['electron_contaminaton']) for x in data))
    print(max(abs(x['observed_flux']-x['electron_correction']-x['flux']) for x in data))
    for flag in (True, False):
        group = [x for x in data if x['electron_contaminaton'] is flag]
        f = [x['electron_correction']/x['observed_flux'] for x in group]
        print(flag, min(f), max(f))
```

## G1-B proposal only

One offline, read-only summary on the verified pilot, repeat as a regression check. Emit Wind indices, relative values, anchor candidates and separate zero/partial masks; GOES UTC, satellite, band, original fields and reason-coded inclusion. Acceptance: reproduce the tables and interpolation residual above, test absent flags and gaps synthetically, reject hash drift. No UI, acquisition or event logic. Require human approval before starting.

## Documentation ledger — 2026-12-14 UTC

Reuse [discovery](discovery.tsv) IDs 9, 20, 21, 26, 28 (G0 lacks per-request UTC). New documentation only: **3,186,438** body bytes including two redirects and a 404; cumulative **6,246,446**, remaining **93,753,554**. This supersedes only the budget figure in the G0 checkpoint. Local `.g0/g1a/`, no payload redistribution. UTC start, URL, HTTP, bytes, seconds, optional redirect, SHA-256, filename:

```text
2026-12-14T04:19:54Z https://solar-radio.gsfc.nasa.gov/wind/data_products.html 301 305 0.689567 https://spdf.gsfc.nasa.gov/pub/data/stereo/documents/websites/solar-radio/wind/data_products.html 6c4aa14211ed4a29a10173dfcfccec19fe1c17ad1938606408b25df45520067f  data_products.html
2026-12-14T04:19:54Z https://www.swpc.noaa.gov/products/goes-x-ray-flux 301 261 1.404565 https://www.spaceweather.gov/products/goes-x-ray-flux d318632ce64767a3732215fce4fdecadc123c351d5b5f8c73547b339a876a0a9  goes-x-ray-flux
2026-12-14T04:19:56Z https://www.ncei.noaa.gov/products/goes-r-extreme-ultraviolet-and-xray-irradiance-sensors 404 29377 2.264588  b20d45579d278f3140e605cb125e1ac9670c86890993c4364cb29620a97a4f8f  goes-r-extreme-ultraviolet-and-xray-irradiance-sensors
2026-12-14T04:20:18Z https://spdf.gsfc.nasa.gov/pub/data/stereo/documents/websites/solar-radio/wind/one_minute_doc.html 200 10954 0.595702  10aae7624e3f4909398d66c61d788fbdb32bb2f8aedb5aabcbe8d9952ee96a32  one_minute_doc.html
2026-12-14T04:20:18Z https://data.ngdc.noaa.gov/platforms/solar-space-observing-satellites/goes/goes16/l2/docs/GOES-R_XRS_L2_Data_Users_Guide.pdf 200 3128101 5.269895  201d52514c35be7cbd830c8a8ca63e0e8963db5226605a6107f3d7f8858688cb  GOES-R_XRS_L2_Data_Users_Guide.pdf
2026-12-14T04:20:48Z https://spdf.gsfc.nasa.gov/pub/data/stereo/documents/websites/solar-radio/wind/instrument.html 200 17440 0.784538  eea358046a56d0134d71b69c5ad972edb151b61de85d93d03f035182f080e147  instrument.html
```

## Independent offline review

A separate read-only verifier endorsed the restrictions for descriptive inspection only. It independently verified both manifests, six observation hashes and discovery IDs 9/20/21/26/28, recounted zeros, subunity values and flags, and found the A flags contiguous through 22:48 UTC. It confirmed the grid and unit conflicts. It did not authenticate the new NASA page independently, review the L2 guide or recompute the interpolation residual. The author checked all six new bodies against the transfer ledger; this verifies local consistency, not independent source authentication. No synthetic tests rerun: documentation only, no changes to acquisition or validation.
