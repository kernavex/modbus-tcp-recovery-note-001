#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 verification/archive_baseline.py
python3 verification/prior_claims.py
python3 verification/archive_check.py
python3 verification/sensitivity.py
python3 -m unittest discover -s verification -p 'test*.py' -v
