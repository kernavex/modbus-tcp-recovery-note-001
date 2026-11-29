# Reproduction

## Recorded evidence

Use Linux, Python 3.12 and the dependencies in `requirements.txt`. Run `bash reproduce.sh` from the repository root. It reconstructs the 999-pair archive audit, original timing and delayed-ready/stale controls, archived-cohort witness audit and sensitivity bounds. Verifier unit tests exercise causal and acceptance-state controls. It does not rebuild PDFs or replay Notes 002–005. Published PDFs and figure are unchanged.

| Claim | Raw input | Output in `research-program/` |
| --- | --- | --- |
| Original fixed/stepped timing | `evidence/prior/` | `legacy-controls.json` |
| TCP-to-first-usable-data gap | `evidence/network-captures/readiness/` | `legacy-controls.json` |
| Stale responses / false-green interval | `revision/raw/node-js-repeat/` | `legacy-controls.json` |
| Historical 999-pair comparison | `evidence/raw-logs/`, `datasets/` | `baseline-repeat.json` |
| Witness ambiguity and endpoint bounds | `revision/raw/cohorts/` | `archive-witness.json`, `archived-endpoint-bounds.csv`, `ambiguous-links.csv` |

## Fresh control runs (optional)

On Linux with a C compiler and Node.js, use fresh output directories. These commands perform local loopback experiments; no external target is needed. Socket-boundary tracing uses LD_PRELOAD, not raw IP packets.

```bash
sh experiments/observe.sh /tmp/kernavex-readiness-new
python3 experiments/node_check.py /tmp/kernavex-stale-new
```

Exact timing is not expected to repeat. The JavaScript harness is standalone; this distribution does not include the full Node-RED runtime. Original environment: `evidence/environment/system.json` and `revision/data/environment.json`.

## Integrity

Run `sha256sum --quiet -c SHA256SUMS` before reanalysis. This manifest applies only to the Note 001 distribution. Reanalysis rewrites derived files; retain a clean copy.
