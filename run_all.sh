#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export MPLCONFIGDIR="$PWD/.mplconfig"
export PYTHONDONTWRITEBYTECODE=1
python3 run.py "$@"
python3 analyze.py "$@"
