# G1-C — Local descriptive visualization

Baseline: published G1-B `d157862`; [G1-A scientific restrictions](G1-A.md) remain binding. Use the trusted retained observations through the unchanged G1-B readers. Static SVG exports are local products, not calibrated measurements. No server, acquisition, event detection, cross-source comparison or G2.

## Reuse and publication boundary

Reviewed retained primary policies offline, verifying size and SHA-256 against [discovery](discovery.tsv): ID 10, https://www.weather.gov/disclaimer (41,679 bytes, SHA-256 `c08c1597ebd52b31e3ba749f76d2217c290dcd16dc894cb4c109655566ecbbd1`); ID 24, https://spdf.gsfc.nasa.gov/data_use_policy.html (21,687 bytes, `0a958b334e8a785e5c7c88b9b0fc69350e9aa3eb60b4b83533f7850ad93a6210`). Original retrieval timing is in discovery; per-request UTC was not recorded in G0. No new documentation downloads.

NWS says public domain unless specifically noted, without ownership claims, implied endorsement or altered work presented as official. SPDF defaults to public domain/CC0 unless otherwise noted and requests scholarly citation of original authors. These general policies do not prove absence of product-specific exceptions. Attribute NOAA/NWS SWPC and NASA SPDF / Wind-WAVES investigators; label plots as unofficial descriptive transformations, with no logos. **This delivery publishes code/tests/docs only.** Originals, generated plots and browser screenshots remain ignored under `.g0/`; no redistribution approval or blanket license conclusion is inferred. Check dataset-specific exceptions and citations again before any later graphic publication.

Budget unchanged: 6,246,446 body bytes cumulative, 93,753,554 remaining. Local rendering is not a data acquisition. A clone lacks the observations and derived exports. G2 requires separate human authorization.

## Reproduce and inspect locally

```
python3 -B -m unittest discover -s tests -v
python3 -B -m scripts.visualize .g0 --manifest docs/research/manifest.json --output .g0/plots-pilot
python3 -B -m scripts.visualize .g0/replay --manifest docs/research/replay.json --output .g0/plots-replay
```

Choose fresh output directories: existing destinations are refused. Open `wind.svg` and `goes.svg` directly in a browser, no server required. Each SVG is self-contained. The exporter writes only below ignored `.g0/` and validates/renders before creating its destination. An I/O failure while writing may leave a partial directory; do not treat that as a complete export. Existing exports are never overwritten. Input manifests must be trusted and input files stable.

Parent regression passed **29/29** tests in 3.910 s. Synthetic fixtures test rendering only; scientific evidence comes from both retained snapshots. Re-rendered both real exports in memory and matched stored bytes. SHA-256:

| Export | Pilot `.g0/g1c-pilot/` | Repeat `.g0/g1c-replay/` |
|---|---|---|
| wind.svg | b9431b6054fee038ef274fb6a816934bfb44956b871478a2518b6cd97738febc | a1d745e49bc26b16d085720a1929be0204ac602641f43b30702429a726d28582 |
| goes.svg | d9452bda7d9dafe0b2ba05c614ea2b960d2caf55c6431e71606e8e88abb5e021 | cf87e75065abdfcf7ea93659ef0983ad34b99cd876382ecd4a0b3ecc939c98f0 |

Wind scientific pixels match between snapshots; receipts differ, hence SVG hashes differ. GOES snapshots overlap, not independent replicates. No build timestamps are embedded. Metadata, parser/renderer version, floating-point formatting and zlib runtime can affect cross-environment byte reproducibility; hashes above apply to this checkout/runtime.

Visual inspection: rendered actual pilot SVGs with installed Firefox headless at 1700×1500, read the resulting local PNGs, checked legible axes/units/colorbar/caveats, separate dates and complete provenance footer. Wind index 0 is below 255, gray gap stripes are distinct from low ratios, color range 0.29–12.576 is linear (no calibrated power). GOES has separate band panels, A's excluded initial interval remains blank, B remains present, and individual y-scales are labeled. This inspection does not establish calibration or event identification. Initial renderer probes failed because the browser could not access its temporary profile; using a project-local ignored profile resolved it without changing security settings. No renderer dependency added to export code.

## Independent review and delivery evidence

Independent read-only review passed S1–S6/S9 and completed S7: 29/29 tests (3.926 s), all 368,640 Wind pixels checked against original ratios and masks in each export, every GOES vertex checked against screened values, all four SVGs exactly regenerated, and pilot images visually inspected. Repeat plots were checked numerically/XML, not visually. General reuse policies matched retained hashes. No severe scientific blockers. Input hashes establish integrity, not independent source authentication.

Implementation commit: `dc0fe1cb0fc8536fb12f267c9069268091aefc4b`, separate from G1-B. Native review first approved the workspace (`review-4d09860aee8eafea`), then required a distinct committed-range review against `d157862`; that review also closed approved and acknowledged (`review-0cf8be579bfd142c`). Both used readability/reliability and returned no findings. Native tier high was triggered by a `shell_process` signal; the new module only imports subprocess to catch an exception and starts no additional processes. Existing reader decomposition remains unchanged. Both acknowledgements consumed their respective authority; neither is publishing permission.

Parent audit passed: intended text-only code/tests/docs, no tracked data/SVG/PNG, no suspected credential patterns, clean whitespace, unchanged existing reader/evidence bytes and Git object integrity. The final follow-up changes only this checkpoint and ODD closure notes; no source changes after the reviewed implementation. No shared contracts modified, so differential old-command testing is not applicable. Risk: none; native high tier was handled separately as above. No merge or G2.
