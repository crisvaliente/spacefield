# G0 handoff — 2026-12-14 UTC

Stop at human review. Branch `research/g0`; protocol `c271e8c`, acquisition `006bc7b`. No push, merge or G1. See [decision](G0-feasibility.md) and [operating constraints](../../AGENTS.md).

- Local ignored `.g0/`: `goes`, `wind`, `chime`, HTTP headers, receipt times, `ledger`, `d1`–`d28` where bodies exist, `replay/` and derived summaries. Keep local. No remote copy implied.
- [Discovery](discovery.tsv) + [pilot](manifest.json) + [repeat](replay.json): 3060008 body bytes downloaded, 96939992 remaining under the decimal 100 MB limit as of this checkpoint. Includes errors, excludes headers/TLS. No further downloads needed. Budget is cumulative, not per session.
- [Offline checks](../../README.md): seven synthetic tests passed, both real snapshots verified. Initial HAPI timeouts and HTTP failures are preserved in discovery. No monitoring, raw waveform test, calibration or CHIME numeric waterfall test.
- Technical review `review-0eb44d9b0b6f95a4` approved with advisories: decompression memory not bounded, Wind date fixed to one file, acquisition failure tests missing. No arbitrary archives or date changes.

## Independent scientific review — CONDITIONAL GO

A separate read-only verifier passed S1–S4 for structural feasibility. It recomputed six data hashes, 26 discovery body hashes, the budget, dimensions, cadence and ranges from local files and ran both offline verification commands. It confirmed 216 s and 212.456 s GOES receipt lags, 1603 positive Wind ratios below one and the CHIME 400.19 MHz reference. It did not rerun synthetic tests requiring temporary files; the parent ran all seven. Discovery lacks per-request UTC timestamps, unlike the science manifests. Transfer durations cannot be remeasured offline. No new downloads. Recommendation: manual GOES and fixed-day Wind inspection only, subject to human approval. See the decision for deferred work.
