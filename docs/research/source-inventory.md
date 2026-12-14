# G0 source inventory — 2026-12-14 UTC

All three exact HTTPS GETs returned 200 twice without accounts, keys or redirects. No rate guarantee or permission to poll inferred. These are processed products, not raw voltages. Timestamps below use the workstation clock; not independently synchronized. See [pilot](manifest.json) and [second acquisition](replay.json) for URLs, receipt times, MIME, body sizes and SHA-256. [Discovery](discovery.tsv) records documentation, redirects and failures by ID, including checksums of error bodies. No external data included.

| Product | Pilot bytes | Transfer seconds, pilot / second | Classification |
|---|---:|---:|---|
| [GOES XRS](https://services.swpc.noaa.gov/json/goes/primary/xrays-6-hour.json) | 163700 | 1.410101 / 0.926159 | Solar time series verified |
| [Wind RAD1](https://cdaweb.gsfc.nasa.gov/pub/data/wind/waves/rad1_ascii_compressed/2020/wind_waves_rad1a_20200101.R1.Z) | 451566 | 1.194801 / 1.187961 | Spacecraft dynamic spectrum verified |
| [CHIME/FRB Catalog 1](https://assets.chime-frb.ca/catalogs/catalog1/releases/210806.vFINAL/data/catalog1.210806.vFINAL.csv) | 221007 | 1.577490 / 1.443426 | Catalog verified; numeric burst spectrum pending |

## NOAA SWPC — GOES-18 XRS

- **Measured:** 716 JSON objects, 358 distinct UTC `time_tag` values from 2026-12-13 21:46 through 2026-12-14 03:43. All 357 consecutive steps were 60 s. Two `energy` bands per instant: 0.05–0.4 and 0.1–0.8 nm. Pilot `flux` across both: 4.099e-9 to 5.299e-6 W/m². Not a continuous spectrum.
- **Interpretation:** [SWPC product](https://www.spaceweather.gov/products/goes-x-ray-flux) describes one-minute averages; [flare documentation](https://www.spaceweather.gov/phenomena/solar-flares-radio-blackouts) supplies flux units, not embedded in JSON. `observed_flux` and `electron_correction` are distinct fields. 63 short-band rows flagged `electron_contaminaton` (actual spelling); counts include these, not science-quality screening. Calibration and eclipse gaps are possible. Monitor schema and satellite identity before comparing windows.
- **Freshness:** last timestamp 216 s before pilot receipt; includes averaging, cache and clock effects. Second window advanced 60 s; do not expect identical bytes. Not an SLA.
- **Reuse:** [NWS disclaimer](https://www.weather.gov/disclaimer): public domain unless noted; credit NOAA/NWS SWPC, no ownership, endorsement or presentation of alterations as official. Check exceptions before redistribution.

## NASA SPDF / CDAWeb — Wind/WAVES RAD1

- **Route:** HAPI info and catalog timed out at 18 s each (IDs 3–4); no conclusion about global availability or dataset ID. [Direct archive](https://cdaweb.gsfc.nasa.gov/pub/data/wind/waves/rad1_ascii_compressed/2020/) worked. This is a historical file, not a live feed. Publication delay unknown.
- **Measured:** UNIX compress `.Z`, whitespace ASCII after decoding. 256 channel rows × 1441 fields. First 1440 columns: 368640 samples, 364294 positive (0.290–12.576), 4346 zeros excluded conservatively; 1426 minute bins with at least two positive channels. Last column: 32 positive references (0.048–0.338) and 224 zeros, not another instant.
- **Inferred axes:** [mission README](https://cdaweb.gsfc.nasa.gov/pub/data/wind/waves/00readme.txt) and [one-minute products](https://spdf.gsfc.nasa.gov/pub/data/stereo/documents/websites/solar-radio/wind/data_products.html) support a daily grid. Date from filename; 00:00–23:59 UTC on 2020-01-01 assumed, not embedded timestamps. Nominal band 20–1040 kHz. README describes multiples of daily minimum and reference in mV/√Hz for the binary family. ASCII layout is consistent, but 1603 positive ratios below one caution against interpreting this as the literal sample minimum. Zero semantics unverified. Do not reconstruct absolute amplitudes.
- **Independence:** NASA describes ~32 channels monitored simultaneously, the rest interpolated. README says logarithmic spacing; [official display routine](https://cdaweb.gsfc.nasa.gov/pub/data/wind/waves/wavesdsp.pro) lines 52–57 uses a linear 4 kHz step. Retain channel index, not an asserted precise frequency per bin. Resolve with instrument metadata before quantitative work.
- **Reuse:** [SPDF policy](https://spdf.gsfc.nasa.gov/data_use_policy.html) defaults to public domain/CC0 with exceptions. Acknowledge SPDF and Wind/WAVES investigators; check applicable PI and dataset citation before publication.

## CHIME/FRB — extragalactic candidate

- **Measured:** [Catalog 1](https://chime-frb.ca/catalogs/catalog1) release `210806.vFINAL`, CSV, 600 rows × 55 fields, 536 distinct `tns_name` values. Rows include components (`sub_num`); not 600 independent bursts. `mjd_400` (topocentric UTC at 400.19 MHz per catalog metadata, rounded to 400 MHz on the event page) range 58324.7498032059–58665.9389301907 days; `dm_fitb` 103.396–3038.058 pc cm⁻³. Flux in Jy and fluence in Jy ms; three extreme lower-bound notes each. Keep uncertainties, notes and missing sentinels distinct from measurements.
- **Boundary:** [FRB20180725A](https://chime-frb.ca/catalogs/catalog1/FRB20180725A) gives arrival at 400 MHz (2018-07-25 17:59:42.997 UTC) and links a waterfall PNG. Neither the plot nor the CSV proves access to a numeric intensity array or an individual host distance. Release latency unknown. Legacy paths redirected or returned 404; use release URLs, not scraped tables.
- **Reuse:** public download; credit CHIME/FRB Collaboration, [dataset DOI](https://doi.org/10.11570/21.0007) and [catalog paper](https://arxiv.org/abs/2106.04352) as requested by the catalog. Explicit redistribution rights not established from the inspected pages. No republication.
