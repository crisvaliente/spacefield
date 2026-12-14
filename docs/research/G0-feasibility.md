# CONDITIONAL GO — human decision required before G1

**The access criterion passed.** On 2026-12-14 UTC two anonymous acquisitions produced a solar time series and a numeric spacecraft radio spectrum that could be verified locally without network access. This proves retrieval and structural interpretation of selected processed products, not instrument calibration, real-time availability or a common astrophysical event.

| Question | Evidence | Conclusion |
|---|---|---|
| Can we sample solar emission? | GOES-18 XRS, 358 consecutive minutes × 2 passbands | Yes; 63 flagged pilot records |
| Is there a numeric 2D observation? | Wind RAD1, 1440 minutes × 256 channel positions after removing the reference column | Yes; interpolated, not 256 independent receivers |
| Do we have extragalactic radio data? | 536 distinct CHIME/FRB burst identifiers in a derived catalog | Catalog yes; numeric event spectra pending |

See [preflight](protocol.md), [inventory and interpretation](source-inventory.md), [pilot](manifest.json), [repeat](replay.json) and [checkpoint](checkpoint.md). Wind and CHIME were byte-identical between runs. GOES changed as the window rolled. The observations span different years: no coincidence or causal inference is possible.

## Costs and decision conditions

- No hardware purchase, data subscription, cloud deployment or paid API. Existing machine, connectivity and analyst time are not free resources. Two rounds used 836273 and 836277 body bytes respectively; discovery added 1387458. Sequential transfer times totaled ~4.18 s and ~3.56 s, excluding research, failed probes and local decoding. No uptime, ongoing storage or processing-rate estimate from two samples.
- **Recommended G1 only if approved:** one manually initiated local import and offline inspection for GOES and this fixed Wind day. Preserve raw bytes locally, hashes, timestamps, quality fields and channel indices. Keep CHIME as a separate catalog reference. Do not spend effort on live ingestion, visualization infrastructure or cross-source correlation yet.
- **Before quantitative use:** resolve RAD1 grid, timestamp convention, zeros and normalization against a calibrated reference. Establish a GOES flag policy. Before accepting new compressed inputs, bound decoded memory, tie date to metadata and test transfer failures. Check source-specific terms before sharing anything beyond metadata. If independent native channels or extragalactic dynamic spectra are mandatory for G1, defer that scope.

The [reproduction commands](../../README.md) operate on local snapshots or a separately budgeted fresh acquisition. Exact replay of the historical GOES window requires retained bytes. No G1 activity is authorized by this report.
