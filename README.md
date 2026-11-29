# KERNAVEX Research Note 001

## TCP Recovery Is Not Data Recovery

**KERNAVEX · Industrial Systems Research · 29 November 2026 · Verifier v1.0.1**

[English paper (PDF)](paper/KERNAVEX_Note_001_EN.pdf) · [Russian paper (PDF)](paper/KERNAVEX_Note_001_RU.pdf) · [Reproduction](REPRODUCE.md) · [Verification erratum](research-program/verifier-erratum.md)

A controlled, read-only Modbus TCP study of the distinction between transport connectivity and functional data availability after interruption.

| Observation | Value in recorded control run |
| --- | ---: |
| First TCP connection after service reopening | 69 ms |
| First usable data publication after reopening | 1,774 ms |
| TCP-to-usable-data gap | 1.705 s |
| False-green interval in a separate stale-data control | 904 ms |
| Rejected responses in that stale-data control | 6 |

![Delayed application readiness: TCP connection and first usable publication](paper/visual.png)

### Reproduce the analysis

On Linux with Python 3.12 (original acquisition environment), in a disposable checkout:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
sha256sum --quiet -c SHA256SUMS
bash reproduce.sh
```

### Evidence boundaries

These observations come from a controlled Linux loopback software fixture on one host, not commercial hardware or field deployments. The readiness trace is a socket-boundary trace, not a packet capture. The stale-data control used a standalone Node.js harness, not a full Node-RED runtime. Historical ambiguous links remain explicitly reported. Replay checks recorded evidence, not independent acquisition on another host.

### Citation

KERNAVEX. *TCP Recovery Is Not Data Recovery*. Research Note 001, 29 November 2026. Verifier v1.0.1. This distribution isolates Note 001; see [provenance](PROVENANCE.md) for its relation to the full research program.

**KERNAVEX — Engineering the Foundations.**
