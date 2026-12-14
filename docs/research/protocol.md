# G0 — preflight

**Facts before implementation:** empty Git history; Python 3.14 and curl available; no local CDF/HDF5 Python stack detected. No endpoint assumed live.

**Hypothesis:** anonymous public products suffice for local replay without an antenna or paid compute. **Critical uncertainty:** can we decode numeric measurements indexed by both observation time and physical frequency, with units and missing-value conventions? A plot, catalog or list of files is not evidence of that.

**Minimum experiment:** request a short GOES XRS series and a small Wind/WAVES slice. Require multiple ordered instants in a band, and multiple usable frequency bins at multiple instants respectively. Check CHIME separately; report the actual product reached. Record HTTP outcome, elapsed time, UTC, bytes and SHA-256; retain bodies only locally. Validate offline. Synthetic fixtures test the validator, not scientific access.

**Unknowns:** network policy, redistribution, archive coverage, clock/cache bias, quality flags and service stability. One request cannot establish uptime, publication latency or scientific accuracy. Stop before 100,000,000 cumulative downloaded bytes including discovery; no polling, credentials or uploads. A failed core experiment means no GO on evidence alone. Human review gates G1.
