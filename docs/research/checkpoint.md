# G0 handoff — 2026-12-14 UTC

G0-H only. Branch `research/g0`; protocol `c271e8c`, acquisition `006bc7b`, published G0 baseline `c4b3f75`. No merge or G1. See [decision](G0-feasibility.md) and [operating constraints](../../AGENTS.md).

- Local ignored `.g0/`: `goes`, `wind`, `chime`, HTTP headers, receipt times, `ledger`, `d1`–`d28` where bodies exist, `replay/` and derived summaries. Keep local. No remote copy implied.
- [Discovery](discovery.tsv) + [pilot](manifest.json) + [repeat](replay.json): 3060008 body bytes downloaded, 96939992 remaining under the decimal 100 MB limit as of this checkpoint. Includes errors, excludes headers/TLS. No further downloads needed. Budget is cumulative, not per session.
- [Offline checks](../../README.md): seven synthetic tests passed, both real snapshots verified. Initial HAPI timeouts and HTTP failures are preserved in discovery. No monitoring, raw waveform test, calibration or CHIME numeric waterfall test.
- Original G0 technical review `review-0eb44d9b0b6f95a4` approved with advisories (superseded by G0-H below): decompression memory not bounded, Wind date fixed to one file, acquisition failure tests missing. No arbitrary archives or date changes.

## Independent scientific review — CONDITIONAL GO

A separate read-only verifier passed S1–S4 for structural feasibility. It recomputed six data hashes, 26 discovery body hashes, the budget, dimensions, cadence and ranges from local files and ran both offline verification commands. It confirmed 216 s and 212.456 s GOES receipt lags, 1603 positive Wind ratios below one and the CHIME 400.19 MHz reference. It did not rerun synthetic tests requiring temporary files; the parent ran all seven. Discovery lacks per-request UTC timestamps, unlike the science manifests. Transfer durations cannot be remeasured offline. No new downloads. Recommendation: manual GOES and fixed-day Wind inspection only, subject to human approval. See the decision for deferred work.

## G0-H — instrumental hardening only

- Published audit before delivery: `git ls-remote --refs origin` advertised only `refs/heads/research/g0` at `c4b3f75`. `git fsck --full --no-dangling` passed. Checked three reachable commits, messages, 15 paths and 17 unique blobs for unexpected paths/types, known external payload hashes, binary content and credential-like patterns. Two long-string matches were the same public SPDF documentation URL (discovery ID 21). No original datasets, temporary artifacts or suspected credentials identified. Heuristic audit, not a guarantee about unreachable objects or third-party copies.
- `.gitignore` now covers local payloads, transfer fragments and common credential filenames. Twelve synthetic ignore probes passed. Ignore rules do not protect tracked files or forced adds; inspect the staged diff before publishing.
- RAD1: 3,320,576 decoded bytes in each retained sample. Bound streaming output to 4,000,000 bytes with a 30 s deadline; abort and reap on excess. This is a decoded-byte limit, not a total process memory limit. Infer the day from the checked archive URL and validate the calendar and directory year. No timestamps added to the source data.
- Acquisition rejects failed requests, non-200 statuses, unexpected media types and empty transfers. Only a complete manifest is atomically renamed into place. Partial directories are not reusable. Offline verification remains mandatory for scientific validity.
- Regression: `python3 -B -m unittest discover -s tests -v` passed 17/17 locally and in an independent isolated copy. Independent review passed S1–S5, including history inspection and both original manifests. Sensitive filename probes were blocked; those rules were reviewed as text, not tested against private files. No new scientific downloads. Both `verify` commands produced identical exit status, stdout and stderr to `c4b3f75`. The G0 verdict and uncertainties, including interpolation, normalization, zero semantics and CHIME access limits, are unchanged.
