# SPACEFIELD — G0

A personal digital observatory feasibility experiment. Can a laptop retrieve and inspect real electromagnetic observations without dedicated hardware or paid services? This repository contains a one-shot experiment, not a monitoring service.

Start with the [decision](docs/research/G0-feasibility.md), [source inventory](docs/research/source-inventory.md) and [checkpoint](docs/research/checkpoint.md). Read [operating rules](AGENTS.md) before downloading anything.

## Reproduce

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
