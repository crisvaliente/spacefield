# G1-B — Offline descriptive import only

G1-A is a separate published baseline (`8797773`, parent `45e88d4`). Its [scientific limits and ledger](G1-A.md) still apply. No new instrument or documentation downloads: 6,246,446 body bytes cumulative, 93,753,554 remaining. No G1-C authorization.

Use the [README](../../README.md) commands with the committed [pilot](manifest.json) and [repeat](replay.json) manifests and unchanged local files. A clone alone lacks the observations. Trust the manifests and keep inputs stable while reading; this is not authentication against replacement or concurrent modification. No CHIME input required for G1-B.

| Offline check | Pilot | Repeat |
|---|---:|---:|
| GOES-18 A retained / supplied | 295/358 | 296/358 |
| GOES-18 B retained / supplied | 358/358 | 358/358 |
| Wind positive / zero | 364294 / 4346 | identical |
| Wind empty / partial / complete minutes | 14 / 3 / 1423 | identical |

Wind has 32 anchor candidates and 1,603 positive subunity ratios (1,051 on anchors). Maximum interpolation residual 0.000967742 across 318,752 comparisons, not proof of independent channels. Keep original ratios, reference column and masks separate. Minute labels are nominal; neither frequency mapping nor absolute calibration is established. GOES flags only support per-band descriptive screening, not science-quality certification. Do not combine overlapping snapshots as independent observations.

## Verification and delivery boundary

Author, parent and independent read-only reviewer passed 24/24 tests. Parent repeated the suite in an isolated staged-tree copy (2.540 s test time) and compared every Wind original/reference/mask and GOES original against both retained bodies. Independent review passed S2–S7 and S9, including six hashes, both real-data CLIs, quality counts, subunity and interpolation statistics. No technical blockers. Tests prove software behavior, not calibration or source authenticity.

Parent publication audit: only five intended text files, no external payloads or suspected credential patterns, clean whitespace and Git object check. G0 readers, evidence manifests and G1-A are unchanged. Native assessment: medium, `reviewDue=false`, `under_budget`; no native review requested or required. G1-B is its own commit after G1-A. Push only this audited commit; no merge or G1-C. Rollback boundary: the G1-B commit, leaving G1-A intact.
